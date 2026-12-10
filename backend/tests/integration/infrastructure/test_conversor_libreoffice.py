"""Tests de integración para el adaptador LibreOffice y el plan B con python-pptx."""

from __future__ import annotations

import os
import subprocess

import pytest
from pptx import Presentation

from modular_learning.infrastructure.documents.conversor_libreoffice import (
    ConversorLibreOffice,
    buscar_ejecutable_soffice,
)
from modular_learning.infrastructure.documents.lector_documentos import LectorDocumentosLocal


def test_conversor_libreoffice_salta_si_no_instalado():
    ejecutable = buscar_ejecutable_soffice()
    if not ejecutable:
        pytest.skip("LibreOffice (soffice) no está instalado en este sistema.")

    conversor = ConversorLibreOffice(ruta_soffice=ejecutable)
    assert conversor.ruta_soffice is not None


def test_plan_b_extraccion_pptx_con_python_pptx(tmp_path):
    # Crear presentación de prueba con python-pptx
    prs = Presentation()
    slide_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(slide_layout)
    slide.shapes.title.text = "Arquitectura de Software"
    slide.placeholders[1].text = "Patrones y Componentes"

    # Segunda diapositiva con tabla y notas del orador
    slide2 = prs.slides.add_slide(prs.slide_layouts[5])
    slide2.shapes.title.text = "Resumen de Métricas"
    rows, cols = 2, 2
    left, top, width, height = 100, 100, 200, 200
    table_shape = slide2.shapes.add_table(rows, cols, left, top, width, height)
    table = table_shape.table
    table.cell(0, 0).text = "Metrica"
    table.cell(0, 1).text = "Valor"
    table.cell(1, 0).text = "Cobertura"
    table.cell(1, 1).text = "95%"

    notes_slide = slide2.notes_slide
    notes_slide.notes_text_frame.text = "Enfatizar la cobertura de pruebas"

    ruta_pptx = tmp_path / "clase.pptx"
    prs.save(str(ruta_pptx))

    # Probar extracción con LectorDocumentosLocal (Plan B)
    lector = LectorDocumentosLocal()
    texto = lector.extraer_texto(str(ruta_pptx))

    assert "Arquitectura de Software" in texto
    assert "Patrones y Componentes" in texto
    assert "Resumen de Métricas" in texto
    assert "Cobertura" in texto
    assert "95%" in texto
    assert "Enfatizar la cobertura de pruebas" in texto


def test_conversor_libreoffice_comando_incluye_user_installation(monkeypatch, tmp_path):
    archivo_prueba = tmp_path / "presentacion.pptx"
    archivo_prueba.write_text("dummy", encoding="utf-8")

    comandos_ejecutados = []

    def fake_run(cmd, **kwargs):
        comandos_ejecutados.append(cmd)

        class DummyResult:
            returncode = 0
            stderr = ""

        outdir = cmd[cmd.index("--outdir") + 1]
        pdf_falso = os.path.join(outdir, "presentacion.pdf")
        with open(pdf_falso, "w", encoding="utf-8") as f:
            f.write("dummy pdf")
        return DummyResult()

    monkeypatch.setattr(subprocess, "run", fake_run)

    conversor = ConversorLibreOffice(ruta_soffice="soffice_falso")
    ruta_pdf = conversor.convertir_a_pdf(str(archivo_prueba))

    assert ruta_pdf is not None
    assert len(comandos_ejecutados) == 1
    cmd = comandos_ejecutados[0]
    arg_env = [arg for arg in cmd if arg.startswith("-env:UserInstallation=")]
    assert len(arg_env) == 1
    assert "file:///" in arg_env[0]
    assert "perfil" in arg_env[0]

    conversor.borrar_temporal(ruta_pdf)


