import csv
import io
from fpdf import FPDF
from gravedad import consolidar_gravedad_emergencia, porcentaje_recursos


def _texto_latin1(texto: str) -> str:
    """Evita errores de codificación en fuentes estándar de FPDF (Helvetica/Latin-1)."""
    return (texto or "").encode("latin-1", "replace").decode("latin-1")


def _resumen_zonas(zonas: list[dict]) -> dict:
    return {
        "personas": sum(z.get("personasAfectadas", 0) for z in zonas),
        "heridos": sum(z.get("heridos", 0) for z in zonas),
        "desaparecidos": sum(z.get("desaparecidos", 0) for z in zonas),
        "fallecidos": sum(z.get("fallecidos", 0) for z in zonas),
        "viviendas": sum(z.get("viviendasAfectadas", 0) for z in zonas),
        "disponibles": sum(z.get("recursosDisponibles", 0) for z in zonas),
        "requeridos": sum(z.get("recursosRequeridos", 0) for z in zonas),
    }


def crear_pdf_en_memoria(reporte, emergencia, usuario, zonas: list[dict]) -> bytes:
    r = _resumen_zonas(zonas)
    nivel, motivos = consolidar_gravedad_emergencia(zonas)

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, _texto_latin1(f"SENTIR - {reporte.tipo}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 7, _texto_latin1(f"Emergencia: {emergencia.nombre} ({emergencia.municipio})"), new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, _texto_latin1(f"Generado por: {usuario.nombre} - {usuario.entidad}"), new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, _texto_latin1(f"Fecha: {reporte.fecha.strftime('%d/%m/%Y %H:%M')}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, _texto_latin1(f"Gravedad: {nivel.upper()}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    for m in motivos:
        pdf.cell(0, 6, _texto_latin1("  - " + m), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, "Resumen", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    lineas = [
        f"Zonas afectadas: {len(zonas)} de {emergencia.zonas_monitoreadas}",
        f"Personas afectadas: {r['personas']} de {emergencia.personas_registradas} registradas",
        f"Heridos: {r['heridos']}   Desaparecidos: {r['desaparecidos']}   Fallecidos: {r['fallecidos']}",
        f"Viviendas afectadas: {r['viviendas']}",
        f"Recursos disponibles: {r['disponibles']} de {r['requeridos']} "
        f"({porcentaje_recursos(r['disponibles'], r['requeridos'])} %)",
    ]
    for linea in lineas:
        pdf.cell(0, 6, _texto_latin1(linea), new_x="LMARGIN", new_y="NEXT")

    if reporte.incluir_zonas and zonas:
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 8, "Detalle por zona", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "B", 10)
        anchos = [45, 22, 25, 30, 68]
        for titulo, w in zip(["Zona", "Gravedad", "Personas", "Recursos", "Necesidades"], anchos):
            pdf.cell(w, 7, titulo, border=1)
        pdf.ln()
        pdf.set_font("Helvetica", "", 10)
        for z in zonas:
            necesidades_str = ", ".join(z.get("necesidades", []))
            fila = [
                z.get("nombre", "")[:22],
                z.get("gravedad", "baja").capitalize(),
                str(z.get("personasAfectadas", 0)),
                f"{z.get('recursosDisponibles', 0)} de {z.get('recursosRequeridos', 0)}",
                necesidades_str[:34],
            ]
            for valor, w in zip(fila, anchos):
                pdf.cell(w, 7, _texto_latin1(valor), border=1)
            pdf.ln()

    return bytes(pdf.output())


def crear_csv_en_memoria(emergencia, zonas: list[dict]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow(
        [
            "Emergencia",
            "Zona",
            "Gravedad",
            "Personas",
            "Heridos",
            "Desaparecidos",
            "Fallecidos",
            "Viviendas",
            "Recursos disponibles",
            "Recursos requeridos",
            "Necesidades",
        ]
    )
    for z in zonas:
        writer.writerow(
            [
                emergencia.nombre,
                z.get("nombre", ""),
                z.get("gravedad", "baja"),
                z.get("personasAfectadas", 0),
                z.get("heridos", 0),
                z.get("desaparecidos", 0),
                z.get("fallecidos", 0),
                z.get("viviendasAfectadas", 0),
                z.get("recursosDisponibles", 0),
                z.get("recursosRequeridos", 0),
                ",".join(z.get("necesidades", [])),
            ]
        )
    return buffer.getvalue().encode("utf-8-sig")
