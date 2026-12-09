import os
import re
import json
import itertools
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from scipy import stats
import plotly.express as px
import folium

NAMA_FITUR_DEFAULT = {
    'quake_cnt': 'jumlah gempa',
    'quake_m55_cnt': 'gempa M>=5.5',
    'jarak_sesar_km': 'jarak sesar',
    'pop_density': 'kepadatan',
    'vuln_pct': 'penduduk rentan',
    'rasio_faskes_sintetis': 'faskes*',
    'ews_coverage_pct_sintetis': 'EWS*',
}

WARNA_NOISE = '#bdbdbd'


def siapkan_data_peta(path_batas, df_hasil, simplify_tol=0.01):
    gdf_batas = gpd.read_file(path_batas)
    gdf_peta = gdf_batas[['adm2_pcode', 'geometry']].merge(
        df_hasil, on='adm2_pcode', how='inner', validate='1:1'
    )
    assert len(gdf_peta) == len(df_hasil), 'Ada wilayah hilang saat join geometri!'

    gdf_peta = gdf_peta.to_crs(epsg=4326)
    gdf_peta['geometry'] = gdf_peta.geometry.simplify(simplify_tol, preserve_topology=True)

    # Pastikan pulau/kota kecil tidak hilang setelah simplifikasi
    kosong = int(gdf_peta.geometry.is_empty.sum())
    if kosong > 0:
        print(f'PERINGATAN: {kosong} poligon kosong setelah simplify({simplify_tol})!')
    else:
        print(f'Geometri valid: 0 poligon kosong ({len(gdf_peta)} wilayah).')

    geojson_idn = json.loads(gdf_peta.set_index('adm2_pcode')[['geometry']].to_json())
    return gdf_peta, geojson_idn


def _ke_hex(c):
    # Matplotlib menolak format 'rgb(r, g, b)' bawaan Plotly
    if isinstance(c, str) and c.startswith('rgb'):
        r, g, b = [int(float(x)) for x in re.findall(r'[\d.]+', c)[:3]]
        return f'#{r:02x}{g:02x}{b:02x}'
    return c


def buat_label_klaster(df, kol, fitur, nama_fitur=None, top=2, ambang=(30, 70), noise=-1):
    nama_fitur = nama_fitur or NAMA_FITUR_DEFAULT
    med = df.groupby(kol)[fitur].median()
    pct = med.apply(lambda col: col.map(lambda v: stats.percentileofscore(df[col.name], v, kind='mean')))
    n = df.groupby(kol).size()

    out = {}
    for k in med.index:
        if k == noise:
            out[k] = f'Noise (n={n[k]})'
            continue
        m = pct.loc[k]
        tinggi = [f'↑{nama_fitur.get(f, f)}' for f in m[m >= ambang[1]].nlargest(top).index]
        rendah = [f'↓{nama_fitur.get(f, f)}' for f in m[m <= ambang[0]].nsmallest(top).index]
        tag = tinggi + rendah
        out[k] = f'K{k} (n={n[k]}): ' + (', '.join(tag) if tag else 'profil menengah')
    return out


def palet_otomatis(keys, noise=-1):
    dasar = [_ke_hex(c) for c in (
        px.colors.qualitative.Safe + px.colors.qualitative.Set2 + px.colors.qualitative.Dark24
    )]
    siklus = itertools.cycle(dasar)
    return {k: (WARNA_NOISE if k == noise else next(siklus)) for k in sorted(keys)}


def peta_plotly(gdf, geojson_idn, kol, judul, fitur, simpan=None, offline_html=False):
    d = gdf.copy()
    peta_label = buat_label_klaster(d, kol, fitur)
    peta_warna = palet_otomatis(peta_label.keys())
    d['kategori'] = d[kol].map(peta_label)  # String agar palet diskret, bukan colorbar kontinu
    warna = {peta_label[k]: c for k, c in peta_warna.items()}
    urut = [peta_label[k] for k in sorted(peta_label)]

    fig = px.choropleth_map(
        d,
        geojson=geojson_idn,
        locations='adm2_pcode',
        color='kategori',
        color_discrete_map=warna,
        category_orders={'kategori': urut},
        hover_name='adm2_name',
        hover_data={
            'adm2_pcode': False,
            'kategori': True,
            'adm1_name': True,
            'quake_cnt': True,
            'quake_m55_cnt': True,
            'jarak_sesar_km': ':.1f',
            'pop_density': ':.0f',
            'vuln_pct': ':.1f',
            'rasio_faskes_sintetis': ':.2f',
            'ews_coverage_pct_sintetis': ':.1f',
        },
        labels={
            'kategori': 'Tipologi',
            'adm1_name': 'Provinsi',
            'quake_cnt': 'Gempa (M≥4.5)',
            'quake_m55_cnt': 'Gempa M≥5.5',
            'jarak_sesar_km': 'Jarak Sesar (km)',
            'pop_density': 'Kepadatan (/km²)',
            'vuln_pct': 'Penduduk Rentan (%)',
            'rasio_faskes_sintetis': 'Rasio Faskes*',
            'ews_coverage_pct_sintetis': 'Cakupan EWS* (%)',
        },
        map_style='carto-positron',
        center={'lat': -2.5, 'lon': 118},
        zoom=3.3,
        opacity=0.85,
    )
    fig.update_traces(marker_line_width=0.15, marker_line_color='white')
    fig.update_layout(
        title=f'{judul}<br><sup>*Indikator faskes & EWS menggunakan data sintetis | Urutan K bukan tingkat risiko</sup>',
        legend_title_text='Tipologi Klaster',
        margin=dict(l=0, r=0, t=60, b=0),
        height=620,
        legend=dict(font=dict(size=10)),
    )
    if simpan:
        fig.write_html(simpan, include_plotlyjs=(True if offline_html else 'cdn'))
    return fig


