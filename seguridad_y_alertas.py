PALABRAS_RIESGO_FRAUDE = {
    "estafa", "estafas", "scam", "fraude", "fraudulenta", "piramide", "ponzi",
    "cripto", "criptomoneda", "criptomonedas", "crypto", "bitcoin", "usdt",
    "inversion", "inversiones", "rendimiento", "ganancia", "ganancias",
    "duplicar", "wallet", "billetera", "seed", "frase semilla", "clave privada",
    "phishing", "enlace", "link", "apk", "soporte tecnico", "soporte técnico"
}

PALABRAS_CAMARAS_SEG = {
    "camara", "cámara", "camaras", "cámaras", "rtsp", "onvif", "nvr", "dvr",
    "ip camera", "cctv", "port forwarding", "puerto", "puertos", "upnp", "vpn",
    "firmware", "acceso remoto", "ciberseguridad", "seguridad de red"
}

def es_consulta_riesgo_fraude(texto: str) -> bool:
    t = (texto or "").lower()
    return any(k in t for k in PALABRAS_RIESGO_FRAUDE)

def es_consulta_camaras_seg(texto: str) -> bool:
    t = (texto or "").lower()
    return any(k in t for k in PALABRAS_CAMARAS_SEG)

def instruccion_extra_dominio(texto: str) -> str:
    extras = []
    if es_consulta_riesgo_fraude(texto):
        extras.append(
            "Evaluación preventiva de riesgo en apps/finanzas/cripto: señalá de forma objetiva y clara "
            "posibles banderas rojas (promesas de retorno garantizado o desmedido, urgencia para depositar, "
            "instalación de APK o apps fuera de tiendas oficiales, suplantación de identidad, dominios nuevos/raros "
            "o solicitudes de frases semilla/claves privadas), qué comprobaciones concretas hacer en fuentes oficiales "
            "y qué medidas de protección tomar. Aclarar siempre que es orientación preventiva y no dictamen legal "
            "ni certificación definitiva."
        )
    if es_consulta_camaras_seg(texto):
        extras.append(
            "Asistencia técnica en ciberseguridad y control remoto de cámaras (estrictamente para entornos propios "
            "o autorizados): estructurá con claridad el diagnóstico técnico, puntos de exposición habituales "
            "(credenciales débiles o por defecto, servicios/puertos expuestos, UPnP habilitado, firmware desactualizado, "
            "falta de cifrado o VPN/segmentación de red) y pasos prácticos de verificación y endurecimiento (hardening)."
        )
    return " ".join(extras)

def texto_auditacam() -> str:
    return (
        "Checklist técnico — Control remoto y seguridad de cámaras (entornos propios o autorizados):\n"
        "1. Identidad y accesos: cambiar contraseñas por defecto, usar claves robustas, evitar usuarios genéricos y habilitar 2FA si el equipo lo soporta.\n"
        "2. Exposición de red: evitar abrir puertos directamente a internet sin control; priorizar VPN hacia la red local o túnel cifrado.\n"
        "3. Servicios y UPnP: desactivar UPnP si no es estrictamente necesario y cerrar protocolos/puertos innecesarios.\n"
        "4. Cifrado y protocolos: verificar HTTPS/RTSPS o segmentación en VLAN/red aislada para cámaras y grabadores (NVR/DVR).\n"
        "5. Mantenimiento y registros: mantener firmware actualizado desde canales oficiales, revisar logs de acceso y sincronizar hora (NTP).\n\n"
        "Podés enviarme marca/modelo, protocolo (RTSP/ONVIF) o síntomas de tu entorno autorizado para revisarlo paso a paso."
    )
