"""Papel de trabajo en Word con la estructura del formato institucional AP.PT.

    Encabezado (logo) · «Papeles de Trabajo» · «Auditoría: <nombre>»
    1. Identificación de la auditoría  (tabla de dos columnas)
    2. Identificación del control      (Riesgos y Objetivo de la Prueba Sustantiva, numerados)
    3. Definición de la Prueba         (1. Detalle de la prueba, en recuadro)
       2. Trabajo realizado: A. Información utilizada · B. Trabajo realizado
       Conclusiones

El contenido libre llega como bloques (párrafo, subtítulo, lista, tabla, imagen) y cada uno
se convierte en su equivalente en Word. Es independiente del informe final (informe.py).
"""
from io import BytesIO
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

from .config import settings
from .models import Alcance

AZUL = RGBColor(0x1F, 0x38, 0x64)
FONDO_ENCABEZADO = "1F3864"
FUENTE = "Calibri"
VINETAS = {"vinetas": "•", "flechas": "➢"}
ANCHOS = {"completa": 6.4, "media": 4.0, "pequena": 2.4}  # pulgadas


# ---------- utilidades de formato ----------
def _sombrear(celda, color: str) -> None:
    propiedades = celda._tc.get_or_add_tcPr()
    sombra = OxmlElement("w:shd")
    sombra.set(qn("w:val"), "clear")
    sombra.set(qn("w:color"), "auto")
    sombra.set(qn("w:fill"), color)
    propiedades.append(sombra)


def _anchos(tabla, anchos_cm: list[float]) -> None:
    """Fija el ancho de las columnas (Word y LibreOffice respetan el de cada celda y el de la grilla)."""
    tabla.autofit = False
    for columna, ancho in zip(tabla.columns, anchos_cm):
        columna.width = Cm(ancho)
    for fila in tabla.rows:
        for celda, ancho in zip(fila.cells, anchos_cm):
            celda.width = Cm(ancho)


def _sin_parrafo_inicial(celda) -> None:
    """Una celda nueva trae un párrafo vacío; se quita si ya se agregó contenido después."""
    if len(celda.paragraphs) > 1 and not celda.paragraphs[0].text:
        celda._tc.remove(celda.paragraphs[0]._p)


def _parrafo(contenedor, texto: str = "", negrita: bool = False, tamano: float | None = None,
             sangria: float = 0, francesa: float = 0, despues: float = 4, alinear=None, subrayado: bool = False):
    p = contenedor.add_paragraph()
    formato = p.paragraph_format
    formato.space_after = Pt(despues)
    formato.space_before = Pt(0)
    if sangria or francesa:
        formato.left_indent = Cm(sangria + francesa)
        formato.first_line_indent = Cm(-francesa) if francesa else None
    if alinear is not None:
        p.alignment = alinear
    if texto:
        run = p.add_run(texto)
        run.bold = negrita
        run.underline = subrayado
        if tamano:
            run.font.size = Pt(tamano)
    return p


def _primer_parrafo(celda, texto: str, negrita: bool = False):
    p = celda.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run(texto)
    run.bold = negrita
    return p


def _lista(contenedor, items: list[str], estilo: str, sangria: float = 0.6) -> None:
    for i, item in enumerate(items, start=1):
        marca = f"{i}." if estilo == "numeros" else VINETAS.get(estilo, "•")
        p = _parrafo(contenedor, sangria=sangria, francesa=0.6, despues=2)
        p.add_run(f"{marca}\t{item}")
        p.paragraph_format.tab_stops.add_tab_stop(Cm(sangria + 0.6))


def _tabla(contenedor, bloque: dict, ancho_cm: float = 17.0) -> None:
    encabezados = (["#"] if bloque.get("numerar") else []) + bloque["encabezados"]
    tabla = contenedor.add_table(rows=1, cols=len(encabezados))
    tabla.style = "Table Grid"
    tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
    for celda, texto in zip(tabla.rows[0].cells, encabezados):
        _sombrear(celda, FONDO_ENCABEZADO)
        run = _primer_parrafo(celda, texto, negrita=True).runs[0]
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        run.font.size = Pt(9)
        celda.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for n, fila in enumerate(bloque["filas"], start=1):
        valores = ([str(n)] if bloque.get("numerar") else []) + fila
        for celda, texto in zip(tabla.add_row().cells, valores):
            _primer_parrafo(celda, texto).runs[0].font.size = Pt(9)
    total = ancho_cm
    if bloque.get("numerar"):
        resto = (total - 0.9) / (len(encabezados) - 1)
        _anchos(tabla, [0.9] + [resto] * (len(encabezados) - 1))
        for fila in tabla.rows[1:]:
            fila.cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        _anchos(tabla, [total / len(encabezados)] * len(encabezados))
    _parrafo(contenedor, despues=2)  # espacio después de la tabla


