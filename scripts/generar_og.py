"""Genera la tarjeta social Open Graph (1200x630) de Modular Learning.

Uso:
    python scripts/generar_og.py

Combina el isotipo `frontend/public/favicon.svg`, las fuentes editoriales del proyecto
(Lora + IBM Plex Sans) y una captura limpia de la aplicación en
`frontend/public/portada/og-social.png`.
"""

from __future__ import annotations

import io
from pathlib import Path

import fitz
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
FUENTES_DIR = (
    RAIZ / "backend" / "src" / "modular_learning" / "infrastructure" / "pdf" / "fuentes"
)
FAVICON_SVG = RAIZ / "frontend" / "public" / "favicon.svg"
CAPTURA_APP = RAIZ / "frontend" / "public" / "portada" / "estudiar-claro.png"
SALIDA_OG = RAIZ / "frontend" / "public" / "portada" / "og-social.png"

ANCHO = 1200
ALTO = 630


def _render_svg(ruta: Path, tamano: int) -> Image.Image:
    doc = fitz.open(str(ruta))
    rect = doc[0].rect
    escala = tamano / max(rect.width, rect.height, 1.0)
    pix = doc[0].get_pixmap(matrix=fitz.Matrix(escala, escala), alpha=True)
    img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGBA")
    doc.close()
    return img


def _crear_fondo() -> Image.Image:
    fondo = Image.new("RGBA", (ANCHO, ALTO), (22, 59, 41, 255))
    draw = ImageDraw.Draw(fondo)

    # Degradado vertical sutil verde bosque editorial
    for y in range(ALTO):
        t = y / max(ALTO - 1, 1)
        r = int(34 * (1 - t) + 19 * t)
        g = int(86 * (1 - t) + 51 * t)
        b = int(60 * (1 - t) + 36 * t)
        draw.line([(0, y), (ANCHO, y)], fill=(r, g, b, 255))

    # Halo cálido sutil detrás de la vista previa (derecha)
    halo = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse((580, -120, 1320, 620), fill=(242, 213, 74, 34))
    hd.ellipse((-140, 360, 420, 820), fill=(72, 165, 118, 38))
    halo = halo.filter(ImageFilter.GaussianBlur(radius=95))
    fondo = Image.alpha_composite(fondo, halo)

    # Cuadrícula muy discreta estilo cuaderno
    rejilla = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rejilla)
    paso = 36
    for x in range(0, ANCHO, paso):
        rd.line([(x, 0), (x, ALTO)], fill=(253, 252, 248, 9), width=1)
    for y in range(0, ALTO, paso):
        rd.line([(0, y), (ANCHO, y)], fill=(253, 252, 248, 9), width=1)
    fondo = Image.alpha_composite(fondo, rejilla)
    return fondo


def _mascara_redondeada(ancho: int, alto: int, radio: int) -> Image.Image:
    mascara = Image.new("L", (ancho, alto), 0)
    ImageDraw.Draw(mascara).rounded_rectangle(
        (0, 0, ancho, alto), radius=radio, fill=255
    )
    return mascara


