import base64
import html
import json
import os
import re
import socket
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(BASE_DIR, "web")
MODELS_DIR = os.path.join(BASE_DIR, "models")
DEFAULT_STOCK_MODEL = os.path.join(BASE_DIR, "yolov8n.pt")
ENV_PATH = os.path.join(BASE_DIR, ".env")

# Maps English and Indonesian dataset labels to clean Indonesian ingredient names.
CLASS_TRANSLATION = {
    "carrot": "Wortel",
    "carrots": "Wortel",
    "wortel": "Wortel",
    "broccoli": "Brokoli",
    "brokoli": "Brokoli",
    "cauliflower": "Kembang kol",
    "kembang kol": "Kembang kol",
    "apple": "Apel",
    "banana": "Pisang",
    "pisang": "Pisang",
    "orange": "Jeruk",
    "lime": "Jeruk nipis",
    "jeruk nipis": "Jeruk nipis",
    "kumquat": "Jeruk limau",
    "calamansi": "Jeruk limau",
    "lemon": "Lemon",
    "tomato": "Tomat",
    "tomatoes": "Tomat",
    "tomat": "Tomat",
    "spinach": "Bayam",
    "bayam": "Bayam",
    "water spinach": "Kangkung",
    "kale": "Kangkung",
    "kangkung": "Kangkung",
    "mustard greens": "Sawi hijau",
    "sawi": "Sawi hijau",
    "sawi hijau": "Sawi hijau",
    "napa cabbage": "Sawi putih",
    "sawi putih": "Sawi putih",
    "egg": "Telur",
    "eggs": "Telur",
    "chicken egg": "Telur",
    "telur": "Telur",
    "telur ayam": "Telur",
    "potato": "Kentang",
    "potatoes": "Kentang",
    "kentang": "Kentang",
    "sweet potato": "Ubi",
    "ubi": "Ubi",
    "cassava": "Singkong",
    "singkong": "Singkong",
    "cabbage": "Kol",
    "kol": "Kol",
    "kubis": "Kol",
    "chicken": "Ayam",
    "chicken meat": "Ayam",
    "chicken breast": "Ayam",
    "ayam": "Ayam",
    "daging ayam": "Ayam",
    "beef": "Daging sapi",
    "meat": "Daging sapi",
    "daging": "Daging sapi",
    "daging sapi": "Daging sapi",
    "pork": "Daging babi",
    "daging babi": "Daging babi",
    "fish": "Ikan",
    "ikan": "Ikan",
    "shrimp": "Udang",
    "prawn": "Udang",
    "udang": "Udang",
    "tofu": "Tahu",
    "tahu": "Tahu",
    "tempeh": "Tempe",
    "tempe": "Tempe",
    "chili": "Cabai",
    "chilli": "Cabai",
    "chili pepper": "Cabai",
    "red chili": "Cabai merah",
    "green chili": "Cabai hijau",
    "birds eye chili": "Cabai rawit",
    "small pepper": "Cabai rawit",
    "hot pepper": "Cabai rawit",
    "cabai": "Cabai",
    "cabe": "Cabai",
    "cabai merah": "Cabai merah",
    "cabe merah": "Cabai merah",
    "cabai rawit": "Cabai rawit",
    "cabe rawit": "Cabai rawit",
    "cabai hijau": "Cabai hijau",
    "cabe hijau": "Cabai hijau",
    "bell pepper": "Paprika",
    "capsicum": "Paprika",
    "paprika": "Paprika",
    "shallot": "Bawang merah",
    "shallots": "Bawang merah",
    "red onion": "Bawang merah",
    "bawang merah": "Bawang merah",
    "garlic": "Bawang putih",
    "bawang putih": "Bawang putih",
    "onion": "Bawang",
    "bawang": "Bawang",
    "bawang bombay": "Bawang bombay",
    "spring onion": "Daun bawang",
    "scallion": "Daun bawang",
    "green onion": "Daun bawang",
    "leek": "Daun bawang",
    "daun bawang": "Daun bawang",
    "celery": "Seledri",
    "seledri": "Seledri",
    "cucumber": "Timun",
    "timun": "Timun",
    "mentimun": "Timun",
    "eggplant": "Terong",
    "aubergine": "Terong",
    "terong": "Terong",
    "corn": "Jagung",
    "sweet corn": "Jagung",
    "jagung": "Jagung",
    "mushroom": "Jamur",
    "mushrooms": "Jamur",
    "jamur": "Jamur",
    "green bean": "Buncis",
    "green beans": "Buncis",
    "buncis": "Buncis",
    "long bean": "Kacang panjang",
    "yardlong bean": "Kacang panjang",
    "kacang panjang": "Kacang panjang",
    "bean sprout": "Tauge",
    "bean sprouts": "Tauge",
    "tauge": "Tauge",
    "toge": "Tauge",
    "ginger": "Jahe",
    "jahe": "Jahe",
    "turmeric": "Kunyit",
    "kunyit": "Kunyit",
    "galangal": "Lengkuas",
    "lengkuas": "Lengkuas",
    "laos": "Lengkuas",
    "lemongrass": "Serai",
    "serai": "Serai",
    "sereh": "Serai",
    "candlenut": "Kemiri",
    "kemiri": "Kemiri",
    "aromatic ginger": "Kencur",
    "kencur": "Kencur",
    "temulawak": "Temulawak",
    "clove": "Cengkeh",
    "cloves": "Cengkeh",
    "cengkih": "Cengkeh",
    "cengkeh": "Cengkeh",
    "coriander": "Ketumbar",
    "ketumbar": "Ketumbar",
    "biji ketumbar": "Ketumbar",
    "cumin": "Jinten",
    "jinten": "Jinten",
    "nutmeg": "Pala",
    "pala": "Pala",
    "black pepper": "Merica",
    "white pepper": "Merica",
    "merica": "Merica",
    "lada": "Merica",
    "star anise": "Bunga lawang",
    "bunga lawang": "Bunga lawang",
    "cinnamon": "Kayu manis",
    "kayu manis": "Kayu manis",
    "bay leaf": "Daun salam",
    "daun salam": "Daun salam",
    "kaffir lime leaf": "Daun jeruk",
    "daun jeruk": "Daun jeruk",
    "tamarind": "Asam jawa",
    "asam jawa": "Asam jawa",
    "avocado": "Alpukat",
    "alpukat": "Alpukat",
    "noodle": "Mie",
    "noodles": "Mie",
    "mie": "Mie",
    "rice": "Nasi",
    "nasi": "Nasi",
    "sausage": "Sosis",
    "hot dog": "Sosis",
    "sosis": "Sosis",
    "sandwich": "Roti isi",
    "pizza": "Pizza",
    "donut": "Donat",
    "cake": "Kue",
}

