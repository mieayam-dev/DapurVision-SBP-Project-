# DapurVision

Aplikasi web untuk mengenali bahan makanan dan bumbu dapur Indonesia dari foto, lalu menyusun rekomendasi resep rumahan lengkap beserta langkah memasak detail, foto hidangan, dan video tutorial YouTube.

## Fitur Utama
- **Deteksi Bahan Otomatis:** Mode cloud berbasis Gemini Vision (dengan penggambaran *bounding box* langsung di browser) untuk Vercel Free, serta mode lokal Hybrid **YOLOv8 Custom (`best.pt` + `best_bumbu.pt`) + Gemini Vision** melalui `server.py`.
- **Koreksi Bahan Interaktif:** Pengguna dapat memeriksa kotak deteksi, mengubah, menghapus, atau menambah bahan secara manual sebelum membuat resep.
- **Rekomendasi Resep AI + Video YouTube:** Menghasilkan 3 resep masakan rumahan Indonesia lengkap dengan takaran, 7 sampai 9 langkah detail, tips dapur, foto hidangan, dan video tutorial YouTube tertanam.

## Deploy Gratis ke Vercel
1. Hubungkan repository ini ke **Vercel** (https://vercel.com/new).
2. Tambahkan Environment Variable **`GEMINI_API_KEY`** di menu **Settings -> Environment Variables**.
3. Klik **Deploy**.

## Menjalankan Secara Lokal (Mode Hybrid YOLOv8 + Gemini)
```powershell
.\.venv\Scripts\python.exe server.py
```
Buka `http://127.0.0.1:8000` di browser (atau `http://<IP-LAN-PC>:8000` dari HP pada jaringan Wi-Fi yang sama).
