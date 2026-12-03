"""Export trained YOLOv8 .pt weights in models/ to web/models/*.onnx + metadata.json.

Run this script whenever you finish retraining models/best.pt or models/best_bumbu.pt
so the browser YOLOv8 ONNX engine (used on Vercel) stays 100% synced with your local weights.
"""

import json
import os
import shutil

from ultralytics import YOLO

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, "models")
WEB_MODELS_DIR = os.path.join(BASE_DIR, "web", "models")

IMGSZ = 640

CLASS_TRANSLATION = {
    "beef": "Daging sapi",
    "daging sapi": "Daging sapi",
    "bell pepper": "Paprika",
    "paprika": "Paprika",
    "cabbage": "Kol",
    "kol": "Kol",
    "carrot": "Wortel",
    "wortel": "Wortel",
    "cauliflower": "Kembang kol",
    "kembang kol": "Kembang kol",
    "chicken": "Ayam",
    "ayam": "Ayam",
    "cucumber": "Timun",
    "timun": "Timun",
    "egg": "Telur",
    "telur": "Telur",
    "fish": "Ikan",
    "ikan": "Ikan",
    "garlic": "Bawang putih",
    "bawang putih": "Bawang putih",
    "ginger": "Jahe",
    "jahe": "Jahe",
    "kumquat": "Jeruk kumquat",
    "lemon": "Lemon",
    "onion": "Bawang bombay",
    "bawang bombay": "Bawang bombay",
    "bawang merah": "Bawang merah",
    "shallot": "Bawang merah",
    "pork": "Daging babi",
    "potato": "Kentang",
    "kentang": "Kentang",
    "shrimp": "Udang",
    "udang": "Udang",
    "small pepper": "Cabai rawit",
    "cabai rawit": "Cabai rawit",
    "cabai merah": "Cabai merah",
    "red chili": "Cabai merah",
    "tofu": "Tahu",
    "tahu": "Tahu",
    "tempe": "Tempe",
    "tempeh": "Tempe",
    "tomato": "Tomat",
    "tomat": "Tomat",
    "biji ketumbar": "Ketumbar",
    "ketumbar": "Ketumbar",
    "daun jeruk": "Daun jeruk",
    "daun salam": "Daun salam",
    "jinten": "Jinten",
    "kemiri": "Kemiri",
    "kencur": "Kencur",
    "kunyit": "Kunyit",
    "lada": "Merica",
    "merica": "Merica",
    "lengkuas": "Lengkuas",
    "pala": "Pala",
    "serai": "Serai",
    "sereh": "Serai",
    "kangkung": "Kangkung",
    "bayam": "Bayam",
    "terong": "Terong",
    "jagung": "Jagung",
    "kacang panjang": "Kacang panjang",
    "labu siam": "Labu siam",
    "cengkeh": "Cengkeh",
    "kayu manis": "Kayu manis",
    "jeruk nipis": "Jeruk nipis",
    "nangka muda": "Nangka muda",
    "cabai": "Cabai",
    "bunga lawang": "Bunga lawang",
    "kapulaga": "Kapulaga",
    "adas": "Adas",
    "andaliman": "Andaliman",
    "asam jawa": "Asam jawa",
    "daun kemangi": "Daun kemangi",
    "daun ketumbar": "Daun ketumbar",
    "gula merah": "Gula merah",
    "daun bawang": "Daun bawang",
    "seledri": "Seledri",
    "selada": "Selada",
    "jamur": "Jamur",
    "buncis": "Buncis",
    "kacang polong": "Kacang polong",
    "brokoli": "Brokoli",
    "labu": "Labu",
    "lobak": "Lobak",
    "ubi": "Ubi",
    "nasi": "Nasi",
    "kelapa": "Kelapa",
    "alpukat": "Alpukat",
    "pisang": "Pisang",
    "pepaya": "Pepaya",
    "zucchini": "Zucchini",
}


def normalize_label(raw):
    clean = str(raw or "").replace("_", " ").replace("-", " ").strip().lower()
    clean = " ".join(clean.split())
    if not clean:
        return ""
    if clean in CLASS_TRANSLATION:
        return CLASS_TRANSLATION[clean]
    return clean[0].upper() + clean[1:]


def main():
    os.makedirs(WEB_MODELS_DIR, exist_ok=True)
    pt_files = [
        f
        for f in sorted(os.listdir(MODELS_DIR))
        if f.lower().endswith(".pt") and "lama" not in f.lower() and "backup" not in f.lower()
    ]
    if not pt_files:
        raise SystemExit("Tidak ada file .pt ditemukan di folder models/.")

    manifest = {
        "imgsz": IMGSZ,
        "confThreshold": 0.40,
        "iouThreshold": 0.45,
        "models": [],
    }

    for fname in pt_files:
        pt_path = os.path.join(MODELS_DIR, fname)
        model = YOLO(pt_path)
        exported_path = model.export(
            format="onnx",
            imgsz=IMGSZ,
            opset=17,
            simplify=False,
            dynamic=False,
            half=False,
        )
        onnx_name = os.path.splitext(fname)[0] + ".onnx"
        target_onnx = os.path.join(WEB_MODELS_DIR, onnx_name)
        shutil.move(str(exported_path), target_onnx)

        # Ensure class list is ordered strictly by integer class id 0..N-1
        names_dict = model.names
        num_classes = len(names_dict)
        raw_classes = [str(names_dict[i]) for i in range(num_classes)]
        id_classes = [normalize_label(c) for c in raw_classes]
        size_mb = round(os.path.getsize(target_onnx) / (1024 * 1024), 2)
        manifest["models"].append(
            {
                "name": fname,
                "url": f"models/{onnx_name}",
                "sizeMB": size_mb,
                "numClasses": num_classes,
                "rawClasses": raw_classes,
                "labels": id_classes,
            }
        )
        print(f"EXPORTED: {target_onnx} ({size_mb} MB, {num_classes} classes)")

    meta_path = os.path.join(WEB_MODELS_DIR, "metadata.json")
    with open(meta_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    print(f"SAVED MANIFEST: {meta_path}")


if __name__ == "__main__":
    main()
