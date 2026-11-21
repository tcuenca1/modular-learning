"""
Del documento a la nota: cómo se envía cada tipo de archivo a la IA (PDF, `.docx` con sus tablas
e imágenes, `.pptx`, texto) para que `IngestaService` genere el contenido.
"""

from __future__ import annotations

import mimetypes
import os
import re

from modular_learning.core.ports.conversor_pdf import ConversorPdfPort
from modular_learning.core.ports.documentos import LectorDocumentosPort
from modular_learning.core.ports.llm import LLMNoDisponible, LLMPort

# Imágenes de un .docx que se describen con la IA (cada una es una consulta)
MAXIMO_IMAGENES_DOCX = 6
PROMPT_FIGURA = (
    "Esta imagen forma parte de un material de clase. Descríbela en español en un máximo de "
    "cuatro frases para alguien que no puede verla: qué muestra (diagrama, gráfica, captura, "
    "fórmula, fotografía), sus elementos y relaciones, y transcribe el texto o los valores que "
    "contenga. No añadas información que no esté en la imagen."
)


def _desde_docx(
    llm: LLMPort,
    lector_docs: LectorDocumentosPort,
    conversor_pdf: ConversorPdfPort | None,
    ruta: str,
    prompt: str,
) -> tuple[str, str | None]:
    """
    Un .docx con su texto, sus tablas y sus imágenes. Si hay conversor a PDF se envía el
    PDF (el modelo ve la página tal cual). Si no, el texto con las tablas y, aparte, una
    descripción de cada imagen hecha por el modelo.
    """
    pdf_temporal = conversor_pdf.convertir_a_pdf(ruta) if conversor_pdf else None
    if pdf_temporal:
        try:
            contenido = llm.generar_texto_con_archivo(
                {"mime_type": "application/pdf", "path": pdf_temporal}, prompt
            )
            return contenido, None
        finally:
            if conversor_pdf:
                conversor_pdf.borrar_temporal(pdf_temporal)

    texto = lector_docs.extraer_texto(ruta)
    imagenes = lector_docs.extraer_imagenes(ruta)
    figuras: list[str] = []
    for numero, imagen in enumerate(imagenes[:MAXIMO_IMAGENES_DOCX], start=1):
        try:
            descripcion = llm.generar_texto_con_archivo(imagen, PROMPT_FIGURA)
        except LLMNoDisponible:
            raise  # sin IA (o sin cuota) no tiene sentido seguir con el documento
        except Exception:
            continue  # una imagen ilegible no impide procesar el resto
        if descripcion and descripcion.strip():
            figuras.append(f"[Figura {numero}: {descripcion.strip()}]")
    if figuras:
        texto = (
            f"{texto}\n\nFIGURAS DEL DOCUMENTO (descritas a partir de sus imágenes):\n"
            + "\n".join(figuras)
        )
    aviso = None
    if len(imagenes) > MAXIMO_IMAGENES_DOCX:
        aviso = (
            f"El documento tiene {len(imagenes)} imágenes y solo se interpretaron las primeras "
            f"{MAXIMO_IMAGENES_DOCX}."
        )
    contenido = llm.generar_texto(f"{prompt}\n\nCONTENIDO DEL DOCUMENTO:\n{texto}")
    return contenido, aviso


def generar_contenido(
    llm: LLMPort,
    lector_docs: LectorDocumentosPort,
    conversor_pdf: ConversorPdfPort | None,
    ruta: str,
    prompt: str,
) -> tuple[str, str | None]:
    """
    Pide a la IA la nota del documento según su tipo: PDF e imágenes se envían tal cual; `.docx`
    y `.pptx`, como PDF si hay conversor (o como texto, con las imágenes descritas aparte);
    `.txt` y `.md`, como texto. Devuelve el contenido y un aviso para el usuario (o None).
    """
    ext = os.path.splitext(ruta)[1].lower()
    if ext == ".docx":
        return _desde_docx(llm, lector_docs, conversor_pdf, ruta, prompt)

    if ext in (".txt", ".md"):
        texto = lector_docs.extraer_texto(ruta)
        return (
            llm.generar_texto(f"{prompt}\n\nCONTENIDO DEL DOCUMENTO:\n{texto}"),
            None,
        )

    if ext == ".pptx":
        pdf_temporal = None
        if conversor_pdf:
            pdf_temporal = conversor_pdf.convertir_a_pdf(ruta)

        if pdf_temporal:
            try:
                contenido = llm.generar_texto_con_archivo(
                    {"mime_type": "application/pdf", "path": pdf_temporal}, prompt
                )
                return contenido, None
            finally:
                if conversor_pdf:
                    conversor_pdf.borrar_temporal(pdf_temporal)
        else:
            texto = lector_docs.extraer_texto(ruta)
            texto_util = re.sub(
                r"---\s*Diapositiva\s*\d+\s*---", "", texto, flags=re.IGNORECASE
            ).strip()
            if len(texto_util) < 200:
                raise ValueError(
                    "La presentación es solo imágenes: instala LibreOffice para procesarla"
                )

            aviso = (
                "Se extrajo únicamente el texto de la presentación (plan B con python-pptx). "
                "Las imágenes y diagramas visuales no se pudieron procesar (LibreOffice no disponible)."
            )
            contenido = llm.generar_texto(f"{prompt}\n\nCONTENIDO DEL DOCUMENTO:\n{texto}")
            return contenido, aviso

    mime = "application/pdf" if ext == ".pdf" else (mimetypes.guess_type(ruta)[0] or "text/plain")
    return (
        llm.generar_texto_con_archivo({"mime_type": mime, "path": ruta}, prompt),
        None,
    )


__all__ = ["MAXIMO_IMAGENES_DOCX", "PROMPT_FIGURA", "generar_contenido"]
