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
                "model": "best.onnx + best_bumbu.onnx",
                "detectionEngine": "yolov8-onnx-browser",
                "visionConfigured": provider == "gemini",
                "isCustomModel": True,
                "aiConfigured": provider is not None,
                "aiProvider": provider,
            },
        )
