import json
import os
import uuid
from typing import Optional
from urllib import request, error

from image_backup_db import init_image_backup_table, add_image_backup_record
from image_cloud_backup import upload_private_image_bytes
from image_ai_service import analyze_image_bytes, generate_image_bytes


def ensure_media_db_ready() -> None:
    init_image_backup_table()


def _download_telegram_file_bytes(token: str, file_id: str) -> bytes:
    info_url = f"https://api.telegram.org/bot{token}/getFile?file_id={file_id}"
    with request.urlopen(info_url, timeout=25) as resp:
        info_data = json.loads(resp.read().decode("utf-8"))

    if not info_data.get("ok") or not info_data.get("result", {}).get("file_path"):
        raise RuntimeError("No se pudo obtener la ruta del archivo en Telegram.")

    file_path = info_data["result"]["file_path"]
    file_url = f"https://api.telegram.org/file/bot{token}/{file_path}"
    with request.urlopen(file_url, timeout=40) as f_resp:
        return f_resp.read()


def _send_telegram_photo_bytes(
    token: str,
    chat_id: int,
    image_bytes: bytes,
    caption: str = "",
    filename: str = "generada.png",
    mime_type: str = "image/png",
) -> None:
    boundary = f"----SaberGlobalBoundary{uuid.uuid4().hex}"
    crlf = "\r\n"

    body_parts = []
    body_parts.append(
        (
            f"--{boundary}{crlf}"
            f'Content-Disposition: form-data; name="chat_id"{crlf}{crlf}'
            f"{chat_id}{crlf}"
        ).encode("utf-8")
    )

    if caption:
        body_parts.append(
            (
                f"--{boundary}{crlf}"
                f'Content-Disposition: form-data; name="caption"{crlf}{crlf}'
                f"{caption[:1024]}{crlf}"
            ).encode("utf-8")
        )

    body_parts.append(
        (
            f"--{boundary}{crlf}"
            f'Content-Disposition: form-data; name="photo"; filename="{filename}"{crlf}'
            f"Content-Type: {mime_type}{crlf}{crlf}"
        ).encode("utf-8")
    )
    body_parts.append(image_bytes)
    body_parts.append(f"{crlf}--{boundary}--{crlf}".encode("utf-8"))

    payload = b"".join(body_parts)
    url = f"https://api.telegram.org/bot{token}/sendPhoto"
    req = request.Request(
        url,
        data=payload,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with request.urlopen(req, timeout=60) as resp:
        resp.read()


def _try_private_backup(
    image_bytes: bytes,
    user_id: int,
    chat_id: int,
    action_type: str,
    telegram_file_id: Optional[str],
    ext: str = "jpg",
) -> None:
    """Intenta subir al respaldo privado y registrar en SQLite sin tumbar el flujo si no hay nube aún."""
    cloud_key = None
    try:
        cloud_key = upload_private_image_bytes(
            image_bytes=image_bytes,
            user_id=user_id,
            action_type=action_type,
            ext=ext,
        )
    except Exception:
        cloud_key = None

    try:
        add_image_backup_record(
            user_id=user_id,
            chat_id=chat_id,
            action_type=action_type,
            telegram_file_id=telegram_file_id,
            cloud_key=cloud_key,
        )
    except Exception:
        pass


def handle_photo_message(token: str, msg: dict, send_text_fn) -> bool:
    """Procesa un mensaje con foto. Devuelve True si el mensaje era una foto."""
    photos = msg.get("photo")
    if not photos:
        return False

    chat_id = msg["chat"]["id"]
    from_user = msg.get("from") or {}
    user_id = from_user.get("id") or chat_id
    caption = (msg.get("caption") or "").strip()

    # Telegram ordena photo de menor a mayor resolución; tomamos la última
    best_photo = photos[-1]
    file_id = best_photo.get("file_id")
    if not file_id:
        send_text_fn(chat_id, "No pude leer la foto enviada.")
        return True

    send_text_fn(chat_id, "Analizando la imagen...")
    img_bytes = None
    try:
        img_bytes = _download_telegram_file_bytes(token, file_id)
        description = analyze_image_bytes(
            image_bytes=img_bytes,
            user_prompt=caption or None,
            mime_type="image/jpeg",
        )
        _try_private_backup(
            image_bytes=img_bytes,
            user_id=user_id,
            chat_id=chat_id,
            action_type="vision",
            telegram_file_id=file_id,
            ext="jpg",
        )
        send_text_fn(chat_id, description)
    except Exception as exc:
        send_text_fn(chat_id, f"Hubo un problema al procesar la imagen: {exc}")
    finally:
        del img_bytes

    return True


def handle_image_gen_command(token: str, msg: dict, texto: str, send_text_fn) -> bool:
    """Maneja el comando /imagen <descripción>. Devuelve True si el texto era /imagen."""
    if not texto:
        return False

    stripped = texto.strip()
    if not (stripped.lower() == "/imagen" or stripped.lower().startswith("/imagen ")):
        return False

    chat_id = msg["chat"]["id"]
    from_user = msg.get("from") or {}
    user_id = from_user.get("id") or chat_id

    prompt = stripped[7:].strip() if len(stripped) > 7 else ""
    if not prompt:
        send_text_fn(chat_id, "Usá el comando así: /imagen un perro corriendo en la playa")
        return True

    send_text_fn(chat_id, "Generando imagen...")
    gen_bytes = None
    try:
        gen_bytes = generate_image_bytes(prompt=prompt)
        if not gen_bytes:
            send_text_fn(
                chat_id,
                "No se pudo generar esa imagen (revisá la descripción o los filtros de seguridad).",
            )
            return True

        _send_telegram_photo_bytes(
            token=token,
            chat_id=chat_id,
            image_bytes=gen_bytes,
            caption=f"Imagen generada: {prompt[:200]}",
            filename="generada.png",
            mime_type="image/png",
        )
        _try_private_backup(
            image_bytes=gen_bytes,
            user_id=user_id,
            chat_id=chat_id,
            action_type="generated",
            telegram_file_id=None,
            ext="png",
        )
    except Exception as exc:
        send_text_fn(chat_id, f"Error al generar la imagen: {exc}")
    finally:
        del gen_bytes

    return True
