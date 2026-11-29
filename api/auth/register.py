from http.server import BaseHTTPRequestHandler

from api._core import read_json_body, send_json
from api._db import register_user


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            payload, err = read_json_body(self, 32 * 1024)
            if err:
                send_json(self, 400, {"error": err})
                return
            result, error_msg, status = register_user(
                payload.get("firstName"),
                payload.get("lastName"),
                payload.get("username"),
                payload.get("password"),
            )
            if error_msg:
                send_json(self, status, {"error": error_msg})
                return
            send_json(self, status, result)
        except Exception as exc:
            send_json(self, 500, {"error": f"Gagal mendaftarkan akun: {exc}"})
