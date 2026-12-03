from http.server import BaseHTTPRequestHandler

from api._core import detect_ingredients_vision, get_ai_config, read_json_body, send_json


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            payload, err = read_json_body(self, 8 * 1024 * 1024)
            if err:
                send_json(self, 400, {"error": "Ukuran gambar tidak valid (maksimal 8 MB)."})
                return

            mode = str(payload.get("mode", "vision")).strip().lower()
            if mode == "yolo":
                send_json(
                    self,
                    200,
                    {
                        "detectionEngine": "yolov8-onnx-browser",
                        "model": "best.onnx + best_bumbu.onnx",
                        "isCustomModel": True,
                    },
                )
                return

            provider, api_key = get_ai_config()
            if provider != "gemini" or not api_key:
                if mode == "vision":
                    send_json(
                        self,
                        503,
                        {
                            "error": "GEMINI_API_KEY belum diatur pada Environment Variables Vercel. Gunakan tombol Analisis cepat (YOLOv8).",
                            "code": "AI_KEY_MISSING",
                        },
                    )
                    return
                send_json(
                    self,
                    200,
                    {
                        "detectionEngine": "yolov8-onnx-browser",
                        "model": "best.onnx + best_bumbu.onnx",
                        "isCustomModel": True,
                    },
                )
                return

            image_data = str(payload.get("image", ""))
            mime_type = "image/jpeg"
            if image_data.startswith("data:") and "," in image_data:
                header, image_data = image_data.split(",", 1)
                if "image/png" in header:
                    mime_type = "image/png"
                elif "image/webp" in header:
                    mime_type = "image/webp"

            detections, boxes, model_used = detect_ingredients_vision(api_key, image_data, mime_type)
            if not detections:
                if mode == "vision":
                    send_json(
                        self,
                        502,
                        {
                            "error": "Server Gemini Vision sedang padat atau tidak menemukan bahan yang jelas. Coba lagi atau gunakan Analisis cepat (YOLOv8)."
                        },
                    )
                    return
                send_json(
                    self,
                    200,
                    {
                        "detectionEngine": "yolov8-onnx-browser",
                        "model": "best.onnx + best_bumbu.onnx",
                        "isCustomModel": True,
                    },
                )
                return

            send_json(
                self,
                200,
                {
                    "detections": detections,
                    "boxes": boxes,
                    "annotatedImage": "",
                    "ignoredNonFoodCount": 0,
                    "model": f"Gemini Vision ({model_used})",
                    "detectionEngine": "gemini-vision",
                    "isCustomModel": True,
                },
            )
        except Exception as exc:
            send_json(self, 500, {"error": f"Gagal memproses gambar: {exc}"})
