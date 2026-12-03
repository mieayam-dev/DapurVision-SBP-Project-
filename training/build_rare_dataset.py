"""Build an auto-labeled YOLOv8 dataset for 6 rare Indonesian kitchen ingredients:
  0: nangka_muda    (Nangka muda / young jackfruit)
  1: labu_siam      (Labu siam / chayote)
  2: kacang_panjang (Kacang panjang / yardlong bean)
  3: cengkeh        (Cengkeh / dried cloves)
  4: kayu_manis     (Kayu manis / cinnamon sticks)
  5: gula_merah     (Gula merah / palm sugar)

Sources:
  - Wikimedia Commons official MediaWiki API (CC / public domain real photos)
  - Openverse official public API (CC-licensed photos)

Auto-labeling:
  - Gemini Vision (Interactions API using GEMINI_API_KEY from .env) to both
    verify the photo actually shows the raw ingredient (rejecting trees,
    drawings, flowers, or unrelated photos) and output tight [ymin, xmin,
    ymax, xmax] bounding boxes converted to YOLOv8 format.

Output:
  datasets/bahan_langka_id/
    data.yaml
    images/{train,val}/
    labels/{train,val}/
    preview_autolabel.jpg
"""

import argparse
import base64
import hashlib
import io
import json
import os
import random
import re
import shutil
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = PROJECT_ROOT / ".env"
OUT_DIR = PROJECT_ROOT / "datasets" / "bahan_langka_id"

HEADERS = {
    "User-Agent": "DapurVisionDatasetBuilder/1.0 (https://github.com/mieayam-dev/DapurVision-SBP-Project-; educational project)"
}

CLASSES = [
    {
        "id": 0,
        "name": "nangka_muda",
        "label_id": "Nangka muda",
        "prompt_desc": (
            "young green jackfruit (nangka muda / green unripe spiky jackfruit fruit, "
            "halved green jackfruit, or peeled/chopped pale raw young jackfruit chunks). "
            "REJECT if it only shows a tall tree from far away, leaves only, botanical drawing, "
            "sweet bright-yellow ripe jackfruit bulbs only, or a cooked curry/gudeg dish."
        ),
        "queries": [
            "young jackfruit",
            "green jackfruit",
            "nangka muda",
            "unripe jackfruit fruit",
            "jackfruit cut raw",
            "Artocarpus heterophyllus green fruit",
            "jackfruit market",
        ],
    },
    {
        "id": 1,
        "name": "labu_siam",
        "label_id": "Labu siam",
        "prompt_desc": (
            "chayote / labu siam (pear-shaped light green wrinkled/ridged squash vegetable, "
            "whole or halved raw chayote). REJECT drawings, vines/leaves without fruit, or cooked soup."
        ),
        "queries": [
            "chayote",
            "Sechium edule fruit",
            "labu siam",
            "chayote squash",
            "chayote market",
            "chayote vegetable",
        ],
    },
    {
        "id": 2,
        "name": "kacang_panjang",
        "label_id": "Kacang panjang",
        "prompt_desc": (
            "yardlong beans / kacang panjang (very long slender green bean pods, bundled or loose, "
            "whole or cut raw long beans). REJECT dry seeds only, flowers, drawings, or cooked stir-fry."
        ),
        "queries": [
            "yardlong bean",
            "kacang panjang",
            "Vigna unguiculata sesquipedalis",
            "chinese long beans",
            "asparagus bean",
            "long beans market",
        ],
    },
    {
        "id": 3,
        "name": "cengkeh",
        "label_id": "Cengkeh",
        "prompt_desc": (
            "cloves spice / cengkeh (small dark brown nail-shaped dried flower buds, single or "
            "pile/bowl of dried cloves). If there is a dense pile/cluster of cloves, draw tight "
            "bounding box(es) around the visible pile(s) or distinct groups of cloves. "
            "REJECT botanical drawings, clove trees/leaves without dried cloves, or powder only."
        ),
        "queries": [
            "dried cloves spice",
            "Syzygium aromaticum dried",
            "cengkeh",
            "whole cloves",
            "clove buds spice",
            "cloves bowl",
        ],
    },
    {
        "id": 4,
        "name": "kayu_manis",
        "label_id": "Kayu manis",
        "prompt_desc": (
            "cinnamon sticks / kayu manis (rolled brown dried bark quills/sticks, single stick, "
            "bundle, or multiple sticks). Draw tight boxes around distinct cinnamon sticks or "
            "tightly tied bundles. REJECT cinnamon powder only, trees, leaves, drawings, or baked goods."
        ),
        "queries": [
            "cinnamon sticks",
            "kayu manis",
            "Cinnamomum verum bark",
            "ceylon cinnamon quills",
            "cassia cinnamon sticks",
            "cinnamon bark spice",
        ],
    },
    {
        "id": 5,
        "name": "gula_merah",
        "label_id": "Gula merah",
        "prompt_desc": (
            "Indonesian palm sugar / coconut sugar blocks / gula merah / gula jawa / gula aren / jaggery "
            "(solid brown cylindrical, dome-shaped, disc-shaped, or chopped chunks of dark brown palm sugar). "
            "REJECT palm trees, liquid syrup bottles only, white granulated sugar, or finished desserts."
        ),
        "queries": [
            "palm sugar",
            "gula merah",
            "gula jawa",
            "gula aren",
            "jaggery blocks",
            "coconut palm sugar cakes",
            "palm sugar market",
        ],
    },
]

