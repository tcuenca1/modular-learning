"""Adaptador para lectura de plantillas de prompts y documentos de estudio."""

from __future__ import annotations

import os
from typing import Any

from modular_learning import settings
from modular_learning.core.ports.documentos import LectorDocumentosPort

# Imágenes que el modelo sabe leer; las menores suelen ser iconos o viñetas
MIMES_IMAGEN = ("image/png", "image/jpeg", "image/gif", "image/webp")
BYTES_MINIMOS_IMAGEN = 3_000


def _texto_docx(ruta_archivo: str) -> str:
    """Párrafos y tablas del .docx en el orden del documento; las tablas, fila a fila."""
    import docx
    from docx.table import Table

    def filas(tabla: Table) -> list[str]:
        salida: list[str] = []
        for fila in tabla.rows:
            celdas: list[str] = []
            for celda in fila.cells:
                texto = " ".join(celda.text.split())
                # Las celdas combinadas se repiten en python-docx: se deja una sola vez
                if not celdas or texto != celdas[-1]:
                    celdas.append(texto)
            if any(celdas):
                salida.append("| " + " | ".join(celdas) + " |")
        return salida

    bloques: list[str] = []
    for elemento in docx.Document(ruta_archivo).iter_inner_content():
        if isinstance(elemento, Table):
            tabla = filas(elemento)
            if tabla:
                bloques.append("\n".join(["[Tabla]", *tabla]))
        elif elemento.text.strip():
            bloques.append(elemento.text)
    return "\n".join(bloques)


