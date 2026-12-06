import json
import os
import time
from datetime import datetime
import requests
from seguridad_y_alertas import instruccion_extra_dominio, texto_auditacam
from mejoras_bot import (
    MODOS_DISPONIBLES,
    obtener_modo_usuario,
    instruccion_modo,
    enviar_telegram_largo,
    transcribir_audio_groq,
    menu_ayuda_texto,
)

try:
    from ddgs import DDGS
except Exception:
    DDGS = None

def cargar_env(ruta=".env"):
    if os.path.exists(ruta):
        with open(ruta, "r", encoding="utf-8") as f:
            for linea in f:
                linea = linea.strip()
                if not linea or linea.startswith("#") or "=" not in linea:
                    continue
                clave, valor = linea.split("=", 1)
                clave = clave.strip()
                valor = valor.strip().strip('"').strip("'")
                if clave and clave not in os.environ:
                    os.environ[clave] = valor

cargar_env()

TELEGRAM_TOKEN = (
    os.environ.get("TELEGRAM_BOT_TOKEN")
    or os.environ.get("BOT_TOKEN")
    or ""
).strip()
GROQ_API_KEY = (
    os.environ.get("GROQ_API_KEY")
    or os.environ.get("AI_API_KEY")
    or ""
).strip()
GROQ_MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-20b").strip()

CARPETA_MOVIL = os.path.expanduser("~/storage/downloads/SaberGlobalIA")
os.makedirs(CARPETA_MOVIL, exist_ok=True)
JSON_PATH = os.path.join(CARPETA_MOVIL, "datos_bot.json")
TXT_PATH = os.path.join(CARPETA_MOVIL, "conversaciones.txt")

def cargar_datos():
    if os.path.exists(JSON_PATH):
        try:
            with open(JSON_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and "usuarios" in data:
                    return data
        except Exception:
            pass
    return {"usuarios": {}}

def guardar_datos(data):
    tmp_path = JSON_PATH + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, JSON_PATH)

def registrar_en_txt(fecha_str, chat_id, perfil, pregunta, respuesta, uso_web):
    linea = (
        f"========================================\n"
        f"Fecha: {fecha_str}\n"
        f"Usuario: {perfil.get('nombre', 'Sin nombre')} (@{perfil.get('username', '')}) | ID: {chat_id}\n"
        f"Idioma: {perfil.get('language_code', 'desconocido')} | Web: {'SI' if uso_web else 'NO'}\n"
        f"Pregunta: {pregunta}\n"
        f"Respuesta: {respuesta}\n"
    )
    with open(TXT_PATH, "a", encoding="utf-8") as f:
        f.write(linea)

from prueba_busqueda import buscar_en_web as _buscar_en_web_rss

def buscar_web(consulta: str) -> str:
    return _buscar_en_web_rss(consulta, max_resultados=8)



def consultar_ia(mensaje_usuario, lang_code="es", historial=None, notas=None, web_info="", estilo_modo="", extra_dominio=""):
    fecha_hoy = datetime.now().strftime("%Y-%m-%d %H:%M")
    notas_txt = "; ".join(notas[-10:]) if notas else "Ninguna aún"
    extra_modo = f" Estilo de respuesta solicitado: {estilo_modo}" if estilo_modo else ""
    extra_dom = f" {extra_dominio}" if extra_dominio else ""
    system_prompt = (
        f"Sos Saber Global IA, un asistente enciclopédico, analítico y técnico global. "
        f"Respondé SIEMPRE en el idioma correspondiente al código de idioma de Telegram '{lang_code}' "
        f"o en el idioma en que esté escrito el mensaje del usuario (si es español, usá un tono claro, "
        f"amable y natural). Fecha y hora actual: {fecha_hoy}. "
        f"Temáticas principales: cultura general, historia, ciencia, tecnología, deportes y predicciones "
        f"deportivas orientativas (análisis estadístico y orientativo, sin garantizar resultados ni dar "
        f"asesoramiento financiero/apuestas), investigaciones, cámaras de seguridad en entornos propios o "
        f"autorizados (configuración, redes, CCTV/IP, ángulos, almacenamiento y buenas prácticas; sin acceso "
        f"en vivo a cámaras ni archivos privados) y temas de anatomía/sexualidad/adultos bajo supervisión "
        f"dentro de las políticas de seguridad del modelo. "
        f"Datos recordados del usuario: {notas_txt}. "
        f"Si tenés resultados web recientes, usalos para responder con información actual y aclará si "
        f"algún dato en tiempo real no está disponible."
    )

    contenido_user = mensaje_usuario
    if web_info:
        contenido_user = (
            f"Resultados recientes de búsqueda web:\n{web_info}\n\n"
            f"Mensaje del usuario:\n{mensaje_usuario}"
        )

    mensajes = [{"role": "system", "content": system_prompt}]
    for turn in (historial or [])[-10:]:
        if turn.get("role") in ("user", "assistant") and turn.get("content"):
            mensajes.append({"role": turn["role"], "content": turn["content"]})
    mensajes.append({"role": "user", "content": contenido_user})

    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": GROQ_MODEL,
            "messages": mensajes,
            "temperature": 0.6,
        },
        timeout=45,
    )
    resp.raise_for_status()
    data = resp.json()
    texto_resp = data["choices"][0]["message"]["content"].strip()

    if texto_resp.lower().startswith("i'm sorry, but i can't help with that") or texto_resp.lower().startswith("i’m sorry, but i can’t help with that"):
        aviso_prompt = (
            f"Escribí un mensaje breve y amable en el idioma del código '{lang_code}' (o español si no es claro) "
            f"explicando que no podés ayudar con esa solicitud específica, pero sí con cultura general, "
            f"deportes, análisis deportivos orientativos, investigaciones, configuración técnica de cámaras "
            f"propias/autorizadas, ciencia o historia."
        )
        r2 = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": GROQ_MODEL,
                "messages": [{"role": "user", "content": aviso_prompt}],
                "temperature": 0.4,
            },
            timeout=30,
        )
        if r2.ok:
            texto_resp = r2.json()["choices"][0]["message"]["content"].strip()

    return texto_resp