def _imagen(contenedor, bloque: dict, imagenes: dict[int, Path], ancho_max: float) -> None:
    ruta = imagenes.get(bloque["imagen_id"])
    if ruta is None or not ruta.is_file():
        _parrafo(contenedor, "[Imagen no disponible]")
        return
    p = _parrafo(contenedor, despues=2, alinear=WD_ALIGN_PARAGRAPH.CENTER)
    p.add_run().add_picture(str(ruta), width=Inches(min(ANCHOS.get(bloque.get("ancho"), 6.4), ancho_max)))
    if bloque.get("pie"):
        pie = _parrafo(contenedor, bloque["pie"], tamano=9, alinear=WD_ALIGN_PARAGRAPH.CENTER, despues=6)
        pie.runs[0].italic = True


def _bloques(contenedor, bloques: list[dict], imagenes: dict[int, Path], ancho_max: float = 6.6,
             sangria: float = 0) -> None:
    for bloque in bloques:
        tipo = bloque["tipo"]
        if tipo == "parrafo":
            for linea in bloque["texto"].split("\n"):
                _parrafo(contenedor, linea, sangria=sangria, alinear=WD_ALIGN_PARAGRAPH.JUSTIFY)
        elif tipo == "subtitulo":
            _parrafo(contenedor, bloque["texto"], negrita=True, sangria=sangria, despues=3)
        elif tipo == "lista":
            _lista(contenedor, bloque["items"], bloque.get("estilo", "vinetas"), sangria=sangria + 0.4)
        elif tipo == "tabla":
            _tabla(contenedor, bloque, ancho_cm=ancho_max * 2.54)
        elif tipo == "imagen":
            _imagen(contenedor, bloque, imagenes, ancho_max)


def _seccion(doc, numero: str, texto: str) -> None:
    p = _parrafo(doc, sangria=1.0, francesa=0.8, despues=6)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.keep_with_next = True
    p.add_run(f"{numero}\t{texto}").bold = True


def _campo_pagina(parrafo) -> None:
    run = parrafo.add_run()
    for tipo, texto in (("begin", None), (None, "PAGE"), ("end", None)):
        if tipo:
            elemento = OxmlElement("w:fldChar")
            elemento.set(qn("w:fldCharType"), tipo)
        else:
            elemento = OxmlElement("w:instrText")
            elemento.set(qn("xml:space"), "preserve")
            elemento.text = texto
        run._r.append(elemento)


def _encabezado_y_pie(doc, papel: Alcance) -> None:
    seccion = doc.sections[0]
    encabezado = seccion.header.paragraphs[0]
    logo = Path(settings.logo_documentos) if settings.logo_documentos else None
    if logo and logo.is_file():
        encabezado.add_run().add_picture(str(logo), height=Cm(1.6))
    else:
        run = encabezado.add_run("Auditoría Interna")
        run.bold = True
        run.font.size = Pt(16)
        run.font.color.rgb = AZUL
    pie = seccion.footer.paragraphs[0]
    pie.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = pie.add_run(f"{papel.referencia} · {papel.auditoria.codigo} · Página ")
    run.font.size = Pt(8)
    _campo_pagina(pie)


def numero_papel(referencia: str) -> str:
    """AP.PT.A3 -> '3'."""
    return referencia.rsplit("A", 1)[-1]


