"""Small server-only adapter for Gemini GenerateContent (standard library HTTP)."""
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from flask import current_app


class GeminiUnavailable(Exception):
    pass


def generate_text(prompt, system_instruction, max_output_tokens=700):
    api_key = current_app.config.get("GEMINI_API_KEY", "")
    if not api_key:
        return None
    model = current_app.config.get("GEMINI_MODEL", "gemini-3.8-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": system_instruction[:4000]}]},
        "contents": [{"parts": [{"text": prompt[:20000]}]}],
        "generationConfig": {"maxOutputTokens": max_output_tokens, "temperature": 0.4},
    }
    req = Request(url, data=json.dumps(payload).encode("utf-8"), method="POST", headers={
        "Content-Type": "application/json", "x-goog-api-key": api_key,
    })
    try:
        with urlopen(req, timeout=25) as response:
            result = json.loads(response.read(1_000_000))
        parts = result.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        text = "\n".join(part.get("text", "") for part in parts).strip()
        return text or None
    except HTTPError as exc:
        current_app.logger.warning("Gemini request failed with HTTP status %s", exc.code)
    except (URLError, TimeoutError, ValueError, KeyError, IndexError) as exc:
        current_app.logger.warning("Gemini request unavailable (%s)", type(exc).__name__)
    return None