# Only edible COCO classes are accepted when running the stock yolov8n.pt model.
COCO_FOOD_CLASSES = {
    "banana",
    "apple",
    "sandwich",
    "orange",
    "broccoli",
    "carrot",
    "hot dog",
    "pizza",
    "donut",
    "cake",
}

_model_cache = {}


def load_dotenv():
    if not os.path.exists(ENV_PATH):
        return
    with open(ENV_PATH, "r", encoding="utf-8") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and val and key not in os.environ:
                os.environ[key] = val


def get_ai_config():
    load_dotenv()
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gemini_key:
        return ("gemini", gemini_key)
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        return ("groq", groq_key)
    return (None, None)


def resolve_model_paths():
    load_dotenv()
    env_model = os.environ.get("YOLO_MODEL_PATH", "").strip()
    if env_model:
        paths = []
        for part in env_model.split(","):
            raw = part.strip()
            if not raw:
                continue
            full = raw if os.path.isabs(raw) else os.path.join(BASE_DIR, raw)
            if os.path.isfile(full):
                paths.append(full)
        if paths:
            return paths

    if os.path.isdir(MODELS_DIR):
        found = []
        for fname in sorted(os.listdir(MODELS_DIR)):
            low = fname.lower()
            if not low.endswith(".pt"):
                continue
            if "lama" in low or "backup" in low:
                continue
            full = os.path.join(MODELS_DIR, fname)
            if os.path.isfile(full):
                found.append(full)
        if found:
            return found

    root_best = os.path.join(BASE_DIR, "best.pt")
    if os.path.isfile(root_best):
        return [root_best]
    return [DEFAULT_STOCK_MODEL]


def resolve_model_path():
    return resolve_model_paths()[0]


def is_custom_weights(path):
    return os.path.basename(path).lower() != "yolov8n.pt"


def format_models_label(paths):
    return " + ".join(os.path.basename(p) for p in paths)


def normalize_detected_label(raw_label):
    cleaned = re.sub(r"[_-]+", " ", str(raw_label or "").strip().lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return ""
    if cleaned in CLASS_TRANSLATION:
        return CLASS_TRANSLATION[cleaned]
    return cleaned[0].upper() + cleaned[1:]


def get_models():
    from ultralytics import YOLO

    active_paths = resolve_model_paths()
    loaded = []
    for path in active_paths:
        mtime = os.path.getmtime(path) if os.path.isfile(path) else None
        cached = _model_cache.get(path)
        if cached is None or cached[1] != mtime:
            _model_cache[path] = (YOLO(path), mtime)
        loaded.append((_model_cache[path][0], path))
    return loaded


def compute_iou(box_a, box_b):
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)
    iw = max(0.0, ix2 - ix1)
    ih = max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    denom = area_a + area_b - inter
    return inter / denom if denom > 0.0 else 0.0