class LectorDocumentosLocal(LectorDocumentosPort):
    """Implementación local de lectura de archivos, plantillas y extracción de texto."""

    def leer_prompt(self, nombre_archivo: str) -> str:
        """Lee un archivo de instrucciones desde el paquete de prompts."""
        ruta_completa = settings.ruta_prompt(nombre_archivo)
        try:
            with open(ruta_completa, "r", encoding="utf-8") as archivo:
                return archivo.read()
        except FileNotFoundError:
            raise FileNotFoundError(
                f"El archivo de prompt '{nombre_archivo}' no se encontró en {ruta_completa}."
            )
        except Exception as e:
            raise OSError(f"Error al leer el prompt '{nombre_archivo}': {e}")

    def leer_material_estudio(self, ruta_archivo: str) -> str:
        """Lee el contenido de un archivo de material de estudio en formato Markdown (.md)."""
        if not os.path.exists(ruta_archivo):
            raise FileNotFoundError(
                f"El archivo de material de estudio no existe en la ruta: {ruta_archivo}"
            )

        try:
            with open(ruta_archivo, "r", encoding="utf-8") as archivo:
                return archivo.read()
        except Exception as e:
            raise OSError(f"Error al leer el material de estudio en '{ruta_archivo}': {e}")

    def extraer_texto(self, ruta_archivo: str) -> str:
        """Extrae texto plano de PDF (pypdf), DOCX (python-docx) o archivos de texto."""
        ext = os.path.splitext(ruta_archivo)[1].lower()
        if ext == ".pdf":
            from pypdf import PdfReader

            try:
                reader = PdfReader(ruta_archivo)
                return "\n".join(t for t in (p.extract_text() for p in reader.pages) if t)
            except Exception as e:
                raise RuntimeError(f"No se pudo extraer texto del PDF con pypdf: {e}") from e
        if ext == ".docx":
            try:
                return _texto_docx(ruta_archivo)
            except Exception as e:
                raise RuntimeError(f"No se pudo leer el documento de Word: {e}") from e
        if ext == ".pptx":
            from pptx import Presentation

            try:
                prs = Presentation(ruta_archivo)
                bloques: list[str] = []
                for i, slide in enumerate(prs.slides, start=1):
                    partes: list[str] = [f"--- Diapositiva {i} ---"]
                    for shape in slide.shapes:
                        if shape.has_text_frame:
                            for paragraph in shape.text_frame.paragraphs:
                                t = paragraph.text.strip()
                                if t:
                                    partes.append(t)
                        if shape.has_table:
                            for row in shape.table.rows:
                                celdas = [
                                    cell.text.strip() for cell in row.cells if cell.text.strip()
                                ]
                                if celdas:
                                    partes.append(" | ".join(celdas))
                    if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                        notas = slide.notes_slide.notes_text_frame.text.strip()
                        if notas:
                            partes.append(f"[Notas del orador: {notas}]")
                    bloques.append("\n".join(partes))
                return "\n\n".join(bloques)
            except Exception as e:
                raise RuntimeError(f"No se pudo extraer texto del PPTX con python-pptx: {e}") from e
        try:
            with open(ruta_archivo, encoding="utf-8") as f:
                return f.read()
        except UnicodeDecodeError:
            with open(ruta_archivo, encoding="latin-1") as f:
                return f.read()

    def extraer_imagenes(self, ruta_archivo: str) -> list[dict[str, Any]]:
        """Imágenes incrustadas en un .docx o .pptx (PNG, JPEG, GIF o WebP), sin iconos."""
        ext = os.path.splitext(ruta_archivo)[1].lower()
        if ext == ".docx":
            return self._imagenes_docx(ruta_archivo)
        if ext == ".pptx":
            return self._imagenes_pptx(ruta_archivo)
        return []

    def _imagenes_docx(self, ruta_archivo: str) -> list[dict[str, Any]]:
        import docx

        try:
            relaciones = docx.Document(ruta_archivo).part.rels.values()
        except Exception:
            return []
        imagenes: list[dict[str, Any]] = []
        vistas: set[str] = set()
        for relacion in relaciones:
            if relacion.is_external or not relacion.reltype.endswith("/image"):
                continue
            parte = relacion.target_part
            nombre = str(parte.partname)
            if nombre in vistas or parte.content_type not in MIMES_IMAGEN:
                continue
            vistas.add(nombre)
            if len(parte.blob) >= BYTES_MINIMOS_IMAGEN:
                imagenes.append(
                    {"nombre": nombre, "mime_type": parte.content_type, "data": parte.blob}
                )
        imagenes.sort(key=lambda i: i["nombre"])
        return [{"mime_type": i["mime_type"], "data": i["data"]} for i in imagenes]

    def _imagenes_pptx(self, ruta_archivo: str) -> list[dict[str, Any]]:
        from pptx import Presentation

        try:
            prs = Presentation(ruta_archivo)
        except Exception:
            return []
        imagenes: list[dict[str, Any]] = []
        vistas: set[str] = set()
        for slide in prs.slides:
            candidatas_slide: list[dict[str, Any]] = []
            for relacion in slide.part.rels.values():
                if relacion.is_external or not relacion.reltype.endswith("/image"):
                    continue
                parte = relacion.target_part
                nombre = str(parte.partname)
                if nombre in vistas or parte.content_type not in MIMES_IMAGEN:
                    continue
                vistas.add(nombre)
                if len(parte.blob) >= BYTES_MINIMOS_IMAGEN:
                    candidatas_slide.append(
                        {"nombre": nombre, "mime_type": parte.content_type, "data": parte.blob}
                    )
            candidatas_slide.sort(key=lambda i: i["nombre"])
            imagenes.extend(
                {"mime_type": i["mime_type"], "data": i["data"]} for i in candidatas_slide
            )
        return imagenes

    def listar_archivos(self, carpeta: str, recursivo: bool = True) -> list[str] | None:
        """Lista archivos de la carpeta (ordenados por nombre dentro de cada directorio)."""
        if not os.path.isdir(carpeta):
            return None
        if not recursivo:
            return [
                os.path.join(carpeta, f)
                for f in sorted(os.listdir(carpeta))
                if os.path.isfile(os.path.join(carpeta, f))
            ]
        return [
            os.path.join(raiz, nombre)
            for raiz, _, archivos in os.walk(carpeta)
            for nombre in sorted(archivos)
        ]


__all__ = ["LectorDocumentosLocal"]