# ---------- documento ----------
def generar_papel(papel: Alcance, fecha: str, imagenes: dict[int, Path]) -> bytes:
    doc = Document()
    seccion = doc.sections[0]
    seccion.page_width, seccion.page_height = Inches(8.5), Inches(11)  # carta, como el formato
    seccion.left_margin = seccion.right_margin = Cm(2)
    seccion.top_margin, seccion.bottom_margin = Cm(3), Cm(2.2)
    normal = doc.styles["Normal"]
    normal.font.name = FUENTE
    normal.font.size = Pt(10)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FUENTE)
    _encabezado_y_pie(doc, papel)

    _parrafo(doc, "Papeles de Trabajo", negrita=True, tamano=11, alinear=WD_ALIGN_PARAGRAPH.CENTER, despues=0)
    _parrafo(doc, f"Auditoría: {papel.auditoria.nombre}", negrita=True, tamano=11, subrayado=True,
             alinear=WD_ALIGN_PARAGRAPH.CENTER, despues=6)

    # 1. Identificación de la auditoría
    _seccion(doc, "1.", "Identificación de la auditoría")
    filas = [
        ("Nombre del papel de trabajo:", papel.nombre),
        ("Área/Proceso/Procedimiento:", papel.area_proceso),
        ("Nombre del auditor que elaboró:", "\n".join(u.nombre for u in papel.elaboradores)),
        ("Nombre del auditor que revisó:", papel.reviso.nombre if papel.reviso else ""),
        ("Fecha de la auditoría:", fecha),
        ("Referencia Papel de Trabajo:", papel.referencia),
    ]
    tabla = doc.add_table(rows=0, cols=2)
    tabla.style = "Table Grid"
    for etiqueta, valor in filas:
        celdas = tabla.add_row().cells
        _primer_parrafo(celdas[0], etiqueta, negrita=True)
        _primer_parrafo(celdas[1], valor)
    _anchos(tabla, [6.5, 11.0])

    # 2. Identificación del control
    _seccion(doc, "2.", "Identificación del control")
    tabla = doc.add_table(rows=0, cols=2)
    tabla.style = "Table Grid"
    for etiqueta, items in (("Riesgos", papel.riesgos), ("Objetivo de la Prueba Sustantiva", papel.objetivos)):
        celdas = tabla.add_row().cells
        _primer_parrafo(celdas[0], etiqueta, negrita=True)
        celdas[1].paragraphs[0].paragraph_format.space_after = Pt(0)
        _lista(celdas[1], items, "numeros", sangria=0)
        _sin_parrafo_inicial(celdas[1])
    _anchos(tabla, [6.5, 11.0])

    # 3. Definición de la Prueba
    _seccion(doc, "3.", "Definición de la Prueba")
    recuadro = doc.add_table(rows=2, cols=1)
    recuadro.style = "Table Grid"
    _anchos(recuadro, [17.5])
    _primer_parrafo(recuadro.rows[0].cells[0], "1.  Detalle de la prueba:", negrita=True)
    contenido = recuadro.rows[1].cells[0]
    contenido.paragraphs[0].paragraph_format.space_after = Pt(0)
    _bloques(contenido, papel.detalle_prueba, imagenes, ancho_max=6.4)
    _sin_parrafo_inicial(contenido)

    _parrafo(doc, despues=6)
    _parrafo(doc, "2.  Trabajo realizado:", negrita=True, despues=6)
    _parrafo(doc, "A.  Información utilizada:", negrita=True, sangria=0.6, despues=4)
    _bloques(doc, papel.informacion_utilizada, imagenes, ancho_max=6.4, sangria=0.6)
    _parrafo(doc, "B.  Trabajo realizado:", negrita=True, sangria=0.6, despues=4).paragraph_format.space_before = Pt(8)
    _bloques(doc, papel.trabajo_realizado, imagenes, ancho_max=6.4, sangria=0.6)

    p = _parrafo(doc, "Conclusiones:", negrita=True, despues=6)
    p.paragraph_format.space_before = Pt(10)
    # Cada hallazgo del papel queda numerado como en el formato: AP.PT.A1 -> 1.1, 1.2...
    for numero, hallazgo in enumerate(papel.hallazgos, start=1):
        _parrafo(doc, f"{numero_papel(papel.referencia)}.{numero} {hallazgo.titulo}", negrita=True,
                 sangria=0.6, despues=4).paragraph_format.keep_with_next = True
        for linea in hallazgo.descripcion.split("\n"):
            _parrafo(doc, linea, sangria=0.6, alinear=WD_ALIGN_PARAGRAPH.JUSTIFY)
    _bloques(doc, papel.conclusiones, imagenes, ancho_max=6.4, sangria=0.6)

    if papel.estado == "cerrado" and papel.cerrado_por:
        nota = _parrafo(doc, f"Papel de trabajo cerrado por {papel.cerrado_por.nombre} el "
                             f"{papel.cerrado_en:%d/%m/%Y}.", tamano=8)
        nota.paragraph_format.space_before = Pt(14)
        nota.runs[0].italic = True

    salida = BytesIO()
    doc.save(salida)
    return salida.getvalue()
