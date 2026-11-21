"""
Contrato de `SesionesTutoriaRepo`: las mismas aserciones contra el fake en memoria y contra el
adaptador JSON en el almacén.
"""

from __future__ import annotations

import pytest

from modular_learning.infrastructure.persistence.almacen import AlmacenArchivos
from modular_learning.infrastructure.persistence.json_tutoria import JsonSesionesTutoriaRepo
from tests.unit.application.fake_adapters import InMemorySesionesTutoriaRepo


@pytest.fixture(params=["memoria", "disco"])
def repo(request, tmp_path):
    if request.param == "memoria":
        return InMemorySesionesTutoriaRepo()
    return JsonSesionesTutoriaRepo(almacen=AlmacenArchivos(tmp_path))


def test_guardar_cargar_y_eliminar(repo):
    assert repo.cargar("abc1") is None
    assert repo.listar() == []
    datos = {"version": 2, "historial": [{"role": "user", "parts": ["hola"]}]}
    repo.guardar("abc1", datos, 100.5)
    datos["historial"].append({"role": "model", "parts": ["no debe verse"]})  # copia, no referencia
    assert repo.cargar("abc1") == (
        {"version": 2, "historial": [{"role": "user", "parts": ["hola"]}]},
        100.5,
    )

    repo.guardar("abc1", {"version": 2}, 200.0)  # sustituye
    repo.guardar("def2", {"version": 2}, 300.0)
    assert sorted(repo.listar()) == [("abc1", 200.0), ("def2", 300.0)]

    repo.eliminar("abc1")
    repo.eliminar("abc1")  # no falla si ya no está
    assert repo.cargar("abc1") is None
    assert repo.listar() == [("def2", 300.0)]


@pytest.mark.parametrize("sid", ["", "a-b", "a.b", "../x", "x" * 65])
def test_un_id_no_valido_no_toca_el_almacen(repo, sid):
    repo.guardar(sid, {"version": 2}, 1.0)
    repo.eliminar(sid)
    assert repo.cargar(sid) is None
    assert repo.listar() == []


def test_un_documento_danado_no_se_carga(tmp_path):
    almacen = AlmacenArchivos(tmp_path)
    almacen.escribir("tutoria/sesiones/abc1.json", '{"actualizada": 1, "sesion": "texto"}')
    almacen.escribir("tutoria/sesiones/def2.json", "{ no es json")
    repo = JsonSesionesTutoriaRepo(almacen=almacen)
    assert repo.cargar("abc1") is None
    assert repo.cargar("def2") is None
    assert sorted(repo.listar()) == [("abc1", 1.0), ("def2", 0.0)]
