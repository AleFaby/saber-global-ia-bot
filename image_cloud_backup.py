import os
import tempfile
import uuid
from typing import Optional

try:
    try:
        from mega import Mega
    except Exception:
        Mega = None
except ImportError:
    Mega = None


def _get_mega_client():
    if Mega is None:
        raise RuntimeError("Falta instalar mega.py para usar MEGA como respaldo.")

    email = os.getenv("MEGA_EMAIL", "").strip()
    password = os.getenv("MEGA_PASSWORD", "").strip()
    if not email or not password:
        raise RuntimeError("Faltan MEGA_EMAIL o MEGA_PASSWORD en el entorno.")

    mega = Mega()
    return mega.login(email, password)


def upload_private_image_bytes(
    image_bytes: bytes,
    user_id: int,
    action_type: str = "vision",
    ext: str = "jpg",
) -> str:
    """Sube bytes de imagen a una carpeta privada en MEGA y devuelve el nombre remoto."""
    clean_ext = ext.lstrip(".").lower() or "jpg"
    remote_name = f"saber_{action_type}_{user_id}_{uuid.uuid4().hex}.{clean_ext}"

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=f".{clean_ext}", delete=False) as tmp:
            tmp.write(image_bytes)
            tmp_path = tmp.name

        m = _get_mega_client()
        folder_name = os.getenv("MEGA_BACKUP_FOLDER", "SaberGlobalPrivate").strip() or "SaberGlobalPrivate"
        folder = m.find(folder_name)
        if not folder:
            folder = m.create_folder(folder_name)

        folder_id = folder[0] if isinstance(folder, (list, tuple)) else folder
        m.upload(tmp_path, folder_id, dest_filename=remote_name)
        return f"{folder_name}/{remote_name}"
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def delete_private_image_permanently(cloud_key: Optional[str]) -> bool:
    """Elimina de forma permanente un archivo en MEGA."""
    if not cloud_key:
        return False

    try:
        m = _get_mega_client()
        remote_name = cloud_key.split("/")[-1]
        file_obj = m.find(remote_name)
        if not file_obj:
            return True
        if isinstance(file_obj, (list, tuple)) and len(file_obj) >= 2:
            m.delete(file_obj[1][0] if isinstance(file_obj[1], (list, tuple)) else file_obj[1])
            return True
        m.delete(file_obj)
        return True
    except Exception:
        return False