BAD_TITLE_WORDS = (
    "drawing",
    "illustration",
    "botanical",
    "diagram",
    "stamp",
    "map",
    "logo",
    "icon",
    "herbarium",
    "specimen",
    "painting",
    "sketch",
    "engraving",
    "microscop",
    "pollen",
    "chromosome",
    "flower",
    "blossom",
    "tree",
    "forest",
    "plantation",
    "leaf",
    "leaves",
    "foliage",
    "seedling",
    "sapling",
    "portrait",
    "people",
    "festival",
    "book",
    "page",
    "chart",
    "graph",
    "flag",
    "coat of arms",
    "gudeg",
    "curry",
    "soup",
    "salad",
    "cake",
    "dessert",
    "bread",
    "roll",
    "buns",
    "tea",
    "coffee",
    "latte",
    "pie",
    "cookie",
    "biscuit",
    "candy",
    "syrup",
    "bottle",
)


def load_env_key():
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        return key
    if ENV_PATH.is_file():
        for line in ENV_PATH.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if line.startswith("GEMINI_API_KEY="):
                val = line.split("=", 1)[1].strip().strip('"').strip("'")
                if val:
                    return val
    raise RuntimeError("GEMINI_API_KEY tidak ditemukan di .env atau environment.")


def title_looks_bad(text):
    low = (text or "").lower()
    return any(w in low for w in BAD_TITLE_WORDS)


def fetch_wikimedia_urls(query, limit=30):
    url = "https://commons.wikimedia.org/w/api.php"
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrnamespace": 6,
        "gsrsearch": f"{query} filetype:bitmap",
        "gsrlimit": min(50, limit),
        "prop": "imageinfo",
        "iiprop": "url|mime|size",
        "iiurlwidth": 800,
    }
    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=20)
        if not resp.ok:
            return []
        pages = resp.json().get("query", {}).get("pages", {})
    except Exception:
        return []

    results = []
    for page in pages.values():
        title = page.get("title", "")
        if title_looks_bad(title):
            continue
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        mime = (info.get("mime") or "").lower()
        if mime not in ("image/jpeg", "image/png", "image/webp"):
            continue
        w = int(info.get("width") or 0)
        h = int(info.get("height") or 0)
        if w < 260 or h < 260:
            continue
        img_url = info.get("thumburl") or info.get("url")
        if img_url:
            results.append(("wikimedia", img_url, title))
    return results


