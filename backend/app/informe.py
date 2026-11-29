"""Generación del informe final en Word a partir de los datos de la auditoría.

Es la idea central de Folio: los datos se registran una vez y el documento
se arma solo. En la versión corporativa este módulo llenará la plantilla
oficial con marcadores (docxtpl); aquí se arma con python-docx.
"""
from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

from .graficos import cronograma_png, equipo_png

from .models import Auditoria
from .permisos import aspectos_generales, cargo_texto
from .routers.fotos import ruta_foto

AZUL = RGBColor(0x1F, 0x3A, 0x5F)


def _titulo(doc: Document, texto: str, nivel: int = 1) -> None:
    h = doc.add_heading(texto, level=nivel)
    for run in h.runs:
        run.font.color.rgb = AZUL


def _fila(tabla, etiqueta: str, valor: str) -> None:
    celdas = tabla.add_row().cells
    celdas[0].text = etiqueta
    celdas[0].paragraphs[0].runs[0].bold = True
    celdas[1].text = valor


def generar_informe(auditoria: Auditoria) -> bytes:
    doc = Document()
    estilo = doc.styles["Normal"]
    estilo.font.name = "Calibri"
    estilo.font.size = Pt(11)

    marca = doc.add_paragraph("CONFIDENCIAL")
    marca.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    marca.runs[0].bold = True

    _titulo(doc, f"Informe de auditoría interna\n{auditoria.nombre}", 0)
    doc.add_paragraph(f"Código: {auditoria.codigo}")
    doc.add_paragraph(f"Perfil: {auditoria.perfil.nombre}")
    doc.add_paragraph(f"Periodo evaluado: {auditoria.periodo_desde:%d/%m/%Y} a {auditoria.periodo_hasta:%d/%m/%Y}")
    doc.add_paragraph(f"Estado: {auditoria.estado.replace('_', ' ')}")

    _titulo(doc, "1. Resumen ejecutivo")
    _titulo(doc, "Objetivo", 2)
    doc.add_paragraph(auditoria.objetivo)

    _titulo(doc, "Alcance", 2)
    macrotemas = [(m.titulo, m.items) for m in auditoria.macrotemas]
    fijo = aspectos_generales(auditoria.nombre)
    for titulo, items in macrotemas + [(fijo["titulo"], fijo["items"])]:
        p = doc.add_paragraph()
        p.add_run("➢ " + titulo).bold = True
        for item in items:
            doc.add_paragraph(item, style="List Bullet 2")

    _titulo(doc, "Papeles de trabajo", 2)
    for alcance in auditoria.alcances:
        doc.add_paragraph(f"{alcance.referencia} — {alcance.nombre}", style="List Bullet")

    if auditoria.fases:
        _titulo(doc, "Cronograma de trabajo", 2)
        doc.add_picture(BytesIO(cronograma_png(auditoria.fases)), width=Inches(6.3))
    if auditoria.equipo:
        _titulo(doc, "Equipo auditor", 2)
        miembros = [(m.usuario.nombre, cargo_texto(m.cargo, auditoria.perfil.nombre), ruta_foto(m.usuario))
                    for m in auditoria.equipo]
        ancho = 6.3 if len(miembros) >= 3 else 2.3 * len(miembros)
        doc.add_picture(BytesIO(equipo_png(miembros)), width=Inches(ancho))

    hallazgos = [h for a in auditoria.alcances for h in a.hallazgos]
    _titulo(doc, "Resumen de hallazgos", 2)
    resumen = doc.add_table(rows=1, cols=3)
    resumen.style = "Light Grid Accent 1"
    for celda, texto in zip(resumen.rows[0].cells, ["N.º", "Hallazgo", "Nivel de riesgo"]):
        celda.text = texto
    for i, h in enumerate(hallazgos, start=1):
        fila = resumen.add_row().cells
        fila[0].text = f"2.{i}"
        fila[1].text = h.titulo
        fila[2].text = h.nivel_riesgo.capitalize()

    conteo = {n: sum(1 for h in hallazgos if h.nivel_riesgo == n) for n in ("alto", "medio", "bajo")}
    doc.add_paragraph(
        f"Se identificaron {len(hallazgos)} hallazgos: {conteo['alto']} de riesgo alto, "
        f"{conteo['medio']} de riesgo medio y {conteo['bajo']} de riesgo bajo."
    )

    _titulo(doc, "2. Detalle de hallazgos")
    for i, h in enumerate(hallazgos, start=1):
        _titulo(doc, f"2.{i} {h.titulo}", 2)
        tabla = doc.add_table(rows=0, cols=2)
        tabla.style = "Table Grid"
        _fila(tabla, "Antecedente", h.antecedente)
        _fila(tabla, "Hallazgo", h.descripcion)
        _fila(tabla, "Causas", h.causas)
        _fila(tabla, "Efectos", h.efectos)
        _fila(tabla, "Nivel de riesgo", h.nivel_riesgo.capitalize())
        planes = "\n".join(
            f"• {p.accion} — Responsable: {p.responsable} — Fecha: {p.fecha_compromiso:%d/%m/%Y}" for p in h.planes
        )
        _fila(tabla, "Planes de acción", planes)
        doc.add_paragraph()

    salida = BytesIO()
    doc.save(salida)
    return salida.getvalue()
