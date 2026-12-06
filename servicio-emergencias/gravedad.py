NIVELES = {"baja": 1, "media": 2, "alta": 3}

CRITERIOS = [
    {"nombre": "Personas afectadas", "alta": "Más de 100", "media": "De 21 a 100", "baja": "20 o menos"},
    {
        "nombre": "Heridos, desaparecidos o fallecidos",
        "alta": "Hay desaparecidos o fallecidos",
        "media": "Solo hay heridos",
        "baja": "Ninguno",
    },
    {"nombre": "Recursos cubiertos", "alta": "Menos del 50 %", "media": "Del 50 % al 80 %", "baja": "Más del 80 %"},
]

REGLA = "La zona toma el nivel más alto que cumpla en cualquiera de los criterios."


def porcentaje_recursos(disponibles: int, requeridos: int) -> int:
    if not requeridos:
        return 100
    return round(disponibles * 100 / requeridos)


def consolidar_gravedad_emergencia(zonas: list[dict]) -> tuple[str, list[str]]:
    """La emergencia toma el nivel de su zona más grave reportada por servicio-ubicacion."""
    if not zonas:
        return "baja", ["Todavía no hay zonas afectadas registradas"]

    peor_zona = max(zonas, key=lambda z: (NIVELES.get(z.get("gravedad", "baja"), 1), z.get("personasAfectadas", 0)))
    peor_nivel = peor_zona.get("gravedad", "baja")
    peores_motivos = peor_zona.get("motivos") or [peor_zona.get("motivo", "Sin detalle")]
    motivos = [f"La zona más grave es {peor_zona.get('nombre', 'Zona principal')}"] + peores_motivos
    return peor_nivel, motivos


def motivo_corto(nivel: str, motivos: list[str]) -> str:
    if nivel == "baja":
        return "Baja: pocos afectados y recursos cubiertos"
    razon = next((m for m in motivos if not m.startswith("La zona")), motivos[0])
    return f"{nivel.capitalize()} porque: {razon[0].lower()}{razon[1:]}"
