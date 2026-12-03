"""Merge and normalize all 7 datasets under datasets/ into one clean, balanced
YOLOv8 object detection dataset at datasets/dapurvision_merged/.

Key features:
  - Unifies Indonesian & English synonyms/typos across all 7 datasets into
    54 clean canonical Indonesian kitchen ingredient classes.
  - Converts any polygon segmentation labels (len(parts) > 5) cleanly into
    tight axis-aligned YOLOv8 bounding boxes [cx, cy, w, h].
  - Drops irrelevant non-cooking western fruit classes (berries, kiwi, etc.)
    and drops images that have zero remaining valid labels.
  - Balances class frequencies: keeps 100% of rare/medium classes, caps
    over-represented giant classes in train so training is fast & balanced,
    and gently oversamples ultra-rare classes (bahan_langka_id) in train only
    (NEVER oversampling val to keep validation metrics 100% honest!).
  - Uses hardlinks when possible (falls back to copy) so merging takes seconds
    and saves gigabytes of disk space.
"""

import argparse
import os
import random
import shutil
from collections import Counter, defaultdict
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASETS_ROOT = PROJECT_ROOT / "datasets"
OUT_DIR = DATASETS_ROOT / "dapurvision_merged"

# Canonical 54 Indonesian kitchen ingredient classes (id -> canonical_name)
CANONICAL_CLASSES = [
    # Protein & Karbohidrat (0..8)
    "ayam",
    "daging_sapi",
    "ikan",
    "telur",
    "tahu",
    "tempe",
    "kentang",
    "ubi",
    "nasi",
    # Sayuran (9..29)
    "tomat",
    "wortel",
    "kol",
    "terong",
    "jagung",
    "labu",
    "labu_siam",
    "nangka_muda",
    "brokoli",
    "kembang_kol",
    "paprika",
    "lobak",
    "timun",
    "buncis",
    "kacang_panjang",
    "daun_bawang",
    "seledri",
    "selada",
    "jamur",
    "kacang_polong",
    "zucchini",
    # Bumbu & Rempah Nusantara (30..48)
    "bawang_merah",
    "bawang_putih",
    "bawang_bombay",
    "cabai",
    "jahe",
    "lengkuas",
    "cengkeh",
    "kayu_manis",
    "bunga_lawang",
    "kapulaga",
    "pala",
    "jinten",
    "lada",
    "adas",
    "andaliman",
    "asam_jawa",
    "daun_kemangi",
    "daun_ketumbar",
    "gula_merah",
    # Jeruk, Kelapa & Buah Dapur (49..54)
    "jeruk_nipis",
    "lemon",
    "kelapa",
    "alpukat",
    "pisang",
    "pepaya",
]

CLASS_TO_ID = {name: idx for idx, name in enumerate(CANONICAL_CLASSES)}