def draw_ensemble_boxes(frame, boxes):
    import cv2

    canvas = frame.copy()
    h, w = canvas.shape[:2]
    scale = max(0.45, min(0.85, min(w, h) / 720.0))
    thickness = max(2, int(round(min(w, h) / 360.0)))
    box_color = (64, 89, 23)  # #175940 botanical green in BGR

    placed_labels = []
    for item in boxes:
        x1, y1, x2, y2 = [int(round(v)) for v in item["xyxy"]]
        x1 = max(0, min(w - 1, x1))
        y1 = max(0, min(h - 1, y1))
        x2 = max(0, min(w - 1, x2))
        y2 = max(0, min(h - 1, y2))
        cv2.rectangle(canvas, (x1, y1), (x2, y2), box_color, thickness)

        text = f"{item['label']} {int(round(item['conf'] * 100))}%"
        (tw, th), baseline = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, max(1, thickness - 1))
        pad_x, pad_y = 6, 4
        lw = tw + pad_x * 2
        lh = th + baseline + pad_y * 2
        tx1 = min(max(0, x1), max(0, w - lw - 1))
        ty1 = max(0, y1 - lh)

        for _ in range(8):
            overlap = any(
                not (tx1 + lw <= px1 or tx1 >= px2 or ty1 + lh <= py1 or ty1 >= py2)
                for px1, py1, px2, py2 in placed_labels
            )
            if not overlap:
                break
            next_y = ty1 + lh + 2
            if next_y + lh <= h:
                ty1 = next_y
            else:
                ty1 = max(0, ty1 - lh - 2)
                break

        ty2 = min(h - 1, ty1 + lh)
        tx2 = min(w - 1, tx1 + lw)
        placed_labels.append((tx1, ty1, tx2, ty2))
        cv2.rectangle(canvas, (tx1, ty1), (tx2, ty2), box_color, -1)
        cv2.putText(
            canvas,
            text,
            (tx1 + pad_x, ty2 - baseline - pad_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            scale,
            (255, 255, 255),
            max(1, thickness - 1),
            cv2.LINE_AA,
        )
    return canvas


def slugify(text):
    clean = re.sub(r"[^a-z0-9]+", "-", str(text or "").lower()).strip("-")
    return clean or "resep"


def build_recipe_prompt(ingredients, pantry):
    ing_list = ", ".join(ingredients)
    pantry_list = ", ".join(pantry) if pantry else "garam, bawang, minyak"
    return (
        "Kamu adalah koki instruktur masakan rumahan Indonesia yang teliti dan jelas. "
        f"Pengguna memiliki bahan utama berikut dari hasil deteksi foto: {ing_list}. "
        f"Bumbu dapur dasar yang tersedia: {pantry_list}. "
        "Buat tepat 3 rekomendasi resep masakan rumahan Indonesia yang realistis, lezat, dan praktis menggunakan bahan-bahan tersebut.\n\n"
        "Aturan wajib:\n"
        "- Gunakan Bahasa Indonesia yang natural dan jelas, tanpa karakter em dash.\n"
        "- Hanya buat resep dari bahan pangan yang aman dan layak dimakan manusia; abaikan nama benda non-makanan bila ada.\n"
        "- Setiap resep harus benar-benar memakai minimal satu bahan utama dari daftar pengguna.\n"
        "- Field difficulty hanya boleh bernilai 'Mudah', 'Sedang', atau 'Sulit'.\n"
        "- Field durationMinutes berupa bilangan bulat (menit).\n"
        "- Field coreIngredients berisi array nama bahan utama huruf kecil (sinkron dengan bahan pengguna bila dipakai).\n"
        "- Field pantryIngredients berisi array bumbu dasar huruf kecil.\n"
        "- Field ingredients berisi array lengkap objek {name, key, qty, pantry} dengan takaran spesifik (misal '2 siung', '1 ikat sedang', '500 ml', '1/2 sdt').\n"
        "- Field steps WAJIB LENGKAP dan DETAIL (7 sampai 9 langkah berurutan, masing-masing 2 hingga 3 kalimat jelas): jelaskan persiapan/cara memotong dan mencuci bahan, takaran minyak atau air, pengaturan besar api (kecil/sedang/besar), estimasi durasi tiap tahap (misal 2 sampai 3 menit), tanda visual/aroma kematangan (misal harum keemasan, mulai empuk, kuah mendidih), koreksi rasa, hingga cara penyajian.\n"
        "- Field tips berisi 1 sampai 2 kalimat tips dapur praktis agar hasil masakan tidak gagal (misal agar sayur tetap hijau segar atau bumbu lebih meresap).\n"
        "- Field youtubeQuery berisi kata kunci pencarian YouTube Bahasa Indonesia yang spesifik untuk video tutorial resep tersebut (misal 'resep cara memasak sayur bening bayam wortel rumahan').\n\n"
        "Kembalikan HANYA JSON valid sesuai skema."
    )


def extract_json_object(raw_text):
    text = str(raw_text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    return json.loads(text)


def sanitize_recipes(parsed):
    items = parsed.get("recipes") if isinstance(parsed, dict) else parsed
    if not isinstance(items, list) or not items:
        raise ValueError("Format resep dari AI kosong atau tidak valid.")

    cleaned = []
    seen_ids = set()
    for idx, item in enumerate(items[:6]):
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", "")).replace("\u2014", ",").strip()
        if not title:
            continue

        base_id = slugify(title)
        recipe_id = base_id if base_id not in seen_ids else f"{base_id}-{idx + 1}"
        seen_ids.add(recipe_id)

        difficulty = str(item.get("difficulty", "Mudah")).strip()
        if difficulty not in ("Mudah", "Sedang", "Sulit"):
            difficulty = "Mudah"

        try:
            duration = max(5, min(180, int(item.get("durationMinutes", 20))))
        except (TypeError, ValueError):
            duration = 20

        raw_ings = item.get("ingredients") if isinstance(item.get("ingredients"), list) else []
        ingredients = []
        core_keys = []
        pantry_keys = []

        for ing in raw_ings:
            if not isinstance(ing, dict):
                continue
            name = str(ing.get("name", "")).replace("\u2014", ",").strip()
            if not name:
                continue
            key = str(ing.get("key", name)).lower().strip()
            qty = str(ing.get("qty", "secukupnya")).replace("\u2014", ",").strip()
            is_pantry = bool(ing.get("pantry", False))
            ingredients.append({"name": name, "key": key, "qty": qty, "pantry": is_pantry})
            if is_pantry:
                pantry_keys.append(key)
            else:
                core_keys.append(key)

        if isinstance(item.get("coreIngredients"), list) and item["coreIngredients"]:
            core_keys = [str(k).lower().strip() for k in item["coreIngredients"] if str(k).strip()]
        if isinstance(item.get("pantryIngredients"), list) and item["pantryIngredients"]:
            pantry_keys = [str(k).lower().strip() for k in item["pantryIngredients"] if str(k).strip()]

        raw_steps = item.get("steps") if isinstance(item.get("steps"), list) else []
        steps = [str(s).replace("\u2014", ",").strip() for s in raw_steps if str(s).strip()]

        if not ingredients or not steps:
            continue

        tips = str(item.get("tips", "")).replace("\u2014", ",").strip()
        yt_query = (
            str(item.get("youtubeQuery", "")).replace("\u2014", " ").strip()
            or f"cara memasak resep {title}"
        )

        cleaned.append(
            {
                "id": recipe_id,
                "title": title,
                "subtitle": str(item.get("subtitle", "")).replace("\u2014", ",").strip()
                or "Resep rumahan dari bahan yang terdeteksi.",
                "durationMinutes": duration,
                "servings": str(item.get("servings", "2 porsi")).strip() or "2 porsi",
                "difficulty": difficulty,
                "coreIngredients": list(dict.fromkeys(core_keys)),
                "pantryIngredients": list(dict.fromkeys(pantry_keys)),
                "ingredients": ingredients,
                "steps": steps,
                "tips": tips,
                "youtubeQuery": yt_query,
            }
        )

    if not cleaned:
        raise ValueError("Tidak ada resep valid yang dapat diparsing dari respons AI.")
    return cleaned


def lookup_youtube_tutorial(recipe):
    query = recipe.get("youtubeQuery") or f"cara memasak resep {recipe['title']}"
    search_url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(query)
    recipe["youtubeSearchUrl"] = search_url
    recipe["youtubeVideoId"] = ""
    recipe["youtubeTitle"] = ""
    recipe["youtubeChannel"] = ""
    recipe["youtubeWatchUrl"] = search_url
    recipe["imageUrl"] = ""
    recipe["imageFallbackUrl"] = ""

    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8",
        }
        resp = requests.get(search_url, headers=headers, timeout=6)
        if not resp.ok:
            return recipe

        match = re.search(r"var ytInitialData = (\{.*?\});</script>", resp.text)
        if not match:
            return recipe

        yt_data = json.loads(match.group(1))
        sections = (
            yt_data.get("contents", {})
            .get("twoColumnSearchResultsRenderer", {})
            .get("primaryContents", {})
            .get("sectionListRenderer", {})
            .get("contents", [])
        )
        for sec in sections:
            for entry in sec.get("itemSectionRenderer", {}).get("contents", []):
                vr = entry.get("videoRenderer")
                if vr and vr.get("videoId"):
                    vid = str(vr["videoId"]).strip()
                    v_title = "".join(
                        r.get("text", "") for r in vr.get("title", {}).get("runs", [])
                    ).replace("\u2014", "-").strip()
                    channel = "".join(
                        r.get("text", "") for r in vr.get("ownerText", {}).get("runs", [])
                    ).replace("\u2014", "-").strip()
                    recipe["youtubeVideoId"] = vid
                    recipe["youtubeTitle"] = v_title
                    recipe["youtubeChannel"] = channel
                    recipe["youtubeWatchUrl"] = f"https://www.youtube.com/watch?v={vid}"
                    thumbs = vr.get("thumbnail", {}).get("thumbnails", [])
                    best_thumb = ""
                    if isinstance(thumbs, list) and thumbs:
                        raw_url = str(thumbs[-1].get("url") or "").strip()
                        if raw_url.startswith("//"):
                            raw_url = "https:" + raw_url
                        if raw_url.startswith("https://") and "hqdefault" not in raw_url:
                            best_thumb = raw_url
                    clean_16x9 = f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg"
                    recipe["imageUrl"] = best_thumb or clean_16x9
                    recipe["imageFallbackUrl"] = clean_16x9
                    return recipe
    except Exception:
        pass
    return recipe


def attach_youtube_tutorials(recipes):
    with ThreadPoolExecutor(max_workers=3) as pool:
        return list(pool.map(lookup_youtube_tutorial, recipes))


VISION_DETECT_SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "visual_clue": {"type": "string"},
                    "name": {"type": "string"},
                    "confidence": {"type": "number"},
                    "box_2d": {
                        "type": "array",
                        "items": {"type": "integer"},
                    },
                },
                "required": ["visual_clue", "name", "confidence", "box_2d"],
            },
        }
    },
    "required": ["items"],
}


