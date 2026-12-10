"""Adaptador de infraestructura para exportación de guías en formato PDF usando PyMuPDF."""

from __future__ import annotations

import html
import re
import tempfile
from datetime import datetime
from pathlib import Path

import fitz
import markdown_it

from modular_learning.core.domain.guia_offline import GuiaOffline
from modular_learning.core.ports.guias import ExportadorPdfPort

_DIR_FUENTES = Path(__file__).parent / "fuentes"

_MESES_LARGOS = (
    "",
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)
_MESES_CORTOS = (
    "",
    "ene",
    "feb",
    "mar",
    "abr",
    "may",
    "jun",
    "jul",
    "ago",
    "sep",
    "oct",
    "nov",
    "dic",
)
_NOMBRES_EXTENSION = {
    "sintesis": "síntesis",
    "estandar": "estándar",
    "profunda": "profunda",
    "completa": "completa",
}


def _parsear_fecha_iso(valor: str) -> datetime | None:
    limpio = (valor or "").strip()
    if not limpio:
        return None
    for candidato in (limpio, limpio[:10]):
        try:
            return datetime.fromisoformat(candidato.replace("Z", "+00:00"))
        except ValueError:
            continue
    for fmt in ("%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(limpio[:10], fmt)
        except ValueError:
            continue
    return None


def _fecha_larga(valor: str) -> str:
    f = _parsear_fecha_iso(valor)
    if not f:
        return ""
    return f"{f.day} de {_MESES_LARGOS[f.month]} de {f.year}"


def _fecha_corta(valor: str) -> str:
    f = _parsear_fecha_iso(valor)
    if not f:
        return (valor or "").strip()
    return f"{f.day} {_MESES_CORTOS[f.month]}"


_SIMBOLOS_LATEX: tuple[tuple[str, str], ...] = (
    (r"\leq", "≤"),
    (r"\le", "≤"),
    (r"\geq", "≥"),
    (r"\ge", "≥"),
    (r"\neq", "≠"),
    (r"\ne", "≠"),
    (r"\approx", "≈"),
    (r"\equiv", "≡"),
    (r"\times", "×"),
    (r"\cdot", "·"),
    (r"\div", "÷"),
    (r"\pm", "±"),
    (r"\mp", "∓"),
    (r"\infty", "∞"),
    (r"\rightarrow", "→"),
    (r"\to", "→"),
    (r"\leftarrow", "←"),
    (r"\leftrightarrow", "↔"),
    (r"\Rightarrow", "⇒"),
    (r"\Leftrightarrow", "⇔"),
    (r"\sum", "∑"),
    (r"\prod", "∏"),
    (r"\int", "∫"),
    (r"\partial", "∂"),
    (r"\in", "∈"),
    (r"\notin", "∉"),
    (r"\subset", "⊂"),
    (r"\subseteq", "⊆"),
    (r"\cup", "∪"),
    (r"\cap", "∩"),
    (r"\forall", "∀"),
    (r"\exists", "∃"),
    (r"\alpha", "α"),
    (r"\beta", "β"),
    (r"\gamma", "γ"),
    (r"\delta", "δ"),
    (r"\Delta", "Δ"),
    (r"\epsilon", "ε"),
    (r"\theta", "θ"),
    (r"\Theta", "Θ"),
    (r"\lambda", "λ"),
    (r"\mu", "μ"),
    (r"\pi", "π"),
    (r"\sigma", "σ"),
    (r"\Sigma", "Σ"),
    (r"\omega", "ω"),
    (r"\Omega", "Ω"),
)

_RE_DUDA_HABITUAL = re.compile(
    r"^(?P<margen>[ \t]*)(?:\*{1,2}|_)?\(?(?P<texto>Duda habitual\b[^\n]*?)\)?(?:\*{1,2}|_)?[ \t]*$",
    re.MULTILINE | re.IGNORECASE,
)
_RE_MATH_BLOQUE = re.compile(r"\$\$([\s\S]+?)\$\$")
_RE_MATH_LINEA = re.compile(r"(?<!\$)\$(?!\$)([^$\n]+?)(?<!\$)\$(?!\$)")


def _normalizar_dudas_habituales(md_texto: str) -> str:
    """Convierte párrafos de «Duda habitual» sin `>` en citas Markdown para unificar su estilo."""

    def _reemplazar(m: re.Match[str]) -> str:
        linea = m.group(0).lstrip()
        if linea.startswith(">"):
            return m.group(0)
        texto = m.group("texto").strip().strip("*_").strip()
        if texto.endswith(")") and "(" not in texto:
            texto = texto[:-1].rstrip()
        return f"> {texto}"

    return _RE_DUDA_HABITUAL.sub(_reemplazar, md_texto)


def _latex_a_html(expr: str) -> str:
    """Convierte expresiones LaTeX habituales en HTML tipográfico limpio para PyMuPDF."""
    s = html.escape(expr.strip())
    s = re.sub(r"\\text\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\mathrm\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\mathbf\{([^}]*)\}", r"<strong>\1</strong>", s)
    s = re.sub(r"\\sqrt\{([^}]*)\}", r"√(\1)", s)
    # Fracciones simples \frac{a}{b}
    for _ in range(3):
        nuevo = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1) / (\2)", s)
        if nuevo == s:
            break
        s = nuevo
    for cmd, sim in _SIMBOLOS_LATEX:
        s = re.sub(re.escape(cmd) + r"(?![A-Za-z])", sim, s)
    s = re.sub(r"_\{([^}]+)\}", r"<sub>\1</sub>", s)
    s = re.sub(r"_([A-Za-z0-9])", r"<sub>\1</sub>", s)
    s = re.sub(r"\^\{([^}]+)\}", r"<sup>\1</sup>", s)
    s = re.sub(r"\^([A-Za-z0-9])", r"<sup>\1</sup>", s)
    s = s.replace(r"\{", "{").replace(r"\}", "}").replace(r"\%", "%")
    s = s.replace(" - ", " − ")
    return s


