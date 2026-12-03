import argparse
import os
import shutil
import sys
from pathlib import Path


def main():
    project_root = Path(__file__).resolve().parent.parent
    runs_dir = project_root / "runs_dapurvision"
    cfg_dir = runs_dir / ".ultralytics"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("YOLO_CONFIG_DIR", str(cfg_dir))
    parser = argparse.ArgumentParser(
        description="Training lokal YOLOv8 bahan dapur (dioptimalkan untuk GPU NVIDIA RTX 3050)."
    )
    parser.add_argument(
        "--data",
        required=True,
        help="Path ke file data.yaml dataset format YOLOv8 (misal: datasets/bahan_dapur/data.yaml)",
    )
    parser.add_argument(
        "--model",
        default="yolov8s.pt",
        help="Model dasar YOLOv8 (default: yolov8s.pt, atau yolov8n.pt agar lebih ringan)",
    )
    parser.add_argument("--epochs", type=int, default=50, help="Jumlah epoch training (default: 50)")
    parser.add_argument("--imgsz", type=int, default=640, help="Ukuran gambar input (default: 640)")
    parser.add_argument(
        "--batch",
        type=int,
        default=12,
        help="Ukuran batch aman untuk VRAM 6GB pada RTX 3050 (default: 12)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Jumlah worker dataloader (default: 4)",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Lanjutkan training dari checkpoint terakhir jika sebelumnya terhenti",
    )
    args = parser.parse_args()

    import torch
    from ultralytics import YOLO

    data_path = Path(args.data).resolve()
    if not data_path.is_file():
        print(f"Error: File data.yaml tidak ditemukan di {data_path}")
        sys.exit(1)

    has_cuda = torch.cuda.is_available()
    device_arg = 0 if has_cuda else "cpu"
    if has_cuda:
        print(f"GPU terdeteksi: {torch.cuda.get_device_name(0)} (CUDA aktif)")
    else:
        print(
            "Catatan: PyTorch di .venv saat ini masih versi CPU.\n"
            "Jika ingin memakai RTX 3050 lokal, jalankan perintah ini di terminal .venv terlebih dulu:\n"
            "  pip install --upgrade torch torchvision --index-url https://download.pytorch.org/whl/cu124\n"
            "Melanjutkan dengan CPU sementara..."
        )

    project_root = Path(__file__).resolve().parent.parent
    runs_dir = project_root / "runs_dapurvision"

    model = YOLO(args.model)
    model.train(
        data=str(data_path),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=device_arg,
        workers=args.workers,
        amp=True,
        patience=15,
        cos_lr=True,
        hsv_h=0.015,
        hsv_s=0.6,
        hsv_v=0.4,
        degrees=10.0,
        fliplr=0.5,
        mosaic=1.0,
        close_mosaic=10,
        project=str(runs_dir),
        name="yolov8_bahan_dapur",
        exist_ok=True,
        resume=args.resume,
    )

    best_weights = runs_dir / "yolov8_bahan_dapur" / "weights" / "best.pt"
    if best_weights.is_file():
        target_dir = project_root / "models"
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / "best.pt"
        backup_path = target_dir / "best_lama.pt"
        if target_path.is_file() and not backup_path.is_file():
            shutil.copy2(target_path, backup_path)
            print(f"Backup model lama disimpan ke: {backup_path}")
        shutil.copy2(best_weights, target_path)
        print(f"\nSelesai! Model otomatis disalin ke: {target_path}")
        print("Langsung buka DapurVision, server.py akan memuat models/best.pt secara otomatis.")


if __name__ == "__main__":
    main()
