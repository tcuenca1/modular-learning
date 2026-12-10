"""Pruebas unitarias para PuenteEscritorio (descargas directas en Desktop)."""

from __future__ import annotations

import base64
from pathlib import Path

from modular_learning.apps.desktop.puente import PuenteEscritorio


def test_guardar_en_descargas_escribe_archivo_y_evita_colisiones(tmp_path: Path) -> None:
    puente = PuenteEscritorio(carpeta_descargas=tmp_path)
    contenido1 = b"%PDF-1.4 guia uno"
    contenido2 = b"%PDF-1.4 guia dos"

    ruta1 = puente.guardar_en_descargas("Guia Redes.pdf", base64.b64encode(contenido1).decode())
    assert ruta1 is not None
    p1 = Path(ruta1)
    assert p1.parent == tmp_path
    assert p1.name == "Guia Redes.pdf"
    assert p1.read_bytes() == contenido1

    ruta2 = puente.guardar_en_descargas("Guia Redes.pdf", base64.b64encode(contenido2).decode())
    assert ruta2 is not None
    p2 = Path(ruta2)
    assert p2.name == "Guia Redes (1).pdf"
    assert p2.read_bytes() == contenido2


def test_guardar_en_descargas_sanitiza_nombre_y_rechaza_base64_invalido(tmp_path: Path) -> None:
    puente = PuenteEscritorio(carpeta_descargas=tmp_path)
    datos = base64.b64encode(b"hola").decode()

    ruta = puente.guardar_en_descargas("../../mal:nombre?.md", datos)
    assert ruta is not None
    p = Path(ruta)
    assert p.parent == tmp_path
    assert ".." not in p.name
    assert ":" not in p.name

    assert puente.guardar_en_descargas("roto.pdf", "!!!no-es-base64!!!") is None


def test_abrir_archivo_rechaza_rutas_fuera_de_descargas(tmp_path: Path) -> None:
    descargas = tmp_path / "Descargas"
    descargas.mkdir()
    fuera = tmp_path / "secreto.txt"
    fuera.write_text("no abrir", encoding="utf-8")

    puente = PuenteEscritorio(carpeta_descargas=descargas)
    assert puente.abrir_archivo(str(fuera)) is False
    assert puente.abrir_archivo(str(descargas / "no_existe.pdf")) is False
