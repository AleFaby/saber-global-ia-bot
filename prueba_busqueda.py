from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus
import html
import re
import urllib.request
import xml.etree.ElementTree as ET


def _es_reciente(pub_date_str: str, max_horas: int = 36) -> bool:
    """Devuelve True si la fecha del ítem está dentro de las últimas max_horas."""
    if not pub_date_str:
        return True
    try:
        dt = parsedate_to_datetime(pub_date_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        ahora = datetime.now(timezone.utc)
        horas = abs((ahora - dt).total_seconds()) / 3600.0
        return horas <= max_horas
    except Exception:
        return True


def _leer_rss(url: str, max_items: int = 6) -> list[str]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Linux; Android 13) TermuxBot/1.0",
            "Accept": "application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        xml_data = resp.read()

    root = ET.fromstring(xml_data)
    salida = []
    for item in root.findall(".//item")[:max_items]:
        titulo_raw = item.findtext("title") or ""
        pub_date = (item.findtext("pubDate") or "").strip()
        if not _es_reciente(pub_date, max_horas=36):
            continue
        titulo = html.unescape(re.sub(r"\s+", " ", titulo_raw)).strip()
        if titulo:
            salida.append(f"- {titulo}" + (f" ({pub_date})" if pub_date else ""))
    return salida


def buscar_en_web(consulta: str, max_resultados: int = 8) -> str:
    """Consulta feeds RSS recientes y filtra resultados fuera de ventana."""
    fecha_str = datetime.now().strftime("%Y-%m-%d")
    feeds = [
        f"https://news.google.com/rss/search?q={quote_plus(f'{consulta} {fecha_str}')}&hl=es-419&gl=AR&ceid=AR:es-419",
        f"https://news.google.com/rss/search?q={quote_plus('partidos futbol hoy resultados 4 diciembre 2026')}&hl=es-419&gl=AR&ceid=AR:es-419",
        f"https://news.google.com/rss/search?q={quote_plus('football scores today')}&hl=en&gl=US&ceid=US:en",
    ]

    combinados = []
    vistos = set()

    for url in feeds:
        try:
            items = _leer_rss(url, max_items=6)
            for linea in items:
                clave = linea.lower()
                if clave not in vistos:
                    vistos.add(clave)
                    combinados.append(linea)
                    if len(combinados) >= max_resultados:
                        return "\n".join(combinados)
        except Exception:
            continue

    if not combinados:
        return "[No se encontraron noticias recientes en las últimas 36 horas.]"

    return "\n".join(combinados)


def armar_prompt_con_web(pregunta_usuario: str) -> str:
    fecha_hoy = datetime.now().strftime("%Y-%m-%d %H:%M")
    resultados = buscar_en_web(pregunta_usuario)
    return (
        f"Fecha y hora actual del sistema: {fecha_hoy}\n"
        f"Instrucción: Responde en español usando únicamente los resultados recientes adjuntos "
        f"si son relevantes para la fecha actual. No uses fechas pasadas que no correspondan a hoy. "
        f"Si los titulares no muestran todos los marcadores exactos, indícalo con claridad y ofrece "
        f"buscar por liga, equipo o torneo específico.\n\n"
        f"Resultados recientes:\n{resultados}\n\n"
        f"Pregunta del usuario:\n{pregunta_usuario}"
    )


if __name__ == "__main__":
    print(armar_prompt_con_web("Resultados de partidos de fútbol hoy"))