# Mapping from lowercased raw label (across all 7 datasets) -> canonical class name (or None to drop)
RAW_TO_CANONICAL = {
    # bahan_langka_id
    "nangka_muda": "nangka_muda",
    "labu_siam": "labu_siam",
    "kacang_panjang": "kacang_panjang",
    "cengkeh": "cengkeh",
    "kayu_manis": "kayu_manis",
    "gula_merah": "gula_merah",
    # bahan_makanan_irt
    "ayam": "ayam",
    "bawangm": "bawang_merah",
    "bawangp": "bawang_putih",
    "cabai": "cabai",
    "ikan": "ikan",
    "jagung": "jagung",
    "jahe": "jahe",
    "kentang": "kentang",
    "kol": "kol",
    "labu": "labu",
    "minyak": None,
    "nasi_p": "nasi",
    "sapi": "daging_sapi",
    "telur": "telur",
    "terong": "terong",
    "tomat": "tomat",
    "wortel": "wortel",
    # biteshub
    "apel": None,
    "bawang bombai": "bawang_bombay",
    "bawang putih": "bawang_putih",
    "brokoli": "brokoli",
    "daging sapi": "daging_sapi",
    "jeruk": None,
    "kembang-kol": "kembang_kol",
    "kubis": "kol",
    "lobak": "lobak",
    "paprika": "paprika",
    "pisang": "pisang",
    "tempe": "tempe",
    # deteksi_rempah_2
    "adas": "adas",
    "andaliman": "andaliman",
    "asam jawa": "asam_jawa",
    "bawang merah": "bawang_merah",
    "bunga lawang": "bunga_lawang",
    "daun kemangi": "daun_kemangi",
    "daun ketumbar": "daun_ketumbar",
    "jinten": "jinten",
    "kapulaga": "kapulaga",
    "kayu manis": "kayu_manis",
    "lada": "lada",
    "lengkuas": "lengkuas",
    "pala": "pala",
    # ingredients_detection
    "cabai hijau": "cabai",
    "cabai merah": "cabai",
    "nasi": "nasi",
    "tahu": "tahu",
    # jeruk_nipis
    "jeruk-nipis-matang": "jeruk_nipis",
    "jeruk-nipis-mentah": "jeruk_nipis",
    "jeruk-nipis-setengah-matang": "jeruk_nipis",
    # sayur_hf (LVIS subset)
    "avocado": "alpukat",
    "banana": "pisang",
    "bean curd/tofu": "tahu",
    "bell pepper/capsicum": "paprika",
    "broccoli": "brokoli",
    "carrot": "wortel",
    "cauliflower": "kembang_kol",
    "cayenne/cayenne spice/cayenne pepper/cayenne pepper spice/red pepper/red pepper": "cabai",
    "celery": "seledri",
    "chili/chili vegetable/chili pepper/chili pepper vegetable/chilli/chilli vegetable/chilly/chilly": "cabai",
    "coconut/cocoanut": "kelapa",
    "edible corn/corn/maize": "jagung",
    "cucumber/cuke": "timun",
    "eggplant/aubergine": "terong",
    "garlic/ail": "bawang_putih",
    "ginger/gingerroot": "jahe",
    "gourd": "labu",
    "green bean": "buncis",
    "green onion/spring onion/scallion": "daun_bawang",
    "lemon": "lemon",
    "lettuce": "selada",
    "lime": "jeruk_nipis",
    "mushroom": "jamur",
    "onion": "bawang_bombay",
    "papaya": "pepaya",
    "pea/pea food": "kacang_polong",
    "potato": "kentang",
    "pumpkin": "labu",
    "radish/daikon": "lobak",
    "sweet potato": "ubi",
    "tomato": "tomat",
    "turnip": "lobak",
    "zucchini/courgette": "zucchini",
}

SOURCE_DATASETS = [
    "bahan_langka_id",
    "jeruk_nipis",
    "deteksi_rempah_2",
    "biteshub",
    "ingredients_detection",
    "sayur_hf",
    "bahan_makanan_irt",
]

IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")


def parse_yolo_line_to_bbox(parts):
    """Convert standard YOLO bbox (5 tokens) OR YOLO polygon (>5 tokens) to (cx, cy, w, h)."""
    vals = [float(x) for x in parts[1:]]
    if len(vals) == 4:
        cx, cy, bw, bh = vals
    elif len(vals) >= 6 and len(vals) % 2 == 0:
        xs = vals[0::2]
        ys = vals[1::2]
        x1, x2 = min(xs), max(xs)
        y1, y2 = min(ys), max(ys)
        cx = (x1 + x2) / 2.0
        cy = (y1 + y2) / 2.0
        bw = x2 - x1
        bh = y2 - y1
    else:
        return None

    cx = max(0.0, min(1.0, cx))
    cy = max(0.0, min(1.0, cy))
    bw = max(0.0, min(1.0, bw))
    bh = max(0.0, min(1.0, bh))
    if bw < 0.005 or bh < 0.005:
        return None
    return (cx, cy, bw, bh)


def find_split_pairs(ds_dir):
    """Return list of (split_target, img_dir, lbl_dir) where split_target in {'train','val'}."""
    candidates = [
        ("train", "train/images", "train/labels"),
        ("val", "valid/images", "valid/labels"),
        ("val", "val/images", "val/labels"),
        ("train", "images/train", "labels/train"),
        ("val", "images/val", "labels/val"),
        # Fold small 'test' splits into 'val' only if needed; here keep train/val clean
        ("val", "test/images", "test/labels"),
        ("val", "images/test", "labels/test"),
    ]
    found = []
    seen = set()
    for target, irel, lrel in candidates:
        idir = ds_dir / irel
        ldir = ds_dir / lrel
        if idir.is_dir() and ldir.is_dir() and str(idir) not in seen:
            seen.add(str(idir))
            found.append((target, idir, ldir))
    return found


