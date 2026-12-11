# Konversi data spasial .rds (gempa USGS dan sesar aktif) ke GeoPackage (.gpkg)

# 1. Muat library (jalankan install.packages("sf") secara manual di console jika belum terpasang)
library(sf)

# 2. Konfigurasi direktori dan file (SESUAIKAN BAGIAN INI JIKA STRUKTUR FOLDER BERBEDA)
input_dir  <- file.path("data", "raw")
output_dir <- file.path("data", "interim")

files_to_convert <- list(
  quakes = list(
    input  = file.path(input_dir, "quakes_df.rds"),
    output = file.path(output_dir, "quakes_usgs.gpkg"),
    layer  = "quakes_usgs"
  ),
  faults = list(
    input  = file.path(input_dir, "faults_df.rds"),
    output = file.path(output_dir, "sesar_gem.gpkg"),
    layer  = "sesar_gem"
  )
)

# Buat folder output otomatis jika belum tersedia
if (!dir.exists(output_dir)) {
  dir.create(output_dir, recursive = TRUE)
}

# 3. Fungsi konversi dengan validasi objek sf dan CRS
convert_rds_to_gpkg <- function(input_path, output_path, layer_name) {
  if (!file.exists(input_path)) {
    stop(sprintf("File input tidak ditemukan: %s", input_path))
  }
  
  obj <- readRDS(input_path)
  
  if (!inherits(obj, "sf")) {
    stop(sprintf("Objek pada '%s' bukan kelas 'sf' dan tidak memiliki geometri spasial.", input_path))
  }
  
  if (is.na(st_crs(obj))) {
    warning(sprintf("CRS belum terdefinisi pada '%s'. Pastikan CRS (mis. EPSG:4326) sudah sesuai.", input_path))
  }
  
  # Simpan ke GeoPackage (menimpa file lama jika sudah ada)
  st_write(obj, dsn = output_path, layer = layer_name, delete_dsn = TRUE, quiet = TRUE)
  message(sprintf("Berhasil diekspor: %s (fitur: %d)", output_path, nrow(obj)))
}

# 4. Eksekusi konversi
for (item in files_to_convert) {
  convert_rds_to_gpkg(
    input_path  = item$input,
    output_path = item$output,
    layer_name  = item$layer
  )
}