def detect_ingredients_with_gemini_vision(api_key, jpeg_b64, img_w, img_h):
    import time

    prompt = (
        "Kamu adalah sistem computer vision deteksi bahan makanan, sayuran pasar tradisional Indonesia, dan bumbu dapur Nusantara yang sangat teliti.\n"
        "Pindai seluruh foto secara sistematis dari kiri atas, kanan atas, tengah, kiri bawah, hingga kanan bawah agar TIDAK ADA satu pun bahan yang terlewat.\n"
        "Untuk setiap bahan makanan/rempah yang terlihat, isi dulu 'visual_clue' (ciri warna, bentuk, tekstur singkat 3-6 kata) baru tentukan 'name' yang paling tepat.\n\n"
        "Aturan ketat:\n"
        "- HANYA deteksi bahan pangan/bumbu yang bisa dimakan dan jelas terlihat di foto. Jangan mengarang bahan yang tidak ada.\n"
        "- ABAIKAN wadah/benda non-makanan (talenan, cobek, mangkuk, piring, keranjang rotan, kain, plastik, meja, dinding), TETAPI tetap deteksi bahan makanan, rempah, bubuk, atau gula yang berada DI DALAM wadah tersebut.\n"
        "- JANGAN tambahkan kata 'iris', 'potong', 'utuh', atau 'kupas' pada field 'name'. Gunakan nama bahan standar saja (misal 'Cabai merah', 'Kunyit', 'Jahe', 'Bawang merah').\n"
        "- PISAHKAN setiap jenis biji/rempah kecil yang letaknya bersebelahan: periksa perbedaan warna & permukaan! Biji cokelat kecil beralur = 'Ketumbar'; biji bulat mulus berwarna putih/krem pucat = 'Merica'; rempah kering cokelat tua berbentuk paku kecil = 'Cengkeh'. Jika ketiganya ada berdampingan, wajib buat kotak terpisah untuk masing-masing!\n"
        "- TELITI membedakan bahan pasar tradisional Indonesia yang sering keliru:\n"
        "  * 'Nangka muda' (gori): potongan baji/belahan besar daging putih-krem yang berserat kasar dan terlihat deretan lubang/biji lonjong kecil di penampangnya (BUKAN Singkong!).\n"
        "  * 'Singkong': umbi silinder panjang padat tanpa deretan biji, berkulit cokelat tua.\n"
        "  * 'Jahe' (daging kuning pucat/krem) vs 'Kunyit' (daging oranye terang) vs 'Lengkuas' (kulit kemerahan, serat putih keras).\n"
        "  * 'Daun salam' (daun oval lebar polos warna hijau agak kusam/kering) vs 'Daun jeruk' (daun kecil hijau cerah mengkilap berbentuk angka 8 berpinggang).\n"
        "- Gunakan nama Bahasa Indonesia yang singkat, natural, dan standar (diawali huruf kapital).\n"
        "- Koordinat box_2d WAJIB berupa 4 bilangan bulat [ymin, xmin, ymax, xmax] berskala 0 sampai 1000 yang pas mengelilingi objek bahan tersebut.\n"
        "- Field confidence berupa angka desimal 0.70 sampai 0.99 sesuai tingkat kejelasan visual.\n"
        "Kembalikan HANYA JSON valid sesuai skema."
    )
    url = "https://generativelanguage.googleapis.com/v1beta/interactions"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }
    models = [
        ("gemini-3.5-flash-lite", True, True),
        ("gemini-3.5-flash-lite", True, True),
        ("gemini-3.6-flash", True, True),
        ("gemini-3.5-flash-lite", True, False),
        ("gemini-3.1-flash-lite", False, False),
    ]
    for idx, (model_name, use_schema, use_highres_think) in enumerate(models):
        image_part = {"type": "image", "data": jpeg_b64, "mime_type": "image/jpeg"}
        if use_highres_think:
            image_part["resolution"] = "ultra_high"
        body = {
            "model": model_name,
            "input": [
                {"type": "text", "text": prompt},
                image_part,
            ],
            "store": False,
        }
        if use_highres_think:
            body["generation_config"] = {
                "temperature": 0.0,
                "thinking_level": "medium",
            }
        else:
            body["generation_config"] = {"temperature": 0.0}
        if use_schema:
            body["response_mime_type"] = "application/json"
            body["response_format"] = VISION_DETECT_SCHEMA
        try:
            resp = requests.post(url, headers=headers, json=body, timeout=22)
        except requests.RequestException:
            continue
        if not resp.ok:
            if resp.status_code in (429, 503) and idx == 0:
                time.sleep(0.8)
            continue
        text = extract_interaction_text(resp.json())
        if not text:
            continue
        try:
            parsed = extract_json_object(text)
        except Exception:
            continue
        raw_items = parsed.get("items") if isinstance(parsed, dict) else []
        if not isinstance(raw_items, list):
            continue

        boxes = []
        for item in raw_items:
            if not isinstance(item, dict):
                continue
            label = normalize_detected_label(item.get("name", ""))
            if not label:
                continue
            try:
                conf = max(0.50, min(0.99, float(item.get("confidence", 0.90))))
            except (TypeError, ValueError):
                conf = 0.90
            b2d = item.get("box_2d")
            if isinstance(b2d, list) and len(b2d) == 4:
                try:
                    ymin, xmin, ymax, xmax = [max(0, min(1000, int(round(float(v))))) for v in b2d]
                except (TypeError, ValueError):
                    continue
                if ymax > ymin and xmax > xmin:
                    xyxy = [
                        (xmin / 1000.0) * img_w,
                        (ymin / 1000.0) * img_h,
                        (xmax / 1000.0) * img_w,
                        (ymax / 1000.0) * img_h,
                    ]
                    boxes.append({"xyxy": xyxy, "label": label, "conf": conf, "source": "vision"})
        if boxes:
            return boxes, model_name
    return [], None