def link_or_copy(src: Path, dst: Path):
    if dst.exists():
        return
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def collect_records():
    """Read all 7 datasets, remap labels, convert polygons -> boxes."""
    records_by_split = {"train": [], "val": []}
    unmapped = Counter()
    converted_polys = 0

    for ds_name in SOURCE_DATASETS:
        ds_dir = DATASETS_ROOT / ds_name
        yp = ds_dir / "data.yaml"
        if not yp.is_file():
            print(f"[skip] {ds_name}: no data.yaml")
            continue

        cfg = yaml.safe_load(yp.read_text(encoding="utf-8", errors="ignore"))
        raw_names = cfg.get("names", {})
        if isinstance(raw_names, list):
            raw_names = {i: n for i, n in enumerate(raw_names)}

        id_map = {}
        for rid, rname in raw_names.items():
            key = str(rname).strip().lower()
            if key in RAW_TO_CANONICAL:
                target = RAW_TO_CANONICAL[key]
                if target is not None:
                    id_map[int(rid)] = CLASS_TO_ID[target]
            else:
                unmapped[f"{ds_name}:{rname}"] += 1

        ds_kept = Counter()
        for target_split, idir, ldir in find_split_pairs(ds_dir):
            # Map stem -> image path
            img_by_stem = {}
            for p in idir.iterdir():
                if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
                    img_by_stem[p.stem] = p

            for lbl_path in ldir.glob("*.txt"):
                img_path = img_by_stem.get(lbl_path.stem)
                if img_path is None:
                    continue
                new_lines = []
                present_cids = set()
                for raw_line in lbl_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                    parts = raw_line.strip().split()
                    if len(parts) < 5:
                        continue
                    try:
                        rid = int(float(parts[0]))
                    except ValueError:
                        continue
                    new_cid = id_map.get(rid)
                    if new_cid is None:
                        continue
                    if len(parts) > 5:
                        converted_polys += 1
                    bbox = parse_yolo_line_to_bbox(parts)
                    if bbox is None:
                        continue
                    cx, cy, bw, bh = bbox
                    new_lines.append(f"{new_cid} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")
                    present_cids.add(new_cid)

                if not new_lines:
                    continue

                records_by_split[target_split].append(
                    {
                        "ds": ds_name,
                        "img": img_path,
                        "lines": new_lines,
                        "cids": present_cids,
                    }
                )
                ds_kept[target_split] += 1

        print(f"[read] {ds_name:22s}: train={ds_kept['train']:5d}, val={ds_kept['val']:4d}")

    print(f"[info] Converted {converted_polys} polygon annotations to bounding boxes.")
    if unmapped:
        print(f"[info] Dropped {len(unmapped)} unmapped non-target classes (mostly western fruits in sayur_hf).")
    return records_by_split