def _renderizar_formulas_en_html(contenido_html: str) -> str:
    """Reemplaza bloques `$$...$$` y fórmulas `$...$` respetando bloques `<pre>` y `<code>`."""
    partes = re.split(r"(<pre[\s\S]*?</pre>|<code[\s\S]*?</code>)", contenido_html)
    salida: list[str] = []
    for idx, parte in enumerate(partes):
        if idx % 2 == 1:
            salida.append(parte)
            continue
        p = _RE_MATH_BLOQUE.sub(
            lambda m: f'<div class="formula-bloque">{_latex_a_html(m.group(1))}</div>',
            parte,
        )
        p = _RE_MATH_LINEA.sub(
            lambda m: f'<span class="formula-linea">{_latex_a_html(m.group(1))}</span>',
            p,
        )
        salida.append(p)
    return "".join(salida)


def _css_fuentes() -> tuple[str, fitz.Archive | None]:
    if not _DIR_FUENTES.is_dir():
        return "", None
    reglas = """
      @font-face {
        font-family: IBMPlexSans;
        src: url(ibm-plex-sans-regular.ttf);
        font-weight: 400;
        font-style: normal;
      }
      @font-face {
        font-family: IBMPlexSans;
        src: url(ibm-plex-sans-semibold.ttf);
        font-weight: 700;
        font-style: normal;
      }
      @font-face {
        font-family: IBMPlexSans;
        src: url(ibm-plex-sans-italic.ttf);
        font-weight: 400;
        font-style: italic;
      }
      @font-face {
        font-family: IBMPlexMono;
        src: url(ibm-plex-mono-regular.ttf);
        font-weight: 400;
        font-style: normal;
      }
      @font-face {
        font-family: EditorialSerif;
        src: url(lora-semibold.ttf);
        font-weight: 700;
        font-style: normal;
      }
      @font-face {
        font-family: EditorialSerif;
        src: url(lora-italic.ttf);
        font-weight: 400;
        font-style: italic;
      }
    """
    return reglas, fitz.Archive(str(_DIR_FUENTES))