def fetch_openverse_urls(query, limit=30):
    url = "https://api.openverse.org/v1/images/"
    params = {
        "q": query,
        "page_size": min(50, limit),
        "extension": "jpg",
    }
    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=20)
        if not resp.ok:
            return []
        items = resp.json().get("results", [])
    except Exception:
        return []

    results = []
    for it in items:
        title = it.get("title") or ""
        tags = " ".join(t.get("name", "") for t in (it.get("tags") or []) if isinstance(t, dict))
        if title_looks_bad(f"{title} {tags}"):
            continue
        w = int(it.get("width") or 0)
        h = int(it.get("height") or 0)
        if (w and w < 260) or (h and h < 260):
            continue
        img_url = it.get("url") or it.get("thumbnail")
        if img_url:
            results.append(("openverse", img_url, title))
    return results


def download_and_normalize_image(url, dest_path):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        if not resp.ok or len(resp.content) < 5000:
            return None
        img = Image.open(io.BytesIO(resp.content))
        img.load()
        if img.mode != "RGB":
            img = img.convert("RGB")
        w, h = img.size
        if min(w, h) < 220 or max(w, h) / max(1, min(w, h)) > 3.2:
            return None
        max_side = 960
        if max(w, h) > max_side:
            scale = max_side / float(max(w, h))
            img = img.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=90)
        data = buf.getvalue()
        digest = hashlib.md5(data).hexdigest()
        dest_path.write_bytes(data)
        return digest
    except Exception:
        return None


def collect_images(raw_root, target_per_class):
    raw_root.mkdir(parents=True, exist_ok=True)
    summary = {}
    for cls in CLASSES:
        cname = cls["name"]
        cdir = raw_root / cname
        cdir.mkdir(parents=True, exist_ok=True)

        existing = sorted(cdir.glob("*.jpg"))
        seen_hashes = set()
        for p in existing:
            seen_hashes.add(hashlib.md5(p.read_bytes()).hexdigest())

        if len(existing) >= target_per_class:
            print(f"[collect] {cname}: already has {len(existing)} images, skipping download.")
            summary[cname] = len(existing)
            continue

        candidates = []
        seen_urls = set()
        for q in cls["queries"]:
            for src, u, title in fetch_wikimedia_urls(q, limit=30):
                if u not in seen_urls:
                    seen_urls.add(u)
                    candidates.append((src, u, title))
            time.sleep(0.25)

        if len(candidates) < target_per_class * 2:
            for q in cls["queries"][:4]:
                for src, u, title in fetch_openverse_urls(q, limit=30):
                    if u not in seen_urls:
                        seen_urls.add(u)
                        candidates.append((src, u, title))
                time.sleep(0.3)

        print(f"[collect] {cname}: found {len(candidates)} candidate URLs, downloading up to {target_per_class}...")
        count = len(existing)
        idx = count + 1
        for src, u, _title in candidates:
            if count >= target_per_class:
                break
            dest = cdir / f"{cname}_{idx:04d}.jpg"
            digest = download_and_normalize_image(u, dest)
            if digest is None:
                if dest.exists():
                    dest.unlink(missing_ok=True)
                continue
            if digest in seen_hashes:
                dest.unlink(missing_ok=True)
                continue
            seen_hashes.add(digest)
            count += 1
            idx += 1
            if src == "wikimedia":
                time.sleep(0.12)
        print(f"[collect] {cname}: saved {count} unique photos.")
        summary[cname] = count
    return summary


LABEL_SCHEMA = {
    "type": "object",
    "properties": {
        "valid": {"type": "boolean"},
        "reason": {"type": "string"},
        "boxes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "box_2d": {
                        "type": "array",
                        "items": {"type": "integer"},
                    }
                },
                "required": ["box_2d"],
            },
        },
    },
    "required": ["valid", "reason", "boxes"],
}


