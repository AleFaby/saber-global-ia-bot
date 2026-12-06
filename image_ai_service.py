import base64
import os
import re
from typing import Optional
from urllib import request, error
import json

BLOCKED_PATTERNS = [
    r"\bdesnud[oa]s?\b",
    r"\bnude(s|ity)?\b",
    r"\bnsfw\b",
    r"\bporno(graf[ií]a)?\b",
    r"\bquitar(le)?\s+(la\s+)?ropa\b",
    r"\bsin\s+ropa\b",
    r"\bexplicit[oa]?\b",
]


def is_prompt_allowed(prompt: str) -> bool:
    text = (prompt or "").strip().lower()
    if not text:
        return False
    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, text):
            return False
    return True


def analyze_image_bytes(
    image_bytes: bytes,
    user_prompt: Optional[str] = None,
    mime_type: str = "image/jpeg",
) -> str:
    """Analiza una imagen (personas, animales, objetos, texto) vía API multimodal."""
    api_url = os.getenv("VISION_API_URL", "").strip()
    api_key = os.getenv("VISION_API_KEY", "").strip()
    model = os.getenv("VISION_MODEL", "gpt-4o-mini").strip()

    if not api_url or not api_key:
        raise RuntimeError("Faltan VISION_API_URL o VISION_API_KEY en el entorno.")

    instruction = (user_prompt or "").strip() or (
        "Analiza esta imagen con claridad y objetividad. Indica si hay personas, "
        "animales, objetos principales o texto visible, y describe la escena."
    )

    b64_image = base64.b64encode(image_bytes).decode("utf-8")
    data_url = f"data:{mime_type};base64,{b64_image}"

    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": instruction},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            }
        ],
        "max_tokens": 500,
    }

    req = request.Request(
        api_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=45) as resp:
            raw = resp.read().decode("utf-8")
            parsed = json.loads(raw)
            choices = parsed.get("choices") or []
            if choices:
                msg = choices[0].get("message") or {}
                content = msg.get("content")
                if isinstance(content, str) and content.strip():
                    return content.strip()
        return "No pude obtener una descripción clara de la imagen."
    except (error.URLError, error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Error al analizar la imagen: {exc}") from exc


def generate_image_bytes(prompt: str, size: str = "1024x1024") -> Optional[bytes]:
    """Genera una imagen desde texto si pasa el filtro básico de seguridad."""
    if not is_prompt_allowed(prompt):
        return None

    api_url = os.getenv("IMAGE_GEN_API_URL", "").strip()
    api_key = os.getenv("IMAGE_GEN_API_KEY", "").strip()
    model = os.getenv("IMAGE_GEN_MODEL", "gpt-image-1").strip()

    if not api_url or not api_key:
        raise RuntimeError("Faltan IMAGE_GEN_API_URL o IMAGE_GEN_API_KEY en el entorno.")

    payload = {
        "model": model,
        "prompt": prompt.strip(),
        "size": size,
    }

    req = request.Request(
        api_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
            parsed = json.loads(raw)
            data_list = parsed.get("data") or []
            if not data_list:
                return None
            item = data_list[0]
            if item.get("b64_json"):
                return base64.b64decode(item["b64_json"])
            if item.get("url"):
                img_req = request.Request(item["url"], method="GET")
                with request.urlopen(img_req, timeout=45) as img_resp:
                    return img_resp.read()
            return None
    except (error.URLError, error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Error al generar la imagen: {exc}") from exc
