import urllib.parse
from http.server import BaseHTTPRequestHandler

from api._core import read_json_body, send_json
from api._db import delete_user_recipe, get_user_from_token, list_saved_recipes, save_user_recipe


def _require_user(handler):
    auth_header = handler.headers.get("Authorization", "")
    token = auth_header[7:].strip() if auth_header.lower().startswith("bearer ") else ""
    user = get_user_from_token(token)
    if not user:
        send_json(handler, 401, {"error": "Silakan daftar atau masuk terlebih dahulu untuk menyimpan resep."})
        return None
    return user


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            user = _require_user(self)
            if not user:
                return
            recipes = list_saved_recipes(user["id"])
            send_json(self, 200, {"recipes": recipes})
        except Exception as exc:
            send_json(self, 500, {"error": f"Gagal memuat resep tersimpan: {exc}"})

    def do_POST(self):
        try:
            user = _require_user(self)
            if not user:
                return
            payload, err = read_json_body(self, 256 * 1024)
            if err:
                send_json(self, 400, {"error": err})
                return
            ok, save_err = save_user_recipe(user["id"], payload.get("recipe"))
            if not ok:
                send_json(self, 400, {"error": save_err})
                return
            send_json(self, 200, {"ok": True})
        except Exception as exc:
            send_json(self, 500, {"error": f"Gagal menyimpan resep: {exc}"})

    def do_DELETE(self):
        try:
            user = _require_user(self)
            if not user:
                return
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            recipe_id = (qs.get("id") or [""])[0]
            if not recipe_id:
                payload, err = read_json_body(self, 32 * 1024)
                if not err and isinstance(payload, dict):
                    recipe_id = str(payload.get("recipeId", "")).strip()
            if not recipe_id:
                send_json(self, 400, {"error": "ID resep tidak ditemukan."})
                return
            delete_user_recipe(user["id"], recipe_id)
            send_json(self, 200, {"ok": True})
        except Exception as exc:
            send_json(self, 500, {"error": f"Gagal menghapus resep tersimpan: {exc}"})
