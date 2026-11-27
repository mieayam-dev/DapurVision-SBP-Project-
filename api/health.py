from http.server import BaseHTTPRequestHandler

from api._core import get_ai_config, send_json


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        provider, _ = get_ai_config()
        send_json(
            self,
            200,
            {
                "ok": True,
                "model": "Cloud Vision AI",
                "isCustomModel": True,
                "aiConfigured": provider is not None,
                "aiProvider": provider,
            },
        )