def peta_folium(gdf, kol, judul, fitur, simpan=None):
    d = gdf.copy()
    peta_label = buat_label_klaster(d, kol, fitur)
    peta_warna = palet_otomatis(peta_label.keys())
    d['kategori'] = d[kol].map(peta_label)
    d['warna'] = d[kol].map(peta_warna)

    fields = [
        'adm2_name', 'adm1_name', 'kategori', 'quake_cnt', 'quake_m55_cnt',
        'jarak_sesar_km', 'pop_density', 'vuln_pct',
        'rasio_faskes_sintetis', 'ews_coverage_pct_sintetis'
    ]
    aliases = [
        'Kab/Kota', 'Provinsi', 'Tipologi', 'Gempa (M≥4.5)', 'Gempa M≥5.5',
        'Jarak Sesar (km)', 'Kepadatan (/km²)', 'Rentan (%)',
        'Rasio Faskes*', 'Cakupan EWS* (%)'
    ]

    d = d[fields + ['warna', 'geometry']].copy()
    d['jarak_sesar_km'] = d['jarak_sesar_km'].round(1)
    d['pop_density'] = d['pop_density'].round(0)
    d['vuln_pct'] = d['vuln_pct'].round(1)
    d['rasio_faskes_sintetis'] = d['rasio_faskes_sintetis'].round(2)
    d['ews_coverage_pct_sintetis'] = d['ews_coverage_pct_sintetis'].round(1)

    m = folium.Map(location=[-2.5, 118], zoom_start=5, tiles='OpenStreetMap')
    folium.GeoJson(
        d,
        name=judul,
        style_function=lambda f: {
            'fillColor': f['properties']['warna'],
            'color': 'white',
            'weight': 0.3,
            'fillOpacity': 0.85,
        },
        highlight_function=lambda f: {'weight': 1.5, 'color': 'black'},
        tooltip=folium.GeoJsonTooltip(fields=fields, aliases=aliases),
    ).add_to(m)

    item_legenda = ''.join(
        f'<div style="margin-top:2px"><span style="background:{peta_warna[k]};width:12px;height:12px;'
        f'display:inline-block;margin-right:6px;border:1px solid #666"></span>{peta_label[k]}</div>'
        for k in sorted(peta_label)
    )
    kotak_legenda = f"""
    <div style="position:fixed;bottom:20px;left:20px;z-index:9999;background:white;
                padding:8px 10px;font:11px sans-serif;border:1px solid #999;
                border-radius:4px;max-width:360px;box-shadow:0 1px 4px rgba(0,0,0,0.2)">
        <b>{judul}</b>
        {item_legenda}
        <div style="margin-top:5px;color:#666;font-size:10px">* faskes & EWS menggunakan data sintetis</div>
    </div>
    """
    m.get_root().html.add_child(folium.Element(kotak_legenda))
    if simpan:
        m.save(simpan)
    return m


def peta_statis_png(gdf, kol, judul, fitur, simpan=None):
    d = gdf.copy()
    peta_label = buat_label_klaster(d, kol, fitur)
    peta_warna = palet_otomatis(peta_label.keys())

    fig, ax = plt.subplots(figsize=(15, 7))
    handles = []
    for k in sorted(peta_label):
        sub = d[d[kol] == k]
        if not sub.empty:
            sub.plot(ax=ax, color=peta_warna[k], edgecolor='white', linewidth=0.2)
        handles.append(mpatches.Patch(color=peta_warna[k], label=peta_label[k]))

    ax.set_title(judul, fontsize=13, fontweight='bold', pad=12)
    ax.set_axis_off()
    ax.legend(
        handles=handles,
        loc='lower left',
        frameon=True,
        facecolor='white',
        framealpha=0.92,
        fontsize=8.5,
        title='Tipologi Klaster (*faskes & EWS sintetis)',
        title_fontsize=9,
    )
    plt.tight_layout()
    if simpan:
        fig.savefig(simpan, dpi=300, bbox_inches='tight')
    plt.close(fig)


def ekspor_semua_peta(gdf_peta, geojson_idn, col_model, fitur, out_dir='output/peta', offline_html=False):
    os.makedirs(out_dir, exist_ok=True)
    for nama, kol in col_model.items():
        n_klaster = len(set(gdf_peta[kol].unique()) - {-1})
        noise_ratio = (gdf_peta[kol] == -1).mean()
        if n_klaster < 2 or noise_ratio > 0.5:
            print(f'Lewati {nama}: {n_klaster} klaster valid, noise = {noise_ratio * 100:.1f}%')
            continue

        judul = f'Tipologi Klaster {nama} (k={n_klaster})'
        peta_plotly(gdf_peta, geojson_idn, kol, judul, fitur,
                    simpan=f'{out_dir}/peta_{kol}_plotly.html', offline_html=offline_html)
        peta_folium(gdf_peta, kol, judul, fitur,
                    simpan=f'{out_dir}/peta_{kol}_folium.html')
        peta_statis_png(gdf_peta, kol, judul, fitur,
                        simpan=f'{out_dir}/peta_{kol}_laporan.png')
        print(f'Tersimpan (Plotly, Folium, PNG): {nama}')
