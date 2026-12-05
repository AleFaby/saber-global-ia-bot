import sqlite3
import threading
import time
from pathlib import Path
from prueba_busqueda import buscar_en_web as _buscar_en_web_rss

DB_PATH = Path.home() / "bot_memoria.db"
_CACHE: dict[str, tuple[float, str]] = {}
_CACHE_LOCK = threading.Lock()
_DB_LOCK = threading.Lock()
_CONCURRENCIA = threading.Semaphore(8)


def buscar_web_masivo(consulta: str, ttl_segundos: int = 600, max_resultados: int = 8) -> str:
    """Busca con caché en memoria por TTL y límite de concurrencia."""
    clave = " ".join(consulta.lower().split())
    ahora = time.time()

    with _CACHE_LOCK:
        item = _CACHE.get(clave)
        if item and (ahora - item[0]) < ttl_segundos:
            return item[1]

    with _CONCURRENCIA:
        resultado = _buscar_en_web_rss(consulta, max_resultados=max_resultados)

    with _CACHE_LOCK:
        _CACHE[clave] = (ahora, resultado)
        if len(_CACHE) > 500:
            mas_viejas = sorted(_CACHE.items(), key=lambda kv: kv[1][0])[:100]
            for k, _ in mas_viejas:
                _CACHE.pop(k, None)

    return resultado


def init_db() -> None:
    with _DB_LOCK:
        with sqlite3.connect(DB_PATH, timeout=15) as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS mensajes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id TEXT NOT NULL,
                    rol TEXT NOT NULL,
                    contenido TEXT NOT NULL,
                    fecha TEXT NOT NULL
                )
                """
            )
            conn.commit()


def guardar_mensaje_db(chat_id: str, rol: str, contenido: str, fecha: str) -> None:
    init_db()
    with _DB_LOCK:
        with sqlite3.connect(DB_PATH, timeout=15) as conn:
            conn.execute(
                "INSERT INTO mensajes (chat_id, rol, contenido, fecha) VALUES (?, ?, ?, ?)",
                (str(chat_id), rol, contenido, fecha),
            )
            conn.execute(
                """
                DELETE FROM mensajes
                WHERE chat_id = ? AND id NOT IN (
                    SELECT id FROM mensajes WHERE chat_id = ? ORDER BY id DESC LIMIT 20
                )
                """,
                (str(chat_id), str(chat_id)),
            )
            conn.commit()


def obtener_historial_db(chat_id: str) -> list[dict[str, str]]:
    init_db()
    with _DB_LOCK:
        with sqlite3.connect(DB_PATH, timeout=15) as conn:
            cur = conn.execute(
                "SELECT rol, contenido, fecha FROM mensajes WHERE chat_id = ? ORDER BY id ASC",
                (str(chat_id),),
            )
            filas = cur.fetchall()
    return [{"role": r, "content": c, "fecha": f} for r, c, f in filas]