RECIPE_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "recipes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "subtitle": {"type": "string"},
                    "durationMinutes": {"type": "integer"},
                    "servings": {"type": "string"},
                    "difficulty": {"type": "string", "enum": ["Mudah", "Sedang", "Sulit"]},
                    "coreIngredients": {"type": "array", "items": {"type": "string"}},
                    "pantryIngredients": {"type": "array", "items": {"type": "string"}},
                    "ingredients": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "key": {"type": "string"},
                                "qty": {"type": "string"},
                                "pantry": {"type": "boolean"},
                            },
                            "required": ["name", "key", "qty", "pantry"],
                        },
                    },
                    "steps": {"type": "array", "items": {"type": "string"}},
                    "tips": {"type": "string"},
                    "youtubeQuery": {"type": "string"},
                },
                "required": [
                    "title",
                    "subtitle",
                    "durationMinutes",
                    "servings",
                    "difficulty",
                    "coreIngredients",
                    "pantryIngredients",
                    "ingredients",
                    "steps",
                    "tips",
                    "youtubeQuery",
                ],
            },
        }
    },
    "required": ["recipes"],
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


def call_gemini_recipes(api_key, prompt):
    # Prioritize fast free-tier models with automatic fallback and a brief retry on transient 503 spikes.
    import time

    models = [
        ("gemini-3.5-flash-lite", True),
        ("gemini-3.5-flash", True),
        ("gemma-4-31b-it", False),
        ("gemini-4-hydrogen", True),
        ("gemini-3.1-flash-lite", True),
    ]
    url = "https://generativelanguage.googleapis.com/v1/interactions"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }
    last_error = None
    for attempt in range(2):
        for model_name, use_schema in models:
            body = {
                "model": model_name,
                "input": prompt,
                "store": False,
            }
            if use_schema:
                body["response_format"] = {
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": RECIPE_JSON_SCHEMA,
                }
            try:
                resp = requests.post(url, headers=headers, json=body, timeout=18)
            except requests.Timeout:
                last_error = f"Server Gemini ({model_name}) terlalu lama merespons."
                continue
            except requests.RequestException:
                last_error = "Koneksi ke server Gemini API terputus sementara."
                continue

            if resp.status_code in (400, 404, 429, 500, 502, 503, 504):
                last_error = f"Server Gemini ({model_name}) sedang padat sementara (HTTP {resp.status_code})."
                continue
            if not resp.ok:
                detail = resp.text[:240]
                raise RuntimeError(f"Gemini API mengembalikan error {resp.status_code}: {detail}")

            data = resp.json()
            text = extract_interaction_text(data)
            if not text:
                last_error = f"Model {model_name} tidak mengembalikan teks resep."
                continue
            return sanitize_recipes(extract_json_object(text)), model_name
        if attempt == 0:
            time.sleep(1.5)

    raise RuntimeError(last_error or "Server Gemini API sedang padat sementara. Klik Coba lagi dalam beberapa detik.")