def select_balanced_train(train_records, max_per_class=1200, min_rare_oversample_target=180):
    """Balance train records:
    - Always keep every image containing any class with total count <= max_per_class.
    - Cap images whose ONLY classes are already over max_per_class (keeping diverse sources).
    - Oversample ultra-rare classes (like bahan_langka_id) up to min_rare_oversample_target
      by duplicating train entries with distinct copy suffixes.
    """
    rng = random.Random(42)

    # First pass: count raw image frequency per class
    raw_img_freq = Counter()
    for rec in train_records:
        for cid in rec["cids"]:
            raw_img_freq[cid] += 1

    # Shuffle deterministically, prioritizing smaller/curated Indonesian datasets first
    ds_priority = {
        "bahan_langka_id": 0,
        "jeruk_nipis": 1,
        "deteksi_rempah_2": 2,
        "biteshub": 3,
        "ingredients_detection": 4,
        "sayur_hf": 5,
        "bahan_makanan_irt": 6,
    }
    shuffled = list(train_records)
    rng.shuffle(shuffled)
    shuffled.sort(key=lambda r: ds_priority.get(r["ds"], 9))

    selected = []
    cur_freq = Counter()
    for rec in shuffled:
        # Keep if ANY class in this image is still below max_per_class
        if any(cur_freq[cid] < max_per_class for cid in rec["cids"]):
            selected.append((rec, 0))
            for cid in rec["cids"]:
                cur_freq[cid] += 1

    # Gentle oversampling for ultra-rare classes (< min_rare_oversample_target images)
    by_cid = defaultdict(list)
    for rec, _ in selected:
        for cid in rec["cids"]:
            by_cid[cid].append(rec)

    extra = []
    for cid in range(len(CANONICAL_CLASSES)):
        have = cur_freq[cid]
        if 0 < have < min_rare_oversample_target:
            pool = by_cid[cid]
            needed = min_rare_oversample_target - have
            # Cap oversampling at 5x max so we don't memorize 1 image 20 times
            needed = min(needed, have * 4)
            for i in range(needed):
                rec = pool[i % len(pool)]
                copy_idx = (i // len(pool)) + 1
                extra.append((rec, copy_idx))
                for c2 in rec["cids"]:
                    cur_freq[c2] += 1

    return selected + extra


def select_balanced_val(val_records, max_per_class=220):
    """Keep val fast & representative (never oversampled!)."""
    rng = random.Random(42)
    ds_priority = {
        "bahan_langka_id": 0,
        "jeruk_nipis": 1,
        "deteksi_rempah_2": 2,
        "biteshub": 3,
        "ingredients_detection": 4,
        "sayur_hf": 5,
        "bahan_makanan_irt": 6,
    }
    shuffled = list(val_records)
    rng.shuffle(shuffled)
    shuffled.sort(key=lambda r: ds_priority.get(r["ds"], 9))

    selected = []
    cur_freq = Counter()
    for rec in shuffled:
        if any(cur_freq[cid] < max_per_class for cid in rec["cids"]):
            selected.append((rec, 0))
            for cid in rec["cids"]:
                cur_freq[cid] += 1
    return selected


def write_merged(out_dir, train_items, val_items):
    for sub in ("images/train", "images/val", "labels/train", "labels/val"):
        p = out_dir / sub
        if p.exists():
            shutil.rmtree(p)
        p.mkdir(parents=True, exist_ok=True)

    split_box_counts = {"train": Counter(), "val": Counter()}
    split_img_counts = {"train": Counter(), "val": Counter()}

    for split_name, items in (("train", train_items), ("val", val_items)):
        for idx, (rec, copy_idx) in enumerate(items, start=1):
            suffix = f"_os{copy_idx}" if copy_idx > 0 else ""
            stem = f"{rec['ds']}_{idx:06d}{suffix}"
            ext = rec["img"].suffix.lower()
            dst_img = out_dir / "images" / split_name / f"{stem}{ext}"
            dst_lbl = out_dir / "labels" / split_name / f"{stem}.txt"
            link_or_copy(rec["img"], dst_img)
            dst_lbl.write_text("\n".join(rec["lines"]) + "\n", encoding="utf-8")
            for cid in rec["cids"]:
                split_img_counts[split_name][cid] += 1
            for line in rec["lines"]:
                cid = int(line.split()[0])
                split_box_counts[split_name][cid] += 1

    yaml_lines = [
        f"path: {out_dir.as_posix()}",
        "train: images/train",
        "val: images/val",
        "",
        f"nc: {len(CANONICAL_CLASSES)}",
        "names:",
    ]
    for idx, cname in enumerate(CANONICAL_CLASSES):
        yaml_lines.append(f"  {idx}: {cname}")
    (out_dir / "data.yaml").write_text("\n".join(yaml_lines) + "\n", encoding="utf-8")

    return split_img_counts, split_box_counts


def main():
    parser = argparse.ArgumentParser(description="Merge all DapurVision YOLOv8 datasets into one balanced dataset.")
    parser.add_argument("--max-train-per-class", type=int, default=1000, help="Max train images per dominant class (default: 1000)")
    parser.add_argument("--max-val-per-class", type=int, default=200, help="Max val images per dominant class (default: 200)")
    parser.add_argument("--rare-target", type=int, default=160, help="Oversample target for rare train classes (default: 160)")
    args = parser.parse_args()

    print("=== STEP 1: Scanning & normalizing all 7 datasets ===")
    records = collect_records()

    print("\n=== STEP 2: Balancing train & val splits ===")
    train_items = select_balanced_train(
        records["train"],
        max_per_class=args.max_train_per_class,
        min_rare_oversample_target=args.rare_target,
    )
    val_items = select_balanced_val(
        records["val"],
        max_per_class=args.max_val_per_class,
    )
    print(f"Selected: train={len(train_items)} images, val={len(val_items)} images")

    print("\n=== STEP 3: Writing merged dataset to datasets/dapurvision_merged/ ===")
    img_counts, box_counts = write_merged(OUT_DIR, train_items, val_items)

    print(f"\n=== MERGED DATASET SUMMARY ({len(CANONICAL_CLASSES)} classes) ===")
    print(f"{'ID':>2s}  {'Class':18s} {'TrImg':>6s} {'VaImg':>6s} {'TrBox':>7s} {'VaBox':>7s}")
    empty_classes = []
    for cid, cname in enumerate(CANONICAL_CLASSES):
        ti = img_counts["train"][cid]
        vi = img_counts["val"][cid]
        tb = box_counts["train"][cid]
        vb = box_counts["val"][cid]
        print(f"{cid:2d}  {cname:18s} {ti:6d} {vi:6d} {tb:7d} {vb:7d}")
        if ti == 0:
            empty_classes.append(cname)

    print(f"\nTotal train images: {len(train_items)}")
    print(f"Total val images  : {len(val_items)}")
    print(f"Output data.yaml  : {OUT_DIR / 'data.yaml'}")
    if empty_classes:
        print(f"WARNING empty classes: {empty_classes}")


if __name__ == "__main__":
    main()
