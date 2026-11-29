from http.server import BaseHTTPRequestHandler

from api._core import send_json
from api._db import get_storage_mode, get_user_from_token


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            auth_header = self.headers.get("Authorization", "")
            token = ""
            if auth_header.lower().startswith("bearer "):
                token = auth_header[7:].strip()
            user = get_user_from_token(token)
            if not user:
                send_json(self, 401, {"error": "Sesi tidak valid atau sudah berakhir."})
                return
            send_json(self, 200, {"user": user, "storage": get_storage_mode()})
        except Exception as exc:
            send_json(self, 500, {"error": f"Gagal memeriksa sesi akun: {exc}"})
