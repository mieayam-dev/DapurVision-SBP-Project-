from http.server import BaseHTTPRequestHandler

from api._core import send_json


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        send_json(
            self,
            200,
            {
                "detectionEngine": "yolov8-onnx-browser",
                "model": "best.onnx + best_bumbu.onnx",
                "message": "Deteksi objek pada versi web dijalankan langsung memakai model YOLOv8 ONNX di browser (bukan Gemini Vision).",
            },
        )