def enviar_telegram(chat_id, texto):
    if not texto:
        return
    tam = 3800
    for i in range(0, len(texto), tam):
        parte = texto[i:i + tam]
        requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
            json={"chat_id": chat_id, "text": parte},
            timeout=20,
        )

def actualizar_notas_usuario(usuario_obj, texto):
    bajos = texto.lower()
    activadores = ("recorda ", "recordá ", "acordate ", "me gusta ", "prefiero ", "mi nombre es ", "soy de ")
    if any(act in bajos for act in activadores):
        notas = usuario_obj.setdefault("notas", [])
        limpio = texto.strip()[:180]
        if limpio not in notas:
            notas.append(limpio)
            usuario_obj["notas"] = notas[-15:]

from telegram_media_flow import (
    ensure_media_db_ready,
    handle_photo_message,
    handle_image_gen_command,
)

def main():
    ensure_media_db_ready()
    if not TELEGRAM_TOKEN or not GROQ_API_KEY:
        print("Falta TELEGRAM_BOT_TOKEN o GROQ_API_KEY en .env o entorno.")
        return

    print("Saber Global IA iniciado con memoria en carpeta del movil y busqueda web...")
    offset = None
    while True:
        try:
            params = {"timeout": 25}
            if offset is not None:
                params["offset"] = offset
            r = requests.get(
                f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/getUpdates",
                params=params,
                timeout=35,
            )
            r.raise_for_status()
            payload = r.json()
            for upd in payload.get("result", []):
                offset = upd["update_id"] + 1
                msg = upd.get("message") or upd.get("edited_message")
                if not msg:
                    continue
                if handle_photo_message(TELEGRAM_TOKEN, msg, enviar_telegram):
                    continue
                if not msg or "text" not in msg:
                    continue

                chat_id = str(msg["chat"]["id"])
                texto = msg["text"].strip()
                remitente = msg.get("from", {})
                lang_code = remitente.get("language_code") or "es"
                nombre = " ".join(p for p in [remitente.get("first_name", ""), remitente.get("last_name", "")] if p).strip() or "Usuario"
                username = remitente.get("username") or ""
                ahora_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                datos = cargar_datos()
                u = datos["usuarios"].setdefault(chat_id, {
                    "perfil": {
                        "nombre": nombre,
                        "username": username,
                        "language_code": lang_code,
                        "primer_contacto": ahora_str,
                        "ultima_vez": ahora_str,
                        "total_mensajes": 0,
                    },
                    "notas": [],
                    "historial": [],
                })
                perfil = u["perfil"]
                perfil["nombre"] = nombre
                perfil["username"] = username
                perfil["language_code"] = lang_code
                perfil["ultima_vez"] = ahora_str
                perfil["total_mensajes"] = perfil.get("total_mensajes", 0) + 1

                if not texto and (msg.get("voice") or msg.get("audio")):
                    media_obj = msg.get("voice") or msg.get("audio")
                    file_id_audio = media_obj.get("file_id", "")
                    texto_voz = transcribir_audio_groq(
                        file_id_audio,
                        TELEGRAM_TOKEN,
                        GROQ_API_KEY,
                        lang_code=lang_code,
                    )
                    if texto_voz:
                        texto = texto_voz
                    else:
                        enviar_telegram(chat_id, "No pude transcribir el audio. Probá enviarlo de nuevo o escribir tu consulta.")
                        continue

                modo_actual = obtener_modo_usuario(u)
                estilo_actual = instruccion_modo(u)
                web_info = ""

                if texto == "/auditacam":
                    enviar_telegram_largo(enviar_telegram, chat_id, texto_auditacam())
                    registrar_en_txt(ahora_str, chat_id, perfil, texto, texto_auditacam(), False)
                    continue

                if texto == "/estado":
                    total_u = len(datos.get("usuarios", {}))
                    n_notas = len(u.get("notas", []))
                    n_hist = len(u.get("historial", []))
                    web_ok = "activa" if DDGS is not None else "no disponible"
                    res_estado = (
                        f"Estado Saber Global IA:\n"
                        f"• Modo actual: {modo_actual}\n"
                        f"• Notas guardadas: {n_notas} | Historial: {n_hist} msgs\n"
                        f"• Usuarios registrados: {total_u}\n"
                        f"• Búsqueda web: {web_ok}"
                    )
                    enviar_telegram_largo(enviar_telegram, chat_id, res_estado)
                    registrar_en_txt(ahora_str, chat_id, perfil, texto, res_estado, False)
                    continue

                if texto.lower().startswith("/imagen "):
                    def _enviar_gen_resp(cid, txt):
                        enviar_telegram_largo(enviar_telegram, cid, txt)
                    if handle_image_gen_command(TELEGRAM_TOKEN, msg, texto, _enviar_gen_resp):
                        registrar_en_txt(ahora_str, chat_id, perfil, texto, "[Solicitud de generación de imagen]", False)
                        guardar_datos(datos)
                        continue

                if texto == "/ayuda":
                    enviar_telegram_largo(enviar_telegram, chat_id, menu_ayuda_texto(lang_code))
                    continue

                if texto == "/misnotas":
                    lista_notas = u.get("notas", [])
                    if lista_notas:
                        texto_notas = "Notas guardadas en este chat:\n• " + "\n• ".join(lista_notas[-15:])
                    else:
                        texto_notas = "Todavía no hay notas guardadas en este chat."
                    enviar_telegram_largo(enviar_telegram, chat_id, texto_notas)
                    continue

                if texto.startswith("/modo"):
                    partes_modo = texto.split(maxsplit=1)
                    if len(partes_modo) == 1 or partes_modo[1].strip().lower() not in MODOS_DISPONIBLES:
                        enviar_telegram(
                            chat_id,
                            f"Modo actual: {modo_actual}. Usá: /modo simple | /modo normal | /modo experto",
                        )
                    else:
                        nuevo_modo = partes_modo[1].strip().lower()
                        u["modo"] = nuevo_modo
                        guardar_datos(datos)
                        enviar_telegram(chat_id, f"Listo, modo cambiado a '{nuevo_modo}'.")
                    continue

                if texto == "/borrar":
                    u["historial"] = []
                    u["notas"] = []
                    guardar_datos(datos)
                    enviar_telegram(chat_id, consultar_ia(
                        f"Confirmá brevemente en el idioma '{lang_code}' que se borró el historial y las notas guardadas de este chat.",
                        lang_code=lang_code,
                    ))
                    registrar_en_txt(ahora_str, chat_id, perfil, texto, "Historial y notas borrados.", False)
                    continue

                if texto == "/start":
                    prompt_start = (
                        f"Saludá de forma breve y clara como Saber Global IA en el idioma del código '{lang_code}' "
                        f"(o español si no es claro) e indicá que puede consultar sobre cultura general, ciencia, "
                        f"historia, deportes y análisis orientativos, investigaciones, configuración técnica de cámaras "
                        f"propias/autorizadas y temas de anatomía/sexualidad/adultos bajo supervisión."
                    )
                    respuesta = consultar_ia(prompt_start, lang_code=lang_code, historial=u.get("historial", []), notas=u.get("notas", []), estilo_modo=estilo_actual)
                else:
                    actualizar_notas_usuario(u, texto)
                    web_info = buscar_web(texto)
                    extra_dom_msg = instruccion_extra_dominio(texto)
                    respuesta = consultar_ia(
                        texto,
                        lang_code=lang_code,
                        historial=u.get("historial", []),
                        notas=u.get("notas", []),
                        web_info=web_info,
                        estilo_modo=estilo_actual,
                        extra_dominio=extra_dom_msg,
                    )

                u["historial"].append({"role": "user", "content": texto, "fecha": ahora_str})
                u["historial"].append({"role": "assistant", "content": respuesta, "fecha": ahora_str})
                u["historial"] = u["historial"][-20:]

                guardar_datos(datos)
                registrar_en_txt(ahora_str, chat_id, perfil, texto, respuesta, bool(web_info))
                enviar_telegram_largo(enviar_telegram, chat_id, respuesta)
                print(f"[{ahora_str}] {nombre} ({chat_id}) [{lang_code}]: {texto[:50]}")

        except KeyboardInterrupt:
            print("\nBot detenido manualmente.")
            break
        except Exception as e:
            print("Error en bucle principal:", e)
            time.sleep(4)

if __name__ == "__main__":
    main()
