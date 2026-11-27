from http.server import BaseHTTPRequestHandler

from api._core import (
    attach_youtube_tutorials,
    build_recipe_prompt,
    call_gemini_recipes,
    call_groq_recipes,
    get_ai_config,
    read_json_body,
    send_json,
)


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            payload, err = read_json_body(self, 256 * 1024)
            if err:
                send_json(self, 400, {"error": err})
                return

            raw_ingredients = payload.get("ingredients")
            if not isinstance(raw_ingredients, list):
                send_json(self, 400, {"error": "Daftar bahan harus berupa array."})
                return

            ingredients = [str(item).strip() for item in raw_ingredients if str(item).strip()]
            if not ingredients:
                send_json(self, 400, {"error": "Tambahkan minimal satu bahan terlebih dahulu."})
                return

            raw_pantry = payload.get("pantry") if isinstance(payload.get("pantry"), list) else []
            pantry = [str(item).strip() for item in raw_pantry if str(item).strip()]

            provider, api_key = get_ai_config()
            if not provider or not api_key:
                send_json(
                    self,
                    503,
                    {
                        "error": "API key AI belum diatur di Environment Variables (GEMINI_API_KEY).",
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
            send_json(
                self,
                200,
                {
                    "recipes": recipes,
                    "provider": provider,
                    "model": model_used,
                },
            )
        except Exception as exc:
            send_json(self, 502, {"error": str(exc)})
