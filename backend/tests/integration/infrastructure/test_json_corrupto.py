"""Un JSON corrupto no se pierde: se registra el error y se guarda una copia antes de pisarlo."""

from __future__ import annotations

import logging

from modular_learning.infrastructure.persistence.almacen import (
    PREFIJO_RESPALDOS,
    AlmacenArchivos,
    AlmacenPorCuenta,
    DocumentoJson,
)
from modular_learning.infrastructure.persistence.json_repositorios import JsonCronogramaRepo

ROTO = '{"clases": [{"tema": "Redes", '


def _respaldos(almacen) -> list[str]:
    return almacen.listar(PREFIJO_RESPALDOS)


def test_documento_corrupto_se_respalda_antes_de_sobrescribir(tmp_path, caplog):
    almacen = AlmacenArchivos(tmp_path)
    almacen.escribir("repaso/tarjetas.json", ROTO)
    doc = DocumentoJson("repaso/tarjetas.json", almacen=almacen)

    with caplog.at_level(logging.WARNING):
        assert doc.leer([]) == []
    assert "repaso/tarjetas.json" in caplog.text

    doc.escribir([{"id": "nueva"}])
    assert doc.leer([]) == [{"id": "nueva"}]
    respaldos = _respaldos(almacen)
    assert len(respaldos) == 1
    assert respaldos[0].startswith(f"{PREFIJO_RESPALDOS}repaso/tarjetas.json.")
    assert respaldos[0].endswith(".bak")
    assert almacen.leer(respaldos[0]) == ROTO

    # Escribir sobre un documento sano no deja más copias
    doc.escribir([])
    assert len(_respaldos(almacen)) == 1


def test_cronograma_corrupto_se_respalda(tmp_path):
    almacen = AlmacenArchivos(tmp_path)
    almacen.escribir("schedules/redes_cronograma.json", ROTO)
    repo = JsonCronogramaRepo(almacen=almacen)
    repo.actualizar_cronograma("Redes", lambda clases: clases.append({"tema": "Nueva"}))
    respaldos = _respaldos(almacen)
    assert [almacen.leer(c) for c in respaldos] == [ROTO]
    # Los respaldos no aparecen como cronogramas
    assert list(repo.listar_cronogramas()) == ["redes"]


def test_respaldo_queda_en_la_cuenta(tmp_path):
    base = AlmacenArchivos(tmp_path)
    ana = AlmacenPorCuenta(base, "ana")
    ana.escribir("repaso/tarjetas.json", ROTO)
    DocumentoJson("repaso/tarjetas.json", almacen=ana).escribir([])
    assert len(_respaldos(ana)) == 1
    assert len(base.listar(f"cuentas/ana/{PREFIJO_RESPALDOS}")) == 1
    assert base.listar(PREFIJO_RESPALDOS) == []


def test_un_documento_que_no_es_utf8_se_puede_sobrescribir(tmp_path):
    # Hallazgo AT-06 de la ronda 3: el UnicodeDecodeError al leerlo impedía todo guardado
    (tmp_path / "repaso").mkdir()
    (tmp_path / "repaso" / "tarjetas.json").write_bytes(b'{"a": "\xff\xfe roto"}')
    almacen = AlmacenArchivos(tmp_path)
    doc = DocumentoJson("repaso/tarjetas.json", almacen=almacen)
    doc.escribir([{"id": "nueva"}])
    assert doc.leer([]) == [{"id": "nueva"}]