def extract_interaction_text(data):
    chunks = []
    for step in data.get("steps") or []:
        if isinstance(step, dict) and step.get("type") == "model_output":
            for part in step.get("content") or []:
                if isinstance(part, dict) and part.get("type") == "text":
                    chunks.append(part.get("text", ""))
    if not chunks:
        for out in data.get("outputs") or []:
            if isinstance(out, dict) and out.get("type") == "text":
                chunks.append(out.get("text", ""))
    return "".join(chunks)


def extract_json_object(raw_text):
    text = str(raw_text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    s = text.find("{")
    e = text.rfind("}")
    if s != -1 and e != -1 and e > s:
        text = text[s : e + 1]
    return json.loads(text)


def label_single_image(api_key, img_path, cls_info):
    img_bytes = img_path.read_bytes()
    b64 = base64.b64encode(img_bytes).decode("ascii")
    prompt = (
        f"You are an expert object detection annotator creating a clean YOLOv8 dataset.\n"
        f"Target ingredient class: {cls_info['label_id']} ({cls_info['name']}).\n"
        f"Definition & rejection rules: {cls_info['prompt_desc']}\n\n"
        "Instructions:\n"
        "1. First decide if this photo clearly shows the RAW target ingredient (valid=true) or NOT (valid=false).\n"
        "2. If valid=true, return tight bounding boxes for every clearly visible instance (or tight group box if "
        "small items like cloves/long beans form a dense pile) as box_2d = [ymin, xmin, ymax, xmax] integers in 0..1000.\n"
        "3. Do NOT draw boxes around hands, tables, backgrounds, plates, or other unrelated ingredients.\n"
        "4. If valid=false, return boxes: [].\n"
        "Return ONLY valid JSON matching the schema."
    )

    url = "https://generativelanguage.googleapis.com/v1beta/interactions"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }
    models = [
        ("gemini-3.5-flash-lite", True),
        ("gemini-3.5-flash", True),
        ("gemini-3.1-flash-lite", False),
    ]

    for attempt in range(4):
        for model_name, use_schema in models:
            body = {
                "model": model_name,
                "input": [
                    {"type": "text", "text": prompt},
                    {"type": "image", "data": b64, "mime_type": "image/jpeg"},
                ],
                "store": False,
                "generation_config": {"temperature": 0.0},
            }
            if use_schema:
                body["response_mime_type"] = "application/json"
                body["response_format"] = LABEL_SCHEMA
            try:
                resp = requests.post(url, headers=headers, json=body, timeout=30)
            except requests.RequestException:
                time.sleep(1.5)
                continue

            if resp.status_code == 429:
                wait = min(15.0, 2.0 * (attempt + 1))
                time.sleep(wait)
                continue
            if resp.status_code in (400, 404, 500, 502, 503, 504):
                time.sleep(1.0)
                continue
            if not resp.ok:
                continue

            try:
                text = extract_interaction_text(resp.json())
                parsed = extract_json_object(text)
            except Exception:
                continue

            valid = bool(parsed.get("valid", False))
            reason = str(parsed.get("reason", ""))[:160]
            raw_boxes = parsed.get("boxes") if isinstance(parsed.get("boxes"), list) else []
            clean_boxes = []
            for item in raw_boxes:
                b = item.get("box_2d") if isinstance(item, dict) else item
                if not isinstance(b, list) or len(b) != 4:
                    continue
                try:
                    y1, x1, y2, x2 = [max(0, min(1000, int(round(float(v))))) for v in b]
                except (TypeError, ValueError):
                    continue
                if y2 <= y1 + 15 or x2 <= x1 + 15:
                    continue
                clean_boxes.append([y1, x1, y2, x2])

            if not valid or not clean_boxes:
                return {"valid": False, "reason": reason, "boxes": [], "model": model_name}
            return {"valid": True, "reason": reason, "boxes": clean_boxes, "model": model_name}
        time.sleep(1.5 * (attempt + 1))

    return {"valid": False, "reason": "api_failed", "boxes": [], "model": None}