def generar_tarjeta_og(destino: Path = SALIDA_OG) -> Path:
    lienzo = _crear_fondo()
    draw = ImageDraw.Draw(lienzo)

    f_marca = ImageFont.truetype(str(FUENTES_DIR / "ibm-plex-sans-semibold.ttf"), 27)
    f_eyebrow = ImageFont.truetype(str(FUENTES_DIR / "ibm-plex-sans-regular.ttf"), 16)
    f_titulo = ImageFont.truetype(str(FUENTES_DIR / "lora-semibold.ttf"), 54)
    f_sub = ImageFont.truetype(str(FUENTES_DIR / "ibm-plex-sans-regular.ttf"), 21)
    f_pill = ImageFont.truetype(str(FUENTES_DIR / "ibm-plex-sans-semibold.ttf"), 16)
    f_url = ImageFont.truetype(str(FUENTES_DIR / "ibm-plex-mono-regular.ttf"), 13)

    crema = (253, 252, 248, 255)
    crema_suave = (214, 232, 222, 255)
    amarillo = (242, 213, 74, 255)

    # 1. Bloque de marca (arriba izquierda)
    logo = _render_svg(FAVICON_SVG, 58)
    lienzo.alpha_composite(logo, (64, 58))
    draw.text((138, 60), "Modular Learning", font=f_marca, fill=crema)
    draw.text(
        (138, 94),
        "Cuaderno de estudio con IA · Software libre",
        font=f_eyebrow,
        fill=crema_suave,
    )

    # 2. Titular principal con resaltador amarillo en «clases»
    y_t1 = 178
    y_t2 = 244
    draw.text((64, y_t1), "Tu semestre", font=f_titulo, fill=crema)

    prefijo = "dividido en "
    palabra = "clases"
    draw.text((64, y_t2), prefijo, font=f_titulo, fill=crema)
    ancho_pref = draw.textlength(prefijo, font=f_titulo)
    ancho_pal = draw.textlength(palabra, font=f_titulo)
    x_pal = 64 + ancho_pref

    # Trazo resaltador amarillo limpio bajo la palabra «clases»
    draw.rounded_rectangle(
        (x_pal - 4, y_t2 + 57, x_pal + ancho_pal + 6, y_t2 + 67),
        radius=5,
        fill=amarillo,
    )
    draw.text((x_pal, y_t2), palabra, font=f_titulo, fill=crema)

    # 3. Subtítulo claro
    draw.text(
        (64, 342),
        "Convierte tu sílabo en un plan clase por clase:",
        font=f_sub,
        fill=crema_suave,
    )
    draw.text(
        (64, 374),
        "tutoría guiada, cuestionarios, repaso y guías PDF.",
        font=f_sub,
        fill=crema_suave,
    )

    # 4. Pilares en píldoras (abajo izquierda) usando overlay RGBA para transparencia real
    pilares = ["Tutoría IA", "Repaso SM-2", "Guías PDF"]
    overlay_pills = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    pd = ImageDraw.Draw(overlay_pills)
    x_pill = 64
    y_pill = 468
    for texto in pilares:
        tw = pd.textlength(texto, font=f_pill)
        pw = int(tw + 44)
        ph = 40
        pd.rounded_rectangle(
            (x_pill, y_pill, x_pill + pw, y_pill + ph),
            radius=20,
            fill=(14, 41, 28, 175),
            outline=(253, 252, 248, 85),
            width=1,
        )
        pd.ellipse((x_pill + 15, y_pill + 16, x_pill + 23, y_pill + 24), fill=amarillo)
        pd.text((x_pill + 31, y_pill + 10), texto, font=f_pill, fill=crema)
        x_pill += pw + 12
    lienzo = Image.alpha_composite(lienzo, overlay_pills)
    draw = ImageDraw.Draw(lienzo)

    # Pie sutil izquierda
    draw.text(
        (64, 548),
        "Web · App Desktop Windows · CLI",
        font=f_eyebrow,
        fill=(186, 212, 198, 235),
    )

    # 5. Tarjeta enmarcada de la aplicación (derecha)
    marco_x, marco_y = 636, 72
    marco_w, marco_h = 516, 486
    barra_h = 34

    # Sombra suave
    sombra = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sombra)
    sd.rounded_rectangle(
        (marco_x + 4, marco_y + 16, marco_x + marco_w + 4, marco_y + marco_h + 16),
        radius=18,
        fill=(8, 24, 16, 150),
    )
    sombra = sombra.filter(ImageFilter.GaussianBlur(radius=20))
    lienzo = Image.alpha_composite(lienzo, sombra)
    draw = ImageDraw.Draw(lienzo)

    # Contenedor ventana
    ventana = Image.new("RGBA", (marco_w, marco_h), (250, 250, 248, 255))
    vd = ImageDraw.Draw(ventana)
    vd.rectangle((0, 0, marco_w, barra_h), fill=(241, 245, 243, 255))
    vd.line([(0, barra_h), (marco_w, barra_h)], fill=(220, 228, 224, 255), width=1)
    # 3 puntos de ventana
    for idx, color_dot in enumerate(
        [(226, 114, 102, 255), (235, 192, 82, 255), (97, 179, 126, 255)]
    ):
        cx = 16 + idx * 14
        vd.ellipse((cx, 12, cx + 9, 21), fill=color_dot)
    vd.rounded_rectangle((78, 7, marco_w - 20, 27), radius=6, fill=(255, 255, 255, 255))
    vd.text(
        (92, 10), "modular-learning · estudiar", font=f_url, fill=(92, 110, 101, 255)
    )

    # Captura de pantalla real recortada con buena legibilidad
    if CAPTURA_APP.is_file():
        captura = Image.open(CAPTURA_APP).convert("RGBA")
        # Recortar la zona principal (evitar bordes sobrantes y mantener relación de aspecto)
        cw, ch = captura.size
        objetivo_w = marco_w
        objetivo_h = marco_h - barra_h
        ratio_obj = objetivo_w / objetivo_h
        # Tomar bloque superior-izquierdo enfocado en el contenido de estudio
        recorte_h = min(ch, int(cw / ratio_obj))
        recorte_w = min(cw, int(recorte_h * ratio_obj))
        captura_crop = captura.crop((0, 0, recorte_w, recorte_h)).resize(
            (objetivo_w, objetivo_h), Image.Resampling.LANCZOS
        )
        ventana.alpha_composite(captura_crop, (0, barra_h))

    # Aplicar máscara redondeada y pegar en lienzo
    mascara = _mascara_redondeada(marco_w, marco_h, 16)
    lienzo.paste(ventana, (marco_x, marco_y), mascara)

    # Borde limpio alrededor de la ventana
    draw.rounded_rectangle(
        (marco_x, marco_y, marco_x + marco_w, marco_y + marco_h),
        radius=16,
        outline=(253, 252, 248, 90),
        width=2,
    )

    # Línea de acento amarilla en el borde inferior del lienzo
    draw.rectangle((0, ALTO - 6, ANCHO, ALTO), fill=amarillo)

    destino.parent.mkdir(parents=True, exist_ok=True)
    lienzo.convert("RGB").save(destino, format="PNG", optimize=True)
    return destino


if __name__ == "__main__":
    ruta = generar_tarjeta_og()
    print(f"Tarjeta OG generada en: {ruta}")