def test_conversor_office_windows_simulado_pptx_y_docx(monkeypatch, tmp_path):
    from modular_learning.infrastructure.documents import conversor_office_windows as mod

    pptx_falso = tmp_path / "clase.pptx"
    pptx_falso.write_bytes(b"pptx")
    docx_falso = tmp_path / "guia.docx"
    docx_falso.write_bytes(b"docx")

    invocaciones: list[tuple[list[str], dict[str, str]]] = []

    def fake_run(cmd, **kwargs):
        env = kwargs.get("env") or {}
        invocaciones.append((cmd, env))
        salida = env["ML_OFFICE_SALIDA"]
        with open(salida, "wb") as f:
            f.write(b"%PDF-1.4 dummy")

        class DummyResult:
            returncode = 0
            stderr = ""

        return DummyResult()

    monkeypatch.setattr(mod.sys, "platform", "win32")
    monkeypatch.setattr(mod, "office_disponible_para", lambda ext: True)
    monkeypatch.setattr(mod.subprocess, "run", fake_run)

    conversor = mod.ConversorOfficeWindows(ruta_powershell="powershell.exe")

    pdf_pptx = conversor.convertir_a_pdf(str(pptx_falso))
    assert pdf_pptx is not None and os.path.isfile(pdf_pptx)
    conversor.borrar_temporal(pdf_pptx)
    assert not os.path.exists(pdf_pptx)

    pdf_docx = conversor.convertir_a_pdf(str(docx_falso))
    assert pdf_docx is not None and os.path.isfile(pdf_docx)
    conversor.borrar_temporal(pdf_docx)
    assert not os.path.exists(pdf_docx)

    assert len(invocaciones) == 2
    assert "PowerPoint.Application" in invocaciones[0][0][-1]
    assert "Word.Application" in invocaciones[1][0][-1]


def test_conversor_pdf_compuesto_usa_respaldo_si_el_primero_devuelve_none():
    from modular_learning.core.ports.conversor_pdf import ConversorPdfPort
    from modular_learning.infrastructure.documents.conversor_pdf import ConversorPdfCompuesto

    class ConversorFalso(ConversorPdfPort):
        def __init__(self, resultado: str | None) -> None:
            self.resultado = resultado
            self.llamadas: list[str] = []
            self.borrados: list[str] = []

        def convertir_a_pdf(self, ruta_archivo: str) -> str | None:
            self.llamadas.append(ruta_archivo)
            return self.resultado

        def borrar_temporal(self, ruta_pdf: str) -> None:
            self.borrados.append(ruta_pdf)

    primero = ConversorFalso(None)
    segundo = ConversorFalso("/tmp/ok.pdf")
    compuesto = ConversorPdfCompuesto([primero, segundo])

    assert compuesto.convertir_a_pdf("slides.pptx") == "/tmp/ok.pdf"
    assert primero.llamadas == ["slides.pptx"]
    assert segundo.llamadas == ["slides.pptx"]

    compuesto.borrar_temporal("/tmp/ok.pdf")
    assert primero.borrados == ["/tmp/ok.pdf"]
    assert segundo.borrados == ["/tmp/ok.pdf"]


def test_conversor_office_windows_real_powerpoint(tmp_path):
    from modular_learning.infrastructure.documents.conversor_office_windows import (
        ConversorOfficeWindows,
        office_disponible_para,
    )

    if not office_disponible_para(".pptx"):
        pytest.skip("Microsoft PowerPoint no está disponible en este equipo.")

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "Prueba real de conversión"
    slide.placeholders[1].text = "Modular Learning Desktop"
    ruta_pptx = tmp_path / "prueba_office.pptx"
    prs.save(str(ruta_pptx))

    conversor = ConversorOfficeWindows()
    ruta_pdf = conversor.convertir_a_pdf(str(ruta_pptx))
    try:
        assert ruta_pdf is not None
        assert os.path.isfile(ruta_pdf)
        assert os.path.getsize(ruta_pdf) > 0
        with open(ruta_pdf, "rb") as f:
            assert f.read(4) == b"%PDF"
    finally:
        if ruta_pdf:
            conversor.borrar_temporal(ruta_pdf)
            assert not os.path.exists(ruta_pdf)