class ExportadorPdfPyMuPDF(ExportadorPdfPort):
    """Genera documentos PDF en formato A4 con la tipografía y estilo editorial de Modular Learning."""

    def __init__(self) -> None:
        self._md = markdown_it.MarkdownIt().enable("table")

    def exportar_guia(self, guia: GuiaOffline) -> bytes:
        page_rect = fitz.Rect(0, 0, 595, 842)  # A4 (210 x 297 mm)
        content_rect = fitz.Rect(44, 48, 551, 780)  # ~15.5 mm lateral, 17 mm sup, 22 mm inf

        creada_txt = _fecha_larga(guia.creada)
        ext_txt = _NOMBRES_EXTENSION.get(guia.extension, guia.extension)
        etiqueta_clases = "1 clase" if len(guia.clases) == 1 else f"{len(guia.clases)} clases"
        subtitulo_partes = [etiqueta_clases, f"versión {ext_txt}"]
        if creada_txt:
            subtitulo_partes.append(creada_txt)
        subtitulo = " · ".join(subtitulo_partes)

        reglas_fuentes, archivo_fuentes = _css_fuentes()
        css = (
            reglas_fuentes
            + """
            body {
              margin: 0;
              font-family: IBMPlexSans, sans-serif;
              font-size: 14pt;
              line-height: 1.62;
              color: #2d2a25;
            }
            .kicker {
              font-family: IBMPlexMono, monospace;
              font-size: 12pt;
              color: #756d5e;
              margin: 0 0 22px 0;
            }
            .titulo-portada {
              font-family: EditorialSerif, serif;
              font-size: 34pt;
              line-height: 1.15;
              color: #151412;
              margin: 0 0 12px 0;
              font-weight: 700;
            }
            .subtitulo {
              font-size: 14pt;
              color: #5a5347;
              margin: 0 0 30px 0;
            }
            .divisor {
              border-top: 1px solid #ddd6c6;
              margin: 0;
              padding-top: 22px;
            }
            table.indice {
              width: 100%;
              border-collapse: collapse;
              margin: 0 0 34px 0;
            }
            table.indice td {
              border: none;
              padding: 6px 4px;
              vertical-align: top;
              font-size: 13.5pt;
              line-height: 1.45;
            }
            table.indice td.num {
              width: 32px;
              color: #756d5e;
              font-family: IBMPlexMono, monospace;
            }
            table.indice td.tema {
              color: #1f1d1a;
            }
            table.indice td.fecha {
              width: 82px;
              text-align: right;
              color: #756d5e;
              font-family: IBMPlexMono, monospace;
              font-size: 11.5pt;
              white-space: nowrap;
            }
            .como-titulo {
              font-family: EditorialSerif, serif;
              font-style: italic;
              font-size: 14pt;
              color: #756d5e;
              margin: 20px 0 10px 0;
            }
            ol.como-lista {
              margin: 0;
              padding-left: 22px;
              color: #433e35;
              font-size: 13pt;
              line-height: 1.55;
            }
            ol.como-lista li { margin-bottom: 6px; }
            .salto-pagina { page-break-before: always; }
            .fecha-clase {
              font-family: IBMPlexMono, monospace;
              font-size: 12pt;
              color: #756d5e;
              margin: 0 0 10px 0;
              page-break-after: avoid;
            }
            h1 {
              font-family: EditorialSerif, serif;
              font-size: 25.5pt;
              line-height: 1.2;
              color: #151412;
              margin: 0 0 22px 0;
              font-weight: 700;
              page-break-after: avoid;
            }
            h2 {
              font-family: EditorialSerif, serif;
              font-size: 19pt;
              line-height: 1.3;
              color: #151412;
              margin: 26px 0 12px 0;
              font-weight: 700;
              page-break-after: avoid;
            }
            h3 {
              font-family: EditorialSerif, serif;
              font-size: 15.5pt;
              line-height: 1.35;
              color: #1f1d1a;
              margin: 18px 0 10px 0;
              font-weight: 700;
              page-break-after: avoid;
            }
            p { margin: 0 0 13px 0; }
            strong, b { font-weight: 700; color: #151412; }
            em, i { font-style: italic; }
            ul, ol { margin: 0 0 14px 0; padding-left: 24px; }
            li { margin-bottom: 6px; }
            table { border-collapse: collapse; margin: 16px 0; width: 100%; page-break-inside: avoid; }
            th {
              background-color: #ece7db;
              font-weight: 700;
              text-align: left;
              color: #151412;
            }
            th, td {
              border: 1px solid #ddd6c6;
              padding: 7px 10px;
              font-size: 12pt;
              line-height: 1.45;
            }
            blockquote {
              margin: 16px 0;
              padding: 3px 0 3px 16px;
              border-left: 4px solid #e2b63b;
              color: #5a5347;
              font-style: italic;
              page-break-inside: avoid;
            }
            pre {
              background-color: #f5f2ea;
              border: 1px solid #ddd6c6;
              padding: 12px 14px;
              margin: 14px 0;
              font-family: IBMPlexMono, monospace;
              font-size: 11pt;
              line-height: 1.5;
              white-space: pre-wrap;
              color: #1f1d1a;
              page-break-inside: avoid;
            }
            code {
              font-family: IBMPlexMono, monospace;
              font-size: 12pt;
              background-color: #ece7db;
              border: 1px solid #ddd6c6;
              padding: 1px 5px;
              color: #1f1d1a;
            }
            pre code {
              border: none;
              padding: 0;
              background: transparent;
            }
            .formula-bloque {
              font-family: EditorialSerif, serif;
              font-style: italic;
              font-size: 15pt;
              text-align: center;
              color: #151412;
              margin: 16px 0;
              padding: 10px 14px;
              background-color: #f5f2ea;
              border: 1px solid #ddd6c6;
              page-break-inside: avoid;
            }
            .formula-linea {
              font-family: EditorialSerif, serif;
              font-style: italic;
              color: #151412;
            }
            """
        )

        html_partes = [
            f"""
            <div>
              <p class="kicker">Modular Learning · guía offline</p>
              <div class="titulo-portada">{html.escape(guia.materia)}</div>
              <p class="subtitulo">{html.escape(subtitulo)}</p>
              <div class="divisor">
                <table class="indice">
            """,
        ]

        for idx, c in enumerate(guia.clases, start=1):
            fecha_str = _fecha_corta(c.fecha)
            html_partes.append(
                "<tr>"
                f'<td class="num">{idx}</td>'
                f'<td class="tema">{html.escape(c.tema)}</td>'
                f'<td class="fecha">{html.escape(fecha_str)}</td>'
                "</tr>"
            )

        html_partes.append(
            """
                </table>
                <p class="como-titulo">Cómo usarla</p>
                <ol class="como-lista">
                  <li>Lee cada clase en orden y responde su autoevaluación sin mirar las respuestas.</li>
                  <li>Apunta en el teléfono lo que no te quede claro.</li>
                  <li>Comprueba tus respuestas al final del documento.</li>
                  <li>Al volver, abre Modular Learning y confirma qué clases entendiste.</li>
                </ol>
              </div>
            </div>
            """
        )

        total_clases = len(guia.clases)
        for idx, c in enumerate(guia.clases, start=1):
            fecha_str = _fecha_corta(c.fecha)
            cabecera_clase = (
                f"Clase {idx} de {total_clases} · {fecha_str}"
                if fecha_str
                else f"Clase {idx} de {total_clases}"
            )
            cuerpo_html = _renderizar_formulas_en_html(
                self._md.render(
                    _normalizar_dudas_habituales(c.contenido or "*(Contenido en desarrollo)*")
                )
            )
            html_partes.append(
                f"""
                <div class="salto-pagina">
                  <p class="fecha-clase">{html.escape(cabecera_clase)}</p>
                  <h1>{html.escape(c.tema)}</h1>
                  {cuerpo_html}
                </div>
                """
            )

        clases_con_respuestas = [
            (idx, c) for idx, c in enumerate(guia.clases, start=1) if c.respuestas
        ]
        if clases_con_respuestas:
            html_partes.append(
                """
                <div class="salto-pagina">
                  <h1>Respuestas</h1>
                """
            )
            for idx, c in clases_con_respuestas:
                resp_html = _renderizar_formulas_en_html(
                    self._md.render(_normalizar_dudas_habituales(c.respuestas))
                )
                html_partes.append(
                    f"""
                    <h2>{idx}. {html.escape(c.tema)}</h2>
                    {resp_html}
                    """
                )
            html_partes.append("</div>")

        html_final = "".join(html_partes)

        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp_path = Path(tmp.name)

        try:
            writer = fitz.DocumentWriter(str(tmp_path))
            story = fitz.Story(html=html_final, user_css=css, archive=archivo_fuentes)
            while True:
                device = writer.begin_page(page_rect)
                more, _ = story.place(content_rect)
                story.draw(device)
                writer.end_page()
                if not more:
                    break
            writer.close()
            del writer
            return tmp_path.read_bytes()
        finally:
            if tmp_path.exists():
                tmp_path.unlink()


__all__ = ["ExportadorPdfPyMuPDF"]