def run_autolabel(api_key, raw_root, cache_path, workers=4, max_valid_per_class=60):
    cache = {}
    if cache_path.is_file():
        try:
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            cache = {}

    for cls in CLASSES:
        cname = cls["name"]
        cdir = raw_root / cname
        images = sorted(cdir.glob("*.jpg"))
        already_valid = sum(
            1 for p in images
            if (cache.get(f"{cname}/{p.name}") or {}).get("valid")
        )
        todo = [p for p in images if f"{cname}/{p.name}" not in cache]
        print(f"[label] {cname}: total={len(images)}, cached_valid={already_valid}, to_label={len(todo)}")
        if already_valid >= max_valid_per_class or not todo:
            continue

        valid_count = already_valid
        done_count = 0
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futs = {}
            for p in todo:
                futs[pool.submit(label_single_image, api_key, p, cls)] = p
            for fut in as_completed(futs):
                p = futs[fut]
                key = f"{cname}/{p.name}"
                try:
                    res = fut.result()
                except Exception as exc:
                    res = {"valid": False, "reason": str(exc)[:120], "boxes": [], "model": None}
                cache[key] = res
                done_count += 1
                if res.get("valid"):
                    valid_count += 1
                if done_count % 10 == 0 or done_count == len(todo):
                    cache_path.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")
                    print(f"  [label] {cname}: {done_count}/{len(todo)} checked -> {valid_count} valid")
        cache_path.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")
    return cache


def export_yolo_dataset(raw_root, cache, out_dir, val_ratio=0.2):
    for sub in ("images/train", "images/val", "labels/train", "labels/val"):
        p = out_dir / sub
        if p.exists():
            shutil.rmtree(p)
        p.mkdir(parents=True, exist_ok=True)

    rng = random.Random(42)
    stats = {}
    samples_for_preview = {}

    for cls in CLASSES:
        cid = cls["id"]
        cname = cls["name"]
        cdir = raw_root / cname
        valid_items = []
        for p in sorted(cdir.glob("*.jpg")):
            entry = cache.get(f"{cname}/{p.name}")
            if entry and entry.get("valid") and entry.get("boxes"):
                valid_items.append((p, entry["boxes"]))

        rng.shuffle(valid_items)
        n_val = max(1, int(round(len(valid_items) * val_ratio))) if len(valid_items) >= 5 else 0
        val_set = valid_items[:n_val]
        train_set = valid_items[n_val:]

        for split_name, subset in (("train", train_set), ("val", val_set)):
            for img_path, boxes in subset:
                dst_img = out_dir / "images" / split_name / img_path.name
                dst_lbl = out_dir / "labels" / split_name / f"{img_path.stem}.txt"
                shutil.copy2(img_path, dst_img)
                lines = []
                for y1, x1, y2, x2 in boxes:
                    cx = ((x1 + x2) / 2.0) / 1000.0
                    cy = ((y1 + y2) / 2.0) / 1000.0
                    bw = (x2 - x1) / 1000.0
                    bh = (y2 - y1) / 1000.0
                    cx = max(0.0, min(1.0, cx))
                    cy = max(0.0, min(1.0, cy))
                    bw = max(0.01, min(1.0, bw))
                    bh = max(0.01, min(1.0, bh))
                    lines.append(f"{cid} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")
                dst_lbl.write_text("\n".join(lines) + "\n", encoding="utf-8")

        stats[cname] = {"train": len(train_set), "val": len(val_set), "total": len(valid_items)}
        samples_for_preview[cname] = valid_items[:4]

    yaml_lines = [
        f"path: {out_dir.as_posix()}",
        "train: images/train",
        "val: images/val",
        "",
        f"nc: {len(CLASSES)}",
        "names:",
    ]
    for cls in CLASSES:
        yaml_lines.append(f"  {cls['id']}: {cls['name']}")
    (out_dir / "data.yaml").write_text("\n".join(yaml_lines) + "\n", encoding="utf-8")

    # Build visual preview montage (6 rows x 4 cols)
    cell_w, cell_h = 300, 240
    cols = 4
    rows = len(CLASSES)
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (24, 24, 24))
    draw_all = ImageDraw.Draw(canvas)
    colors = [
        (34, 197, 94),
        (59, 130, 246),
        (234, 179, 8),
        (239, 68, 68),
        (168, 85, 247),
        (249, 115, 22),
    ]
    for r, cls in enumerate(CLASSES):
        cname = cls["name"]
        color = colors[r % len(colors)]
        for c, (img_path, boxes) in enumerate(samples_for_preview.get(cname, [])[:cols]):
            im = Image.open(img_path).convert("RGB")
            im.thumbnail((cell_w - 8, cell_h - 26), Image.Resampling.LANCZOS)
            ox = c * cell_w + (cell_w - im.width) // 2
            oy = r * cell_h + 22 + (cell_h - 26 - im.height) // 2
            canvas.paste(im, (ox, oy))
            for y1, x1, y2, x2 in boxes:
                bx1 = ox + int(x1 / 1000.0 * im.width)
                by1 = oy + int(y1 / 1000.0 * im.height)
                bx2 = ox + int(x2 / 1000.0 * im.width)
                by2 = oy + int(y2 / 1000.0 * im.height)
                draw_all.rectangle([bx1, by1, bx2, by2], outline=color, width=3)
            draw_all.rectangle([c * cell_w, r * cell_h, (c + 1) * cell_w, r * cell_h + 20], fill=color)
            draw_all.text((c * cell_w + 6, r * cell_h + 4), f"{cls['label_id']} ({len(boxes)} box)", fill=(255, 255, 255))

    preview_path = out_dir / "preview_autolabel.jpg"
    canvas.save(preview_path, quality=88)
    return stats, preview_path


