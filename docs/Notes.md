# Catatan Keputusan Desain

## 1. Unit Analisis & Demografi (514 Kab/Kota, SP2020)
- **Keputusan:** Menggunakan 514 kab/kota dan 34 provinsi (populasi 270.203.917 jiwa) dengan kunci penghubung `adm2_pcode`, menghapus 26 baris duplikat pemekaran Papua dan 8 poligon non-administratif (danau/hutan/waduk).
- **Alasan:** Menyelaraskan batas administrasi GeoJSON 2020 dengan sensus penduduk 2020 agar join 1:1 bebas typo nama wilayah.
- **Alternatif & Catatan:** 8 poligon non-wilayah tidak memiliki data penduduk; [ISI: hasil cek jumlah gempa di 8 poligon tersebut sebelum dibuang].

## 2. Rentang Waktu & Ambang Magnitudo Gempa (1985–2023, M ≥ 4,5)
- **Keputusan:** Menggunakan seluruh katalog USGS 1985–2023 dengan ambang magnitudo M ≥ 4,5 (35.004 kejadian).
- **Alasan:** Garis tren M ≥ 2,5 hingga M ≥ 4,0 hampir berimpit, menandakan kelengkapan katalog (completeness) baru stabil sekitar M4+.
- **Alternatif & Catatan:** Rentang 39 tahun menangkap pola jangka panjang, namun mencakup lonjakan aftershock 2005 (Aceh 2004 / Nias 2005).

## 3. Spatial Join Lepas Pantai (≤ 50 km, EPSG:3857)
- **Keputusan:** Gempa di luar poligon darat dikaitkan ke satu kab/kota terdekat (`sjoin_nearest`) dengan batas ≤ 50 km pada proyeksi metrik EPSG:3857; gempa > 50 km dilabeli `tanpa_wilayah`.
- **Alasan:** Sebanyak 83,7% gempa terjadi di luar poligon darat (lepas pantai/subduksi), sehingga hanya memakai gempa darat akan menghilangkan sinyal bahaya pesisir.
- **Alternatif & Catatan:** Alternatif non-eksklusif adalah buffer 50 km per wilayah. Penugasan tunggal menimbulkan bias wilayah pesisir/kepulauan (mis. Kota Ternate & Maluku Barat Daya); uji sensitivitas 25/50/100 km: [ISI: hasil ARI jika dijalankan].

## 4. Fitur Kesiapan Bencana (Sintetis)
- **Keputusan:** Menyertakan 2 fitur sintetis (`rasio_faskes_sintetis`, `ews_coverage_pct_sintetis`) dengan tanda asterisk (`*`) di semua output serta uji pembanding tanpa fitur sintetis.
- **Alasan:** Keterbatasan data kesiapan terpadu untuk 514 kab/kota dalam lingkup proyek.
- **Alternatif & Catatan:** Audit generator (12/12) hanya memverifikasi kalibrasi internal generator, bukan kondisi riil lapangan. ARI 7 fitur vs 5 fitur empiris = [ISI ANGKA ARI].

## 5. Transformasi (`log1p` + `StandardScaler`) & Seleksi 7 Fitur
- **Keputusan:** Memangkas 9 fitur awal menjadi 7 fitur (membuang `quake_dangkal_cnt` dan `quake_per_100k` dari input clustering) serta menerapkan `log1p` sebelum `StandardScaler` pada fitur miring.
- **Alasan:** Tanpa `log1p`, distribusi miring (`quake_cnt` skew 10,51) membuat klaster didominasi outlier 1–3 wilayah. Pasca-`log1p`, tidak ada pasangan fitur dengan |r| > 0,9.
- **Alternatif & Catatan:** [ISI: apakah `rasio_faskes_sintetis` (skew 1,85) dipindah ke `fitur_log` atau tetap linear].

## 6. Pemilihan Algoritma, k = 7, & Pengeluaran DBSCAN
- **Keputusan:** Memilih K-Means (k = 7, kandidat k = 3..7 dengan batas anggota terkecil ≥ 15 wilayah), membandingkan dengan Agglomerative (Ward) dan BIRCH, serta mengeluarkan DBSCAN.
- **Alasan:** Data sosio-geografis bersifat kontinum (Silhouette K-Means 0,224) tanpa celah kepadatan jelas sehingga DBSCAN menghasilkan noise > 25% di seluruh grid. K-Means unggul pada Silhouette, DBI, CHI, dan stabilitas 10 seed (Mean ARI 0,916).
- **Alternatif & Catatan:** Hasil diposisikan sebagai *tipologi/segmentasi deskriptif*, bukan klaster alami.

## 7. Ruang Lingkup Murni Clustering (Tanpa Skor Risiko Berbobot)
- **Keputusan:** Menghapus indeks `skor_risiko` berbobot manual (50/20/15/15) dan menggunakan tabel median asli + heatmap persentil nasional untuk profiling klaster.
- **Alasan:** Menjaga proyek 100% *unsupervised clustering* tanpa asumsi bobot subjektif. Penomoran K1–K7 hanya pengurutan deterministik berbasis fitur seismik, bukan peringkat risiko.
