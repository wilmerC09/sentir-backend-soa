NIVELES = {"baja": 1, "media": 2, "alta": 3}


def porcentaje_recursos(disponibles: int, requeridos: int) -> int:
    if not requeridos:
        return 100
    return round(disponibles * 100 / requeridos)


def calcular_gravedad(
    personas: int,
    heridos: int,
    desaparecidos: int,
    fallecidos: int,
    disponibles: int,
    requeridos: int,
):
    """Calcula nivel de gravedad ('alta', 'media', 'baja') y sus motivos explícitos."""
    revisiones = []

    if personas > 100:
        revisiones.append(("alta", f"{personas} personas afectadas (más de 100)"))
    elif personas > 20:
        revisiones.append(("media", f"{personas} personas afectadas (entre 21 y 100)"))
    else:
        revisiones.append(("baja", f"{personas} personas afectadas (20 o menos)"))

    if desaparecidos > 0 or fallecidos > 0:
        partes = []
        if desaparecidos:
            partes.append(f"{desaparecidos} personas desaparecidas")
        if fallecidos:
            partes.append(f"{fallecidos} personas fallecidas")
        revisiones.append(("alta", " y ".join(partes)))
    elif heridos > 0:
        revisiones.append(("media", f"{heridos} personas heridas"))
    else:
        revisiones.append(("baja", "No hay heridos, desaparecidos ni fallecidos"))

    pct = porcentaje_recursos(disponibles, requeridos)
    if pct < 50:
        revisiones.append(("alta", f"Solo el {pct} % de los recursos cubiertos"))
    elif pct <= 80:
        revisiones.append(("media", f"{pct} % de los recursos cubiertos"))
    else:
        revisiones.append(("baja", f"{pct} % de los recursos cubiertos"))

    nivel = max(revisiones, key=lambda r: NIVELES[r[0]])[0]
    motivos = [texto for n, texto in revisiones if n == nivel]
    return nivel, motivos


def gravedad_zona(zona):
    return calcular_gravedad(
        zona.personas_afectadas,
        zona.heridos,
        zona.desaparecidos,
        zona.fallecidos,
        zona.recursos_disponibles,
        zona.recursos_requeridos,
    )


def motivo_corto(nivel: str, motivos: list[str]) -> str:
    if nivel == "baja":
        return "Baja: pocos afectados y recursos cubiertos"
    razon = next((m for m in motivos if not m.startswith("La zona")), motivos[0])
    return f"{nivel.capitalize()} porque: {razon[0].lower()}{razon[1:]}"
