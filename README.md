# DapurVision

Aplikasi web untuk mengenali bahan makanan, sayuran, dan bumbu dapur Indonesia dari foto menggunakan model deteksi objek **YOLOv8**, lalu menyusun rekomendasi resep rumahan lengkap beserta langkah memasak detail, foto hidangan, dan video tutorial YouTube.

## Fitur Utama
- **Deteksi Bahan Otomatis (YOLOv8 Custom):** Menggunakan model YOLOv8 hasil pelatihan mandiri (`best.pt` + `best_bumbu.pt` serta versi ONNX di browser) untuk mendeteksi bahan makanan dan bumbu dapur Indonesia beserta *bounding box* langsung pada foto.
- **Koreksi Bahan Interaktif:** Pengguna dapat memeriksa kotak deteksi, mengubah, menghapus, atau menambah bahan secara manual sebelum menyusun resep.
- **Rekomendasi Resep AI + Video YouTube:** Menghasilkan 3 pilihan resep masakan rumahan Indonesia lengkap dengan takaran bahan, 7 sampai 9 langkah memasak detail, tips dapur, foto hidangan, dan video tutorial YouTube tertanam.
- **Akun Pengguna & Simpan Resep:** Mendukung pendaftaran dan masuk akun (tanpa email) untuk menyimpan resep favorit secara permanen ke database.
