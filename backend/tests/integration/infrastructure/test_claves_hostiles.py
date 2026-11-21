"""Claves hostiles en el almacén: `..`, segmentos vacíos, rutas absolutas, barras invertidas."""

from __future__ import annotations

import pytest

from modular_learning.infrastructure.persistence.almacen import (
    AlmacenArchivos,
    AlmacenPorCuenta,
    ClaveInvalida,
    validar_clave,
)

HOSTILES = [
    "",
    "/etc/passwd",
    "../fuera.json",
    "a/../../fuera.json",
    "a//b.json",
    "a/./b.json",
    "a/",
    "a\\..\\b.json",
    "C:/Windows/x.json",
    "c:fuera.json",
    "a/b\x00.json",
    "a/C:x.json",  # AT-08 de la ronda 3: en Windows saldría a la unidad C:
    "a:b/c.json",
]


@pytest.mark.parametrize("clave", HOSTILES)
def test_validar_clave_rechaza(clave):
    with pytest.raises(ClaveInvalida):
        validar_clave(clave)


@pytest.mark.parametrize(
    "clave", ["schedules/REDES_cronograma.json", "config/materias.txt", "a.b/c..d.json"]
)
def test_validar_clave_acepta_las_normales(clave):
    assert validar_clave(clave) == clave


@pytest.mark.parametrize("clave", HOSTILES)
def test_archivos_no_lee_ni_escribe_fuera(tmp_path, clave):
    raiz = tmp_path / "datos"
    raiz.mkdir()
    (tmp_path / "fuera.json").write_text("secreto", encoding="utf-8")
    almacen = AlmacenArchivos(raiz)
    with pytest.raises(ClaveInvalida):
        almacen.leer(clave)
    with pytest.raises(ClaveInvalida):
        almacen.escribir(clave, "x")
    with pytest.raises(ClaveInvalida):
        almacen.eliminar(clave)
    assert (tmp_path / "fuera.json").read_text(encoding="utf-8") == "secreto"


@pytest.mark.parametrize("clave", HOSTILES)
def test_una_cuenta_no_alcanza_los_datos_de_otra(tmp_path, clave):
    base = AlmacenArchivos(tmp_path)
    base.escribir("cuentas/otra/fuera.json", "de otra cuenta")
    ana = AlmacenPorCuenta(base, "ana")
    with pytest.raises(ClaveInvalida):
        ana.leer(clave)
    with pytest.raises(ClaveInvalida):
        ana.escribir(clave, "x")
    with pytest.raises(ClaveInvalida):
        ana.leer("../otra/fuera.json")
    assert base.leer("cuentas/otra/fuera.json") == "de otra cuenta"


def test_listar_rechaza_prefijos_que_salen_de_la_raiz(tmp_path):
    (tmp_path / "datos").mkdir()
    (tmp_path / "fuera.json").write_text("x", encoding="utf-8")
    almacen = AlmacenArchivos(tmp_path / "datos")
    for prefijo in ("../", "/", "a/../../"):
        with pytest.raises(ClaveInvalida):
            almacen.listar(prefijo)
    assert almacen.listar("") == []
    assert almacen.listar("schedules/") == []
