# Folder Model YOLOv8 DapurVision

Simpan file bobot hasil training YOLOv8 kamu di folder ini dengan nama:

`c:\Users\aldip\Desktop\SBP\models\best.pt`

## Cara Kerja Otomatis
- `server.py` memeriksa keberadaan `models/best.pt` secara otomatis (termasuk *hot-reload* saat server sedang menyala).
- Jika `models/best.pt` ditemukan, sistem langsung memakai model bahan dapur hasil training kamu dan menonaktifkan pembatas kelas bawaan `yolov8n.pt`.
- Jika `models/best.pt` belum ada, sistem otomatis kembali memakai `yolov8n.pt` di folder utama proyek.
- Semua label kelas hasil deteksi (baik bahasa Inggris seperti `shallot`, `garlic`, `chili`, `tempeh`, `egg` maupun Bahasa Indonesia seperti `bawang_merah`, `cabai_rawit`, `telur_ayam`) otomatis dirapikan oleh `server.py` lalu dikirim ke Gemini AI untuk dibuatkan resep lengkap.
