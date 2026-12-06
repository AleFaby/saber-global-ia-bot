import os
import requests

MODOS_DISPONIBLES = {
    "simple": "Explicá de forma clara, sencilla y cercana, usando ejemplos cotidianos y evitando tecnicismos innecesarios.",
    "normal": "Mantené un tono claro, amable, útil y bien estructurado para el uso diario.",
    "experto": "Ofrecé respuestas técnicas, detalladas y analíticas, con precisión y profundidad."
}

def obtener_modo_usuario(u: dict) -> str:
    modo = u.get("modo", "normal")
    return modo if modo in MODOS_DISPONIBLES else "normal"

def instruccion_modo(u: dict) -> str:
    return MODOS_DISPONIBLES[obtener_modo_usuario(u)]

def partir_mensaje_telegram(texto: str, limite: int = 3900):
    if not texto:
        return [""]
    if len(texto) <= limite:
        return [texto]
    partes = []
    actual = ""
    for linea in texto.splitlines(keepends=True):
        if len(actual) + len(linea) > limite:
            if actual:
                partes.append(actual)
                actual = ""
            while len(linea) > limite:
                partes.append(linea[:limite])
                linea = linea[limite:]
        actual += linea
    if actual:
        partes.append(actual)
    return partes

def enviar_telegram_largo(enviar_fn, chat_id, texto: str):
    for parte in partir_mensaje_telegram(texto):
        enviar_fn(chat_id, parte)

def transcribir_audio_groq(file_id: str, telegram_token: str, groq_api_key: str, lang_code: str = "es") -> str:
    if not telegram_token or not groq_api_key or not file_id:
        return ""
    try:
        info_r = requests.get(
            f"https://api.telegram.org/bot{telegram_token}/getFile",
            params={"file_id": file_id},
            timeout=20,
        )
        info_r.raise_for_status()
        file_path = info_r.json().get("result", {}).get("file_path")
        if not file_path:
            return ""

        audio_r = requests.get(
            f"https://api.telegram.org/file/bot{telegram_token}/{file_path}",
            timeout=30,
        )
        audio_r.raise_for_status()

        nombre_archivo = os.path.basename(file_path) or "nota_de_voz.ogg"
        files = {"file": (nombre_archivo, audio_r.content)}
        data = {
            "model": "whisper-large-v3-turbo",
            "response_format": "json",
        }
        idioma_corto = (lang_code or "")[:2].lower()
        if idioma_corto in {"es", "en", "pt", "fr", "it", "de"}:
            data["language"] = idioma_corto

        resp = requests.post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {groq_api_key}"},
            files=files,
            data=data,
            timeout=45,
        )
        resp.raise_for_status()
        return (resp.json().get("text") or "").strip()
    except Exception as e:
        print(f"[Error transcribiendo audio]: {e}")
        return ""

def menu_ayuda_texto(lang_code: str = "es") -> str:
    if (lang_code or "").lower().startswith("en"):
        return (
            "Saber Global IA — Available commands & features:\n"
            "• /start — Welcome & quick overview\n"
            "• /ayuda — Show this menu\n"
            "• /modo [simple|normal|experto] — Change response style\n"
            "• /misnotas — View saved notes for this chat\n"
            "• /borrar — Clear history and saved notes\n"
            "• Voice notes & images — Send voice messages or photos to analyze, translate, or explain."
        )
    return (
        "Saber Global IA — Funciones y comandos disponibles:\n"
        "• /start — Bienvenida y guía rápida\n"
        "• /ayuda — Ver este menú de funciones\n"
        "• /modo [simple|normal|experto] — Ajustar el estilo de respuesta\n"
        "• /misnotas — Ver las notas guardadas de este chat\n"
        "• /borrar — Borrar historial y notas guardadas\n"
        "• Notas de voz e imágenes — Podés mandar audios o fotos para resumir, traducir o consultar."
    )
