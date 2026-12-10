"""El lector de documentos sobre un .docx real: párrafos, tablas en su sitio e imágenes."""

from __future__ import annotations

import io
import random

import docx
import pytest
from docx.shared import Inches

from modular_learning.infrastructure.documents.lector_documentos import (
    BYTES_MINIMOS_IMAGEN,
    LectorDocumentosLocal,
)

PIL = pytest.importorskip("PIL.Image")


def _png(lado: int, semilla: int) -> io.BytesIO:
    """Un PNG con ruido (no se comprime, así pesa lo suficiente para no parecer un icono)."""
    azar = random.Random(semilla)
    imagen = PIL.frombytes(
        "RGB", (lado, lado), bytes(azar.randrange(256) for _ in range(lado * lado * 3))
    )
    salida = io.BytesIO()
    imagen.save(salida, format="PNG")
    salida.seek(0)
    return salida


@pytest.fixture
def documento(tmp_path):
    doc = docx.Document()
    doc.add_paragraph("Antes de la tabla")
    tabla = doc.add_table(rows=2, cols=2)
    tabla.cell(0, 0).text, tabla.cell(0, 1).text = "VLAN", "Puerto"
    tabla.cell(1, 0).text, tabla.cell(1, 1).text = "10", "Fa0/1"
    doc.add_paragraph("Después de la tabla")
    doc.add_picture(_png(64, 1), width=Inches(1))  # grande: se conserva
    doc.add_picture(_png(8, 2), width=Inches(0.2))  # diminuta: es un icono
    ruta = tmp_path / "guia.docx"
    doc.save(str(ruta))
    return str(ruta)


def test_el_texto_incluye_las_tablas_en_el_orden_del_documento(documento):
    texto = LectorDocumentosLocal().extraer_texto(documento)
    assert texto.splitlines() == [
        "Antes de la tabla",
        "[Tabla]",
        "| VLAN | Puerto |",
        "| 10 | Fa0/1 |",
        "Después de la tabla",
    ]


def test_las_celdas_combinadas_no_se_repiten(tmp_path):
    doc = docx.Document()
    tabla = doc.add_table(rows=1, cols=3)
    tabla.cell(0, 0).merge(tabla.cell(0, 1)).text = "Unidad 1"
    tabla.cell(0, 2).text = "4 h"
    ruta = tmp_path / "combinadas.docx"
    doc.save(str(ruta))
    assert "| Unidad 1 | 4 h |" in LectorDocumentosLocal().extraer_texto(str(ruta))


def test_extrae_las_imagenes_incrustadas_sin_los_iconos(documento):
    imagenes = LectorDocumentosLocal().extraer_imagenes(documento)
    assert len(imagenes) == 1
    assert imagenes[0]["mime_type"] == "image/png"
    assert len(imagenes[0]["data"]) >= BYTES_MINIMOS_IMAGEN


def test_otros_formatos_y_archivos_rotos_no_tienen_imagenes(tmp_path):
    lector = LectorDocumentosLocal()
    texto = tmp_path / "notas.txt"
    texto.write_text("hola", encoding="utf-8")
    roto = tmp_path / "roto.docx"
    roto.write_bytes(b"no es un zip")
    assert lector.extraer_imagenes(str(texto)) == []
    assert lector.extraer_imagenes(str(roto)) == []
    with pytest.raises(RuntimeError, match="documento de Word"):
        lector.extraer_texto(str(roto))


def test_extrae_imagenes_incrustadas_de_pptx_sin_iconos_ni_duplicados(tmp_path):
    from pptx import Presentation
    from pptx.util import Inches as PptxInches

    prs = Presentation()
    slide1 = prs.slides.add_slide(prs.slide_layouts[6])
    slide1.shapes.add_picture(_png(64, 10), PptxInches(1), PptxInches(1))  # grande
    slide1.shapes.add_picture(_png(8, 11), PptxInches(0.5), PptxInches(0.5))  # icono

    slide2 = prs.slides.add_slide(prs.slide_layouts[6])
    slide2.shapes.add_picture(_png(64, 12), PptxInches(1), PptxInches(1))  # segunda grande

    ruta_pptx = tmp_path / "clase.pptx"
    prs.save(str(ruta_pptx))

    lector = LectorDocumentosLocal()
    imagenes = lector.extraer_imagenes(str(ruta_pptx))
    assert len(imagenes) == 2
    assert all(img["mime_type"] == "image/png" for img in imagenes)
    assert all(len(img["data"]) >= BYTES_MINIMOS_IMAGEN for img in imagenes)

    roto = tmp_path / "roto.pptx"
    roto.write_bytes(b"no es un pptx")
    assert lector.extraer_imagenes(str(roto)) == []
