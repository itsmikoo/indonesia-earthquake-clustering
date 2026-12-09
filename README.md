# indonesia-earthquake-clustering
Proyek *unsupervised clustering* untuk mengelompokkan 514 kabupaten/kota di Indonesia berdasarkan karakteristik aktivitas seismik, kedekatan sesar aktif, demografi, dan indikator kesiapan bencana (sintetis*).

## Sumber Data
- **Demografi:** Jumlah Penduduk menurut Kabupaten/Kota dan Kelompok Umur, SP2020 (BPS) — 514 kab/kota, 34 provinsi, 270.203.917 jiwa.
- **Batas Administrasi:** GeoJSON & tabel atribut `idn_admin2` (diselaraskan via `adm2_pcode`).
- **Kegempaan:** Katalog gempa USGS (1985–2023), difilter M ≥ 4,5 (35.004 kejadian; 23.318 terpetakan ke wilayah ≤ 50 km).
- **Sesar Aktif:** Katalog sesar aktif GEM (263 segmen).
- **Kesiapan Bencana (*):** Data sintetis terkalibrasi (`rasio_faskes_sintetis`, `ews_coverage_pct_sintetis`).

## Struktur Repositori
- `notebooks/proyek_data_mining.ipynb`: Notebook utama (Part 1 Prep → Part 2 FE → Part 3 Modeling & Evaluation → Part 4 Visualisasi Spasial).
- `src/peta.py`: Modul visualisasi peta otomatis (Plotly HTML, Folium HTML, PNG 300 DPI).
- `docs/keputusan_desain.md`: Ringkasan keputusan metodologis dan keterbatasan.
- `requirements.txt`: Daftar dependensi minimum Python.

## Cara Menjalankan (Google Colab)
1. Buka `notebooks/proyek_data_mining.ipynb` di Google Colab lewat **File → Open notebook → GitHub**.
2. Jalankan sel setup di bagian paling atas untuk mengklon repo dan mengunduh dataset dari Google Drive via `gdown`.
3. Jalankan **Runtime → Restart session and run all**.
4. Output peta tersimpan di `output/peta/` dan tabel akhir di `data/processed/hasil_clustering_kabkota.csv`.

## Ringkasan Hasil Utama
- **Model Utama:** K-Means (`k = 7`, `SEED = 42`) — Silhouette `0,224`, Davies-Bouldin `1,418`, Calinski-Harabasz `117,108`, stabilitas 10 seed Mean ARI `0,916` (Min `0,684`).
- **Pembanding:** Agglomerative Ward (Silhouette `0,192`, ARI vs K-Means `0,511`), BIRCH (Silhouette `0,170`, ARI vs K-Means `0,501`); DBSCAN dikeluarkan karena noise > 25% pada data kontinu.
- **Uji Tanpa Fitur Sintetis:** ARI 7 fitur vs 5 fitur empiris = `[ISI SETELAH RUN FINAL]`.

## Keterbatasan Utama
- Dua fitur kesiapan (`*`) bersifat sintetis dan ikut memengaruhi pembentukan klaster tertentu.
- Silhouette `0,224` menandakan data bersifat kontinum; hasil dibaca sebagai *tipologi deskriptif*, bukan klaster alami terpisah.
- Penugasan tunggal `sjoin_nearest ≤ 50 km` menimbulkan bias hitungan pada wilayah pesisir/kepulauan dan belum memisahkan kedalaman gempa.
- Anomali `vuln_pct` rendah di beberapa kabupaten pegunungan Papua (SP2020) memengaruhi pembentukan satu klaster kecil.

## Tested Environment (Google Colab)
Python `3.13.18` | `pandas==2.2.3`, `numpy==2.4.6`, `scipy==1.16.3`, `geopandas==1.2.1`, `shapely==2.2.0`, `scikit-learn==1.6.1`, `matplotlib==3.10.0`, `seaborn==0.13.2`, `plotly==5.24.1`, `folium==0.20.0`, `openpyxl==3.1.5`, `gdown==5.2.2`.
