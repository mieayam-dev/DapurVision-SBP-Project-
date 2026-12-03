import json
import os
import re
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import requests

CLASS_TRANSLATION = {
    "carrot": "Wortel",
    "broccoli": "Brokoli",
    "cauliflower": "Kembang kol",
    "tomato": "Tomat",
    "spinach": "Bayam",
    "water spinach": "Kangkung",
    "egg": "Telur",
    "potato": "Kentang",
    "cabbage": "Kol",
    "chicken": "Ayam",
    "beef": "Daging sapi",
    "fish": "Ikan",
    "shrimp": "Udang",
    "tofu": "Tahu",
    "tempeh": "Tempe",
    "shallot": "Bawang merah",
    "garlic": "Bawang putih",
    "onion": "Bawang bombay",
    "red chili": "Cabai merah",
    "birds eye chili": "Cabai rawit",
    "ginger": "Jahe",
    "turmeric": "Kunyit",
    "galangal": "Lengkuas",
    "aromatic ginger": "Kencur",
    "lemongrass": "Serai",
    "candlenut": "Kemiri",
    "coriander": "Ketumbar",
    "biji ketumbar": "Ketumbar",
    "black pepper": "Merica",
    "white pepper": "Merica",
    "lada": "Merica",
    "clove": "Cengkeh",
    "lime": "Jeruk nipis",
    "kaffir lime leaf": "Daun jeruk",
    "bay leaf": "Daun salam",
}


def get_ai_config():
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gemini_key:
        return ("gemini", gemini_key)
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        return ("groq", groq_key)
    return (None, None)


def normalize_detected_label(raw_label):
    cleaned = re.sub(r"[_-]+", " ", str(raw_label or "").strip().lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return ""
    if cleaned in CLASS_TRANSLATION:
        return CLASS_TRANSLATION[cleaned]
    return cleaned[0].upper() + cleaned[1:]


def slugify(text):
    clean = re.sub(r"[^a-z0-9]+", "-", str(text or "").lower()).strip("-")
    return clean or "resep"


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


def detect_ingredients_vision(api_key, image_b64, mime_type="image/jpeg"):
    prompt = (
        "Kamu adalah sistem computer vision deteksi bahan makanan, sayuran pasar tradisional Indonesia, dan bumbu dapur Nusantara yang sangat teliti.\n"
        "Pindai seluruh foto secara sistematis dari kiri atas, kanan atas, tengah, kiri bawah, hingga kanan bawah agar TIDAK ADA satu pun bahan yang terlewat.\n"
        "Untuk setiap bahan makanan/rempah yang terlihat, isi dulu 'visual_clue' (ciri warna, bentuk, tekstur singkat 3-6 kata) baru tentukan 'name' yang paling tepat.\n\n"
        "Aturan ketat:\n"
        "- HANYA deteksi bahan pangan/bumbu yang bisa dimakan dan jelas terlihat di foto. Jangan mengarang bahan yang tidak ada.\n"
        "- ABAIKAN wadah/benda non-makanan (talenan, cobek, mangkuk, piring, keranjang rotan/bakul, toples kosong, kain, plastik, meja, dinding), TETAPI tetap deteksi bahan makanan, rempah, bubuk, atau gula yang berada DI DALAM wadah tersebut.\n"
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
        ("gemini-3.5-flash", True, True),
        ("gemini-3.6-flash", True, True),
        ("gemini-3.5-flash-lite", True, False),
        ("gemini-3.1-flash-lite", False, False),
    ]
    for idx, (model_name, use_schema, use_highres_think) in enumerate(models):
        image_part = {"type": "image", "data": image_b64, "mime_type": mime_type}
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
        best_by_name = {}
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
            valid_box = None
            if isinstance(b2d, list) and len(b2d) == 4:
                try:
                    ymin, xmin, ymax, xmax = [max(0, min(1000, int(round(float(v))))) for v in b2d]
                    if ymax > ymin and xmax > xmin:
                        valid_box = [ymin, xmin, ymax, xmax]
                except (TypeError, ValueError):
                    pass
            if valid_box:
                boxes.append({"name": label, "confidence": round(conf, 4), "box_2d": valid_box})
            if label not in best_by_name or conf > best_by_name[label]:
                best_by_name[label] = conf

        detections = [
            {"name": name, "confidence": round(conf, 4)}
            for name, conf in sorted(best_by_name.items(), key=lambda x: x[1], reverse=True)
        ]
        if detections:
            return detections, boxes, model_name
    return [], [], None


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
        "- Field coreIngredients berisi array nama bahan utama huruf kecil.\n"
        "- Field pantryIngredients berisi array bumbu dasar huruf kecil.\n"
        "- Field ingredients berisi array lengkap objek {name, key, qty, pantry} dengan takaran spesifik.\n"
        "- Field steps WAJIB LENGKAP dan DETAIL (7 sampai 9 langkah berurutan, masing-masing 2 hingga 3 kalimat jelas): jelaskan persiapan, takaran minyak/air, besar api, estimasi durasi, tanda visual/aroma kematangan, koreksi rasa, hingga penyajian.\n"
        "- Field tips berisi 1 sampai 2 kalimat tips dapur praktis.\n"
        "- Field youtubeQuery berisi kata kunci pencarian YouTube Bahasa Indonesia yang spesifik untuk video tutorial resep tersebut.\n\n"
        "Kembalikan HANYA JSON valid sesuai skema."
    )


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


def call_gemini_recipes(api_key, prompt):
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
                raise RuntimeError(f"Gemini API mengembalikan error {resp.status_code}: {resp.text[:240]}")

            text = extract_interaction_text(resp.json())
            if not text:
                last_error = f"Model {model_name} tidak mengembalikan teks resep."
                continue
            return sanitize_recipes(extract_json_object(text)), model_name
        if attempt == 0:
            time.sleep(1.0)
    raise RuntimeError(last_error or "Server Gemini API sedang padat sementara. Klik Coba lagi.")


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
    resp = requests.post(url, headers=headers, json=body, timeout=25)
    if not resp.ok:
        raise RuntimeError(f"Groq API mengembalikan error {resp.status_code}: {resp.text[:240]}")
    content = resp.json()["choices"][0]["message"]["content"]
    return sanitize_recipes(extract_json_object(content)), model_name


def send_json(handler, status_code, payload):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status_code)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def read_json_body(handler, max_bytes):
    content_length = int(handler.headers.get("Content-Length", 0))
    if content_length <= 0 or content_length > max_bytes:
        return None, "Ukuran payload tidak valid."
    raw = handler.rfile.read(content_length)
    return json.loads(raw.decode("utf-8")), None
