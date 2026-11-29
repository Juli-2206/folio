"""Imágenes para los documentos (informe y presentaciones) con el estilo de los formatos originales.

En la aplicación el cronograma y el equipo se muestran con un diseño moderno;
en los documentos se conservan las piezas gráficas del formato institucional:
cuatro fases en color con flechas y fichas de equipo con foto y nombre.
"""
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

FUENTES = Path(__file__).parent / "static" / "fonts"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
COLORES = {"planeacion": "#0B7BC0", "ejecucion": "#F05A28", "reporte": "#6AA84F", "seguimiento": "#FFD966"}


def _fuente(tamano: int, negrita: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FUENTES / ("Inter-Bold.otf" if negrita else "Inter-Regular.otf")), tamano)


def texto_fechas(inicio, fin) -> str:
    if inicio is None or fin is None:
        return "De acuerdo con las fechas de los planes de acción definidos."
    if inicio.year == fin.year and inicio.month == fin.month:
        return f"{inicio.day} al {fin.day} de {MESES[fin.month - 1]} {fin.year}."
    if inicio.year == fin.year:
        return f"{inicio.day} de {MESES[inicio.month - 1]} al {fin.day} de {MESES[fin.month - 1]} de {fin.year}."
    return f"{inicio.day} de {MESES[inicio.month - 1]} de {inicio.year} al {fin.day} de {MESES[fin.month - 1]} de {fin.year}."


def _envolver(draw: ImageDraw.ImageDraw, texto: str, fuente, ancho: int) -> list[str]:
    lineas, actual = [], ""
    for palabra in texto.split():
        prueba = f"{actual} {palabra}".strip()
        if draw.textlength(prueba, font=fuente) <= ancho:
            actual = prueba
        else:
            lineas.append(actual)
            actual = palabra
    return lineas + [actual] if actual else lineas


def _centrado(draw, cx: int, y: int, texto: str, fuente, color="#000000", ancho=260, interlineado=1.25) -> int:
    for linea in _envolver(draw, texto, fuente, ancho):
        w = draw.textlength(linea, font=fuente)
        draw.text((cx - w / 2, y), linea, font=fuente, fill=color)
        y += int(fuente.size * interlineado)
    return y


def _icono(draw, tipo: str, cx: int, cy: int, color="#FFFFFF") -> None:
    a = 6
    if tipo == "planeacion":  # plano con lápiz
        draw.rounded_rectangle((cx - 42, cy - 34, cx + 42, cy + 34), radius=6, outline=color, width=a)
        draw.line((cx - 22, cy - 34, cx - 22, cy + 34), fill=color, width=a)
        draw.line((cx - 22, cy, cx + 20, cy), fill=color, width=a)
        draw.line((cx + 10, cy - 30, cx + 44, cy - 64), fill=color, width=a + 2)
    elif tipo == "ejecucion":  # lupa con pulso
        draw.ellipse((cx - 40, cy - 40, cx + 24, cy + 24), outline=color, width=a)
        draw.line((cx + 18, cy + 18, cx + 46, cy + 46), fill=color, width=a + 4)
        draw.line([(cx - 30, cy - 8), (cx - 16, cy - 8), (cx - 10, cy - 24), (cx - 2, cy + 10),
                   (cx + 4, cy - 8), (cx + 14, cy - 8)], fill=color, width=4)
    elif tipo == "reporte":  # tablero de presentación
        draw.rectangle((cx - 48, cy - 40, cx + 48, cy + 24), outline=color, width=a)
        draw.line((cx, cy + 24, cx, cy + 48), fill=color, width=a)
        draw.line((cx - 26, cy + 48, cx - 8, cy + 24), fill=color, width=a)
        draw.line((cx + 26, cy + 48, cx + 8, cy + 24), fill=color, width=a)
        for x in (cx - 24, cx, cx + 24):
            draw.rectangle((x - 7, cy - 4, x + 7, cy + 8), fill=color)
        draw.rectangle((cx - 7, cy - 28, cx + 7, cy - 16), fill=color)
        draw.line((cx, cy - 16, cx, cy - 4), fill=color, width=3)
        draw.line((cx - 24, cy - 10, cx + 24, cy - 10), fill=color, width=3)
    else:  # lista de chequeo
        draw.rectangle((cx - 36, cy - 46, cx + 36, cy + 46), outline=color, width=a)
        for i, y in enumerate((cy - 24, cy, cy + 24)):
            draw.line([(cx - 24, y), (cx - 18, y + 6), (cx - 8, y - 6)], fill=color, width=4)
            draw.line((cx, y, cx + 24, y), fill=color, width=4)