def call_groq_recipes(api_key, prompt):
    url = "https://api.groq.com/openai/v1/chat/completions"
    model_name = "llama-3.3-70b-versatile"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    body = {
        "model": model_name,
        "temperature": 0.6,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "Kamu hanya menjawab dalam JSON valid sesuai skema."},
            {"role": "user", "content": prompt},
        ],
    }
    resp = requests.post(url, headers=headers, json=body, timeout=30)
    if resp.status_code == 429:
        raise RuntimeError("Batas kuota gratis Groq API tercapai sementara. Coba lagi sebentar lagi.")
    if not resp.ok:
        detail = resp.text[:240]
        raise RuntimeError(f"Groq API mengembalikan error {resp.status_code}: {detail}")

    data = resp.json()
    content = data["choices"][0]["message"]["content"]
    return sanitize_recipes(extract_json_object(content)), model_name


class DapurVisionHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEB_DIR, **kwargs)

    def _send_json(self, status_code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self, max_bytes):
        content_length = int(self.headers.get("Content-Length", 0))
        if content_length <= 0 or content_length > max_bytes:
            return None, "Ukuran payload tidak valid."
        raw = self.rfile.read(content_length)
        return json.loads(raw.decode("utf-8")), None

    def do_GET(self):
        if self.path == "/api/health":
            provider, _ = get_ai_config()
            active_paths = resolve_model_paths()
            self._send_json(
                200,
                {
                    "ok": True,
                    "model": format_models_label(active_paths),
                    "isCustomModel": any(is_custom_weights(p) for p in active_paths),
                    "aiConfigured": provider is not None,
                    "aiProvider": provider,
                },
            )
            return
        if self.path == "/api/auth/me":
            self._handle_auth_me()
            return
        if self.path.split("?", 1)[0] == "/api/recipes/saved":
            self._handle_saved_recipes("GET")
            return
        super().do_GET()

    def do_POST(self):
        if self.path == "/api/detect":
            self._handle_detect()
            return
        if self.path == "/api/recipes/generate":
            self._handle_generate_recipes()
            return
        if self.path == "/api/auth/register":
            self._handle_auth_register()
            return
        if self.path == "/api/auth/login":
            self._handle_auth_login()
            return
        if self.path.split("?", 1)[0] == "/api/recipes/saved":
            self._handle_saved_recipes("POST")
            return
        self._send_json(404, {"error": "Endpoint tidak ditemukan."})

    def do_DELETE(self):
        if self.path.split("?", 1)[0] == "/api/recipes/saved":
            self._handle_saved_recipes("DELETE")
            return
        self._send_json(404, {"error": "Endpoint tidak ditemukan."})

    def _handle_saved_recipes(self, method):
        try:
            load_dotenv()
            from api._db import delete_user_recipe, get_user_from_token, list_saved_recipes, save_user_recipe

            auth_header = self.headers.get("Authorization", "")
            token = auth_header[7:].strip() if auth_header.lower().startswith("bearer ") else ""
            user = get_user_from_token(token)
            if not user:
                self._send_json(
                    401,
                    {"error": "Silakan daftar atau masuk terlebih dahulu untuk menyimpan resep."},
                )
                return

            if method == "GET":
                self._send_json(200, {"recipes": list_saved_recipes(user["id"])})
                return

            if method == "POST":
                payload, err = self._read_json_body(256 * 1024)
                if err:
                    self._send_json(400, {"error": err})
                    return
                ok, save_err = save_user_recipe(user["id"], payload.get("recipe"))
                if not ok:
                    self._send_json(400, {"error": save_err})
                    return
                self._send_json(200, {"ok": True})
                return

            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            recipe_id = (qs.get("id") or [""])[0]
            if not recipe_id:
                payload, err = self._read_json_body(32 * 1024)
                if not err and isinstance(payload, dict):
                    recipe_id = str(payload.get("recipeId", "")).strip()
            if not recipe_id:
                self._send_json(400, {"error": "ID resep tidak ditemukan."})
                return
            delete_user_recipe(user["id"], recipe_id)
            self._send_json(200, {"ok": True})
        except Exception as exc:
            self._send_json(500, {"error": f"Gagal memproses resep tersimpan: {exc}"})

    def _handle_auth_register(self):
        try:
            load_dotenv()
            from api._db import register_user

            payload, err = self._read_json_body(32 * 1024)
            if err:
                self._send_json(400, {"error": err})
                return
            result, error_msg, status = register_user(
                payload.get("firstName"),
                payload.get("lastName"),
                payload.get("username"),
                payload.get("password"),
            )
            if error_msg:
                self._send_json(status, {"error": error_msg})
                return
            self._send_json(status, result)
        except Exception as exc:
            self._send_json(500, {"error": f"Gagal mendaftarkan akun: {exc}"})

    def _handle_auth_login(self):
        try:
            load_dotenv()
            from api._db import authenticate_user

            payload, err = self._read_json_body(32 * 1024)
            if err:
                self._send_json(400, {"error": err})
                return
            result, error_msg, status = authenticate_user(
                payload.get("username"),
                payload.get("password"),
            )
            if error_msg:
                self._send_json(status, {"error": error_msg})
                return
            self._send_json(status, result)
        except Exception as exc:
            self._send_json(500, {"error": f"Gagal masuk ke akun: {exc}"})

    def _handle_auth_me(self):
        try:
            load_dotenv()
            from api._db import get_storage_mode, get_user_from_token

            auth_header = self.headers.get("Authorization", "")
            token = auth_header[7:].strip() if auth_header.lower().startswith("bearer ") else ""
            user = get_user_from_token(token)
            if not user:
                self._send_json(401, {"error": "Sesi tidak valid atau sudah berakhir."})
                return
            self._send_json(200, {"user": user, "storage": get_storage_mode()})
        except Exception as exc:
            self._send_json(500, {"error": f"Gagal memeriksa sesi akun: {exc}"})

    def _handle_detect(self):
        try:
            payload, err = self._read_json_body(15 * 1024 * 1024)
            if err:
                self._send_json(400, {"error": "Ukuran gambar tidak valid (maksimal 15 MB)."})
                return

            image_data = payload.get("image", "")
            if "," in image_data:
                image_data = image_data.split(",", 1)[1]

            img_bytes = base64.b64decode(image_data)
            import cv2
            import numpy as np

            arr = np.frombuffer(img_bytes, dtype=np.uint8)
            frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if frame is None:
                self._send_json(400, {"error": "File gambar tidak dapat dibaca."})
                return

            active_models = get_models()
            active_paths = [p for _, p in active_models]
            conf_threshold = float(os.environ.get("YOLO_CONF", "0.30"))
            yolo_boxes = []
            ignored_non_food = 0
            any_custom = False

            for model, model_path in active_models:
                results = model.predict(frame, conf=conf_threshold, verbose=False)
                if not results:
                    continue
                result = results[0]
                names = result.names
                name_values = {str(v).lower() for v in names.values()}
                is_stock_coco = "person" in name_values and "potted plant" in name_values
                if not is_stock_coco:
                    any_custom = True

                for box in result.boxes:
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    raw_label = str(names.get(cls_id, cls_id)).lower()
                    if is_stock_coco and raw_label not in COCO_FOOD_CLASSES:
                        ignored_non_food += 1
                        continue
                    label = normalize_detected_label(raw_label)
                    if not label:
                        continue
                    xyxy = [float(v) for v in box.xyxy[0].tolist()]
                    yolo_boxes.append({"xyxy": xyxy, "label": label, "conf": conf, "source": "yolo"})

            # Stage 2: Hybrid Gemini Vision verification & full-scene ingredient detection
            vision_boxes = []
            vision_model = None
            provider, api_key = get_ai_config()
            if provider == "gemini" and api_key:
                fh, fw = frame.shape[:2]
                v_ok, v_jpg = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
                if v_ok:
                    v_b64 = base64.b64encode(v_jpg.tobytes()).decode("ascii")
                    vision_boxes, vision_model = detect_ingredients_with_gemini_vision(api_key, v_b64, fw, fh)

            if vision_boxes:
                # Keep Gemini Vision verified detections; fuse matching YOLO boxes & drop false positives
                vision_labels = {b["label"].lower() for b in vision_boxes}
                candidate_boxes = list(vision_boxes)
                for yb in yolo_boxes:
                    if yb["label"].lower() in vision_labels:
                        candidate_boxes.append(yb)
            else:
                candidate_boxes = yolo_boxes

            # Deduplicate overlapping boxes keeping highest confidence
            candidate_boxes.sort(key=lambda b: b["conf"], reverse=True)
            merged_boxes = []
            for cand in candidate_boxes:
                duplicate = any(
                    cand["label"].lower() == kept["label"].lower()
                    and compute_iou(cand["xyxy"], kept["xyxy"]) > 0.35
                    for kept in merged_boxes
                )
                if not duplicate:
                    merged_boxes.append(cand)

            best_by_name = {}
            for item in merged_boxes:
                lbl = item["label"]
                if lbl not in best_by_name or item["conf"] > best_by_name[lbl]:
                    best_by_name[lbl] = item["conf"]

            annotated_b64 = ""
            annotated = draw_ensemble_boxes(frame, merged_boxes)
            ok, encoded = cv2.imencode(".jpg", annotated, [int(cv2.IMWRITE_JPEG_QUALITY), 78])
            if ok:
                annotated_b64 = "data:image/jpeg;base64," + base64.b64encode(encoded.tobytes()).decode("ascii")

            detections = [
                {"name": name, "confidence": round(conf, 4)}
                for name, conf in sorted(best_by_name.items(), key=lambda item: item[1], reverse=True)
            ]
            model_display = format_models_label(active_paths)
            if vision_model:
                model_display = f"{model_display} + Vision"
            self._send_json(
                200,
                {
                    "detections": detections,
                    "annotatedImage": annotated_b64,
                    "ignoredNonFoodCount": ignored_non_food,
                    "model": model_display,
                    "isCustomModel": any_custom or any(is_custom_weights(p) for p in active_paths),
                },
            )
        except Exception as exc:
            self._send_json(500, {"error": f"Gagal memproses gambar: {exc}"})

    def _handle_generate_recipes(self):
        try:
            payload, err = self._read_json_body(256 * 1024)
            if err:
                self._send_json(400, {"error": err})
                return

            raw_ingredients = payload.get("ingredients")
            if not isinstance(raw_ingredients, list):
                self._send_json(400, {"error": "Daftar bahan harus berupa array."})
                return

            ingredients = [str(item).strip() for item in raw_ingredients if str(item).strip()]
            if not ingredients:
                self._send_json(400, {"error": "Tambahkan minimal satu bahan terlebih dahulu."})
                return

            raw_pantry = payload.get("pantry") if isinstance(payload.get("pantry"), list) else []
            pantry = [str(item).strip() for item in raw_pantry if str(item).strip()]

            provider, api_key = get_ai_config()
            if not provider or not api_key:
                self._send_json(
                    503,
                    {
                        "error": (
                            "API key AI belum diatur. Salin .env.example menjadi .env lalu isi "
                            "GEMINI_API_KEY (gratis dari Google AI Studio) atau GROQ_API_KEY, kemudian jalankan ulang server.py."
                        ),
                        "code": "AI_KEY_MISSING",
                    },
                )
                return

            prompt = build_recipe_prompt(ingredients, pantry)
            if provider == "gemini":
                recipes, model_used = call_gemini_recipes(api_key, prompt)
            else:
                recipes, model_used = call_groq_recipes(api_key, prompt)

            recipes = attach_youtube_tutorials(recipes)

            self._send_json(
                200,
                {
                    "recipes": recipes,
                    "provider": provider,
                    "model": model_used,
                },
            )
        except Exception as exc:
            self._send_json(502, {"error": str(exc)})


def get_lan_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"


def main():
    load_dotenv()
    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("HOST", "0.0.0.0")
    server = ThreadingHTTPServer((host, port), DapurVisionHandler)
    provider, _ = get_ai_config()
    model_name = format_models_label(resolve_model_paths())
    lan_ip = get_lan_ip()
    ai_note = f"AI: {provider}" if provider else "AI: belum diatur (isi GEMINI_API_KEY / GROQ_API_KEY di .env)"
    print(f"DapurVision berjalan di PC : http://127.0.0.1:{port} (Model: {model_name} | {ai_note})")
    print(f"Akses dari HP (1 Wi-Fi)    : http://{lan_ip}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
