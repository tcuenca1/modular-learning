"""
F4: altas de clase simultáneas. Una revisión antigua vio 20 altas a la vez con 20 respuestas
201 y ninguna guardada; aquí se comprueba que todas quedan en el cronograma.
"""

from __future__ import annotations

import os
import threading

import pytest
from fastapi.testclient import TestClient

from modular_learning import bootstrap
from modular_learning.apps.api.main import create_app

ALTAS = 20
URL_PRUEBAS = os.getenv("ML_TEST_DATABASE_URL", "")


@pytest.fixture(params=["archivos", "postgres"])
def client(request, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path / "data"))
    if request.param == "postgres":
        if not URL_PRUEBAS:
            pytest.skip("ML_TEST_DATABASE_URL no configurada")
        from modular_learning.infrastructure.persistence import almacen as modulo

        monkeypatch.setenv("DATABASE_URL", URL_PRUEBAS)
        base = modulo.AlmacenPostgres(URL_PRUEBAS)
        with base._pool.connection() as conn:
            conn.execute("TRUNCATE documentos")
        modulo._construir_almacen_postgres.cache_clear()  # sin la caché de otra prueba
    else:
        monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(create_app(bootstrap.build_container())) as c:
        yield c


@pytest.mark.parametrize("con_cronograma_previo", [False, True])
def test_altas_simultaneas_no_se_pierden(client, con_cronograma_previo):
    assert client.post("/api/materias", json={"nombre": "Redes"}).status_code == 201
    if con_cronograma_previo:
        assert client.post("/api/materias/redes/clases", json={"tema": "Base"}).status_code == 201

    salida = threading.Barrier(ALTAS)
    codigos: list[int] = []

    def alta(i: int) -> None:
        salida.wait()
        r = client.post("/api/materias/redes/clases", json={"tema": f"Tema {i}"})
        codigos.append(r.status_code)

    hilos = [threading.Thread(target=alta, args=(i,)) for i in range(ALTAS)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()

    assert codigos == [201] * ALTAS
    temas = {c["tema"] for c in client.get("/api/materias/redes/cronograma").json()["clases"]}
    esperados = {f"Tema {i}" for i in range(ALTAS)} | ({"Base"} if con_cronograma_previo else set())
    assert temas == esperados
    ids = [c["id"] for c in client.get("/api/materias/redes/cronograma").json()["clases"]]
    assert len(ids) == len(set(ids))