def main():
    parser = argparse.ArgumentParser(description="Build auto-labeled YOLO dataset for 6 rare Indonesian ingredients.")
    parser.add_argument("--target-raw", type=int, default=75, help="Candidate raw photos to download per class (default: 75)")
    parser.add_argument("--max-valid", type=int, default=65, help="Target valid auto-labeled images per class (default: 65)")
    parser.add_argument("--workers", type=int, default=4, help="Parallel Gemini auto-label workers (default: 4)")
    parser.add_argument("--skip-download", action="store_true", help="Skip downloading and only run labeling/export")
    args = parser.parse_args()

    api_key = load_env_key()
    raw_root = OUT_DIR / "_raw"
    cache_path = OUT_DIR / "_autolabel_cache.json"

    if not args.skip_download:
        print("=== STAGE 1: Collecting open-license photos (Wikimedia Commons + Openverse) ===")
        collect_images(raw_root, target_per_class=args.target_raw)

    print("\n=== STAGE 2: Auto-labeling bounding boxes with Gemini Vision ===")
    cache = run_autolabel(api_key, raw_root, cache_path, workers=args.workers, max_valid_per_class=args.max_valid)

    print("\n=== STAGE 3: Exporting YOLOv8 train/val split & preview montage ===")
    stats, preview_path = export_yolo_dataset(raw_root, cache, OUT_DIR)
    print("\n=== FINAL DATASET SUMMARY ===")
    total_all = 0
    for cname, st in stats.items():
        total_all += st["total"]
        print(f"  {cname:16s}: total={st['total']:3d} (train={st['train']:3d}, val={st['val']:2d})")
    print(f"  TOTAL VALID LABELED: {total_all}")
    print(f"  data.yaml: {OUT_DIR / 'data.yaml'}")
    print(f"  preview  : {preview_path}")


if __name__ == "__main__":
    main()
