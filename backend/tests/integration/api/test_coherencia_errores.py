"""
El mismo tipo de error da el mismo código en todos los endpoints (AR-05, AT-13 y QA-07 de la
ronda 3): «no existe» → 404, «ya está hecho» → 409, datos que no valen → 422, y un fallo
inesperado → 500 genérico, sin el texto de la excepción.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from modular_learning import bootstrap
from modular_learning.apps.api.dependencies import get_materias_service
from modular_learning.apps.api.main import create_app
from tests.unit.application.fake_adapters import FakeLLM


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ML_REQUIERE_ACCESO", raising=False)
    contenedor = bootstrap.build_container()
    contenedor.tutoria_service.llm = FakeLLM()
    app = create_app(contenedor)
    with TestClient(app, raise_server_exceptions=False) as c:
        c.app_ = app  # type: ignore[attr-defined]
        yield c


def test_asignatura_inexistente_es_404_tambien_en_el_cuestionario(client):
    client.post("/api/materias", json={"nombre": "Redes"})
    client.post("/api/materias/redes/clases", json={"tema": "OSI"})
    assert client.get("/api/quiz/generar?materia=Química").status_code == 404
    assert client.post("/api/materias/quimica/clases", json={"tema": "x"}).status_code == 404


def test_paso_de_tutoria_inexistente_es_404(client):
    client.post("/api/materias", json={"nombre": "Redes"})
    sid = client.post("/api/tutoria/iniciar", json={"materia": "Redes", "tema": "OSI"}).json()[
        "sesion_id"
    ]
    assert (
        client.post(f"/api/tutoria/{sid}/duda", json={"paso": 99, "duda": "x"}).status_code == 404
    )


def test_guia_sin_terminar_no_se_confirma_y_es_409(client):
    client.post("/api/materias", json={"nombre": "Redes"})
    client.post("/api/materias/redes/clases", json={"tema": "OSI"})
    guia = client.post("/api/guias", json={"materia": "Redes", "temas": ["OSI"]}).json()
    r = client.post(
        f"/api/guias/{guia['id']}/revision",
        json={"resultados": [{"indice": 0, "resultado": "entendida"}]},
    )
    assert r.status_code == 409
    assert client.post(f"/api/guias/{guia['id']}/clases/7").status_code == 404


def test_un_fallo_inesperado_es_500_sin_su_texto(client):
    class Roto:
        def agregar_clase(self, *_a, **_k):
            raise RuntimeError("detalle interno /srv/secreto")

    client.app_.dependency_overrides[get_materias_service] = Roto  # type: ignore[attr-defined]
    r = client.post("/api/materias/redes/clases", json={"tema": "x"})
    assert r.status_code == 500
    assert "secreto" not in r.text


def test_una_fecha_de_clase_imposible_es_422_y_la_semana_se_guarda(client):
    # Hallazgos NOV-03 y NOV-05 de la ronda con navegador
    client.post("/api/materias", json={"nombre": "Redes"})
    r = client.post("/api/materias/redes/clases", json={"tema": "OSI", "fecha": "31/02/2026"})
    assert r.status_code == 422
    assert "no existe" in r.json()["detail"]

    r = client.post(
        "/api/materias/redes/clases", json={"tema": "OSI", "fecha": "2026-03-05", "semana": "2"}
    )
    assert r.status_code == 201
    clase = r.json()["clase"]
    assert clase["fecha"] == "05/03/2026" and clase["semana"] == "2"

    r = client.put(
        f"/api/materias/redes/clases/{clase['id']}", json={"campos": {"fecha": "31/13/2026"}}
    )
    assert r.status_code == 422
    guardada = client.get("/api/materias/redes/cronograma").json()["clases"][0]
    assert guardada["fecha"] == "05/03/2026" and guardada["semana"] == "2"