def cronograma_png(fases) -> bytes:
    """fases: objetos con tipo, nombre, inicio, fin (en orden)."""
    ancho_tarjeta, alto, separacion, margen = 300, 520, 90, 50
    ancho = margen * 2 + len(fases) * ancho_tarjeta + len(fases) * separacion  # incluye la flecha final
    imagen = Image.new("RGB", (ancho * 2, (alto + 80) * 2), "#FFFFFF")  # 2x para nitidez
    d = ImageDraw.Draw(imagen)
    f_titulo, f_texto = _fuente(52, True), _fuente(42)
    for i, fase in enumerate(fases):
        color = COLORES.get(fase.tipo, "#999999")
        x0 = (margen + i * (ancho_tarjeta + separacion)) * 2
        y0 = 60 * 2
        w, h = ancho_tarjeta * 2, alto * 2
        # anillo exterior y cápsula interior
        d.rounded_rectangle((x0 - 24, y0 - 24, x0 + w + 24, y0 + h + 24), radius=w // 2 + 24, outline=color, width=10)
        d.rectangle((x0 + w - 10, y0 + h * 0.38, x0 + w + 40, y0 + h * 0.62), fill="#FFFFFF")  # corte del anillo
        d.ellipse((x0 + w + 2, y0 + h * 0.22 - 22, x0 + w + 46, y0 + h * 0.22 + 22), fill=color)
        d.rounded_rectangle((x0 + 12, y0 + 12, x0 + w - 12, y0 + h - 12), radius=w // 2 - 12, fill=color)
        # flecha hacia la siguiente fase
        cy = int(y0 + h * 0.5)
        flecha_x = x0 + w + 40
        d.line((flecha_x, cy, flecha_x + 110, cy), fill=color, width=10)
        d.line([(flecha_x + 80, cy - 34), (flecha_x + 112, cy), (flecha_x + 80, cy + 34)], fill=color, width=10)
        cx = x0 + w // 2
        # El ícono se dibuja a escala 1 y se amplía para que quede nítido y proporcionado
        lienzo = Image.new("RGBA", (140, 140), (0, 0, 0, 0))
        _icono(ImageDraw.Draw(lienzo), fase.tipo, 70, 70, "#FFFFFF")
        lienzo = lienzo.resize((308, 308), Image.Resampling.LANCZOS)
        imagen.paste(lienzo, (cx - 154, int(y0 + h * 0.22) - 154), lienzo)
        texto = "#000000"
        y = _centrado(d, cx, int(y0 + h * 0.43), fase.nombre, f_titulo, texto, w - 80)
        _centrado(d, cx, y + 50, texto_fechas(fase.inicio, fase.fin), f_texto, texto, w - 110)
    salida = BytesIO()
    imagen.save(salida, "PNG", optimize=True)
    return salida.getvalue()


def _iniciales(nombre: str) -> str:
    partes = [p for p in nombre.split() if p]
    return "".join(p[0] for p in partes[:2]).upper() or "?"


def equipo_png(miembros) -> bytes:
    """miembros: lista de (nombre, cargo, ruta_foto | None)."""
    ancho_ficha, alto_ficha, sep, margen = 420, 560, 120, 40
    por_fila = min(3, max(1, len(miembros)))
    filas = (len(miembros) + por_fila - 1) // por_fila
    ancho = margen * 2 + por_fila * ancho_ficha + (por_fila - 1) * sep
    alto = margen * 2 + filas * alto_ficha + (filas - 1) * 60
    esc = 2
    imagen = Image.new("RGB", (ancho * esc, alto * esc), "#FFFFFF")
    d = ImageDraw.Draw(imagen)
    f_cargo, f_nombre, f_ini = _fuente(36), _fuente(36, True), _fuente(120, True)
    for i, (nombre, cargo, ruta) in enumerate(miembros):
        fila, col = divmod(i, por_fila)
        x0 = (margen + col * (ancho_ficha + sep)) * esc
        y0 = (margen + fila * (alto_ficha + 60)) * esc
        w, h = ancho_ficha * esc, alto_ficha * esc
        d.rectangle((x0, y0, x0 + w, y0 + h), outline="#8EA9DB", width=3)
        # marco de la foto
        fx0, fy0, fx1, fy1 = x0 + 70, y0 + 20, x0 + w - 70, y0 + int(h * 0.66)
        d.rectangle((fx0, fy0, fx1, fy1), fill="#C5CBE8")
        px0, py0, px1, py1 = fx0 + 26, fy0 + 26, fx1 - 26, fy1 - 26
        if ruta and Path(ruta).is_file():
            foto = ImageOps.fit(Image.open(ruta).convert("RGB"), (px1 - px0, py1 - py0))
            imagen.paste(foto, (px0, py0))
        else:
            d.rectangle((px0, py0, px1, py1), fill="#E8EEF6")
            ini = _iniciales(nombre)
            tw = d.textlength(ini, font=f_ini)
            d.text(((px0 + px1) / 2 - tw / 2, (py0 + py1) / 2 - 80), ini, font=f_ini, fill="#1F3A5F")
        _centrado(d, x0 + w // 2, fy1 + 40, cargo or "", f_cargo, "#000000", w - 80, 1.2)
        # barra del nombre
        bx0, by0, bx1, by1 = x0 + 70, y0 + h - 140, x0 + w - 70, y0 + h - 30
        d.rectangle((bx0, by0, bx1, by1), fill="#4472C4")
        lineas = _envolver(d, nombre, f_nombre, bx1 - bx0 - 40)[:2]
        y = (by0 + by1) / 2 - len(lineas) * f_nombre.size * 0.6
        for linea in lineas:
            tw = d.textlength(linea, font=f_nombre)
            d.text(((bx0 + bx1) / 2 - tw / 2, y), linea, font=f_nombre, fill="#FFFFFF")
            y += f_nombre.size * 1.2
    salida = BytesIO()
    imagen.save(salida, "PNG", optimize=True)
    return salida.getvalue()
