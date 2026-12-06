import random

TRIVIAS = [
    ("¿Qué planeta del Sistema Solar tiene los días más largos que su año (tarda más en rotar sobre su eje que en dar una vuelta al Sol)?", "Venus."),
    ("¿En qué año llegó el ser humano a la Luna por primera vez?", "En 1969 (misión Apolo 11)."),
    ("¿Cuál es el elemento químico más abundante en el universo observable?", "El hidrógeno."),
]

IDEAS_COMPRA_BASE = [
    "Define un presupuesto máximo y el uso principal antes de elegir.",
    "Compara al menos 2 o 3 alternativas similares y revisa reseñas recientes de usuarios reales.",
    "Prioriza garantía, repuestos o soporte técnico antes que un descuento mínimo.",
]


def obtener_trivia_aleatoria() -> str:
    pregunta, respuesta = random.choice(TRIVIAS)
    return f"Trivia express:\n{pregunta}\n\n(Respuesta: {respuesta})"


def armar_guia_compra(consulta: str) -> str:
    tips = "\n".join(f"- {t}" for t in IDEAS_COMPRA_BASE)
    return (
        f"Para tu búsqueda sobre '{consulta}', ten en cuenta estos criterios rápidos:\n"
        f"{tips}\n"
        "Si me dices tu presupuesto aproximado y país/moneda, afinamos opciones concretas."
    )


def detectar_gancho(texto: str) -> str:
    t = (texto or "").strip().lower()
    if any(k in t for k in ("trivia", "juego", "dato curioso", "curiosidad", "reto")):
        return obtener_trivia_aleatoria()
    if any(k in t for k in ("comprar", "precio", "regalo", "recomienda", "recomendacion", "recomendación", "barato", "oferta")):
        return armar_guia_compra(texto)
    return ""
