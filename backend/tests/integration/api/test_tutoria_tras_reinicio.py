"""La tutoría en curso sobrevive a un reinicio del servidor (Render duerme el servicio)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from modular_learning import bootstrap
from modular_learning.apps.api import session_store as modulo_store
from modular_learning.apps.api.main import create_app
from modular_learning.apps.api.session_store import SessionStore
from modular_learning.infrastructure.persistence.json_tutoria import JsonSesionesTutoriaRepo
from tests.unit.application.fake_adapters import FakeLLM

ADMIN, CLAVE_ADMIN = "admin@correo.com", "clave-del-admin-1"
OTRA, CLAVE_OTRA = "otra@correo.com", "clave-de-otra-123"


def _servidor(llm: FakeLLM, store: SessionStore | None = None) -> TestClient:
    """Un arranque nuevo del servidor: contenedor y memoria vacíos, mismos datos en disco."""
    contenedor = bootstrap.build_container()
    contenedor.tutoria_service.llm = llm
    cliente = TestClient(create_app(contenedor, session_store=store))
    cliente.__enter__()
    return cliente


def _iniciar(cliente: TestClient) -> str:
    assert cliente.post("/api/materias", json={"nombre": "Redes"}).status_code == 201
    r = cliente.post("/api/tutoria/iniciar", json={"materia": "Redes", "tema": "Subredes"})
    assert r.status_code == 200, r.text
    return r.json()["sesion_id"]


def _paso(cliente: TestClient, sid: str, indice: int = 0) -> str:
    r = cliente.get(f"/api/tutoria/{sid}/paso/{indice}/stream")
    assert r.status_code == 200
    assert "event: fin" in r.text
    return r.text


@pytest.fixture
def datos(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("ML_REQUIERE_ACCESO", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    return tmp_path


def test_la_tutoria_sigue_tras_reiniciar(datos):
    antes = _servidor(FakeLLM(stream_chunks=["Explicación ", "del paso"]))
    sid = _iniciar(antes)
    assert "Explicaci" in _paso(antes, sid)
    duda = antes.post(f"/api/tutoria/{sid}/duda", json={"paso": 0, "duda": "¿Y la máscara?"})
    assert duda.status_code == 200

    llm = FakeLLM(texto_default="Respuesta tras el reinicio")
    despues = _servidor(llm)
    # El paso ya explicado se reenvía sin consultar a la IA
    texto = _paso(despues, sid)
    assert "Explicaci" in texto and "del paso" in texto
    assert llm.llamadas_stream == []
    # La duda nueva lleva el historial de antes del reinicio
    r = despues.post(f"/api/tutoria/{sid}/duda", json={"paso": 0, "duda": "¿Y /25?"})
    assert r.json() == {"respuesta": "Respuesta tras el reinicio"}
    contexto = llm.llamadas_texto[-1]["contexto"]
    assert any("¿Y la máscara?" in p for m in contexto for p in m["parts"])

    assert despues.post(f"/api/tutoria/{sid}/finalizar").status_code == 200
    # Terminada, ya no se retoma ni queda guardada
    otra_vez = _servidor(FakeLLM())
    assert (
        otra_vez.post(f"/api/tutoria/{sid}/duda", json={"paso": 0, "duda": "x"}).status_code == 404
    )
    assert not list((datos / "data").rglob("tutoria/sesiones/*.json"))


def test_una_tutoria_abandonada_caduca(datos):
    ahora = [1_000_000.0]
    antes = _servidor(FakeLLM(), SessionStore(JsonSesionesTutoriaRepo(), ahora=lambda: ahora[0]))
    sid = _iniciar(antes)
    ahora[0] += modulo_store.CADUCIDAD_SESION_SEGUNDOS + 1
    despues = _servidor(FakeLLM(), SessionStore(JsonSesionesTutoriaRepo(), ahora=lambda: ahora[0]))
    assert (
        despues.post(f"/api/tutoria/{sid}/duda", json={"paso": 0, "duda": "x"}).status_code == 404
    )
    assert not list((datos / "data").rglob("tutoria/sesiones/*.json"))


@pytest.mark.parametrize("sid", ["a-b", "a.b", "x" * 65])
def test_un_id_raro_no_toca_el_almacen(datos, sid):
    cliente = _servidor(FakeLLM())
    r = cliente.post(f"/api/tutoria/{sid}/duda", json={"paso": 0, "duda": "x"})
    assert r.status_code == 404


def test_con_login_otra_cuenta_no_retoma_la_tutoria(datos, monkeypatch):
    monkeypatch.setenv("ML_REQUIERE_ACCESO", "1")
    monkeypatch.setenv("ML_USUARIO", ADMIN)
    monkeypatch.setenv("ML_CONTRASENA", CLAVE_ADMIN)
    admin = _servidor(FakeLLM())
    assert (
        admin.post("/api/auth/login", json={"correo": ADMIN, "contrasena": CLAVE_ADMIN}).status_code
        == 200
    )
    r = admin.post(
        "/api/auth/usuarios", json={"correo": OTRA, "nombre": "Otra", "contrasena": CLAVE_OTRA}
    )
    assert r.status_code in (200, 201), r.text
    sid = _iniciar(admin)

    otra = _servidor(FakeLLM())
    assert (
        otra.post("/api/auth/login", json={"correo": OTRA, "contrasena": CLAVE_OTRA}).status_code
        == 200
    )
    assert otra.post(f"/api/tutoria/{sid}/duda", json={"paso": 0, "duda": "x"}).status_code == 404

    # La dueña sí la retoma tras el reinicio
    de_nuevo = _servidor(FakeLLM())
    assert (
        de_nuevo.post(
            "/api/auth/login", json={"correo": ADMIN, "contrasena": CLAVE_ADMIN}
        ).status_code
        == 200
    )
    assert (
        de_nuevo.post(f"/api/tutoria/{sid}/duda", json={"paso": 0, "duda": "x"}).status_code == 200
    )


def test_al_iniciar_una_tutoria_se_borran_las_caducadas(datos):
    # Hallazgo AT-05 de la ronda 3: las abandonadas se quedaban para siempre en el almacén
    ahora = [1_000_000.0]
    cliente = _servidor(FakeLLM(), SessionStore(JsonSesionesTutoriaRepo(), ahora=lambda: ahora[0]))
    vieja = _iniciar(cliente)
    ahora[0] += modulo_store.CADUCIDAD_SESION_SEGUNDOS - 10
    reciente = cliente.post(
        "/api/tutoria/iniciar", json={"materia": "Redes", "tema": "VLAN"}
    ).json()["sesion_id"]
    ahora[0] += 20  # la vieja ya caducó; la reciente no
    cliente.post("/api/tutoria/iniciar", json={"materia": "Redes", "tema": "OSPF"})
    guardadas = {p.stem for p in (datos / "data").rglob("tutoria/sesiones/*.json")}
    assert vieja not in guardadas
    assert reciente in guardadas
    assert len(guardadas) == 2


def test_una_escritura_vieja_no_pisa_una_nueva(datos, monkeypatch):
    # Hallazgo AT-07 de la ronda 3: el final de un paso y una duda guardan a la vez
    import threading
    import time

    from modular_learning.core.application.tutoria import SesionTutoria
    from modular_learning.infrastructure.persistence import almacen

    store = SessionStore(JsonSesionesTutoriaRepo())
    sesion = SesionTutoria("abc1", "Redes", "OSI", "INTERMEDIO", [{"titulo": "P1"}])
    store.guardar_sesion("abc1", sesion)

    original = almacen.DocumentoJson.escribir
    primera = threading.Event()

    def escribir_lento(self, datos_doc, sangria=2):
        if not primera.is_set() and not datos_doc["sesion"]["historial"]:
            primera.set()
            time.sleep(0.2)  # la escritura del estado viejo tarda
        original(self, datos_doc, sangria)

    monkeypatch.setattr(almacen.DocumentoJson, "escribir", escribir_lento)
    vieja = threading.Thread(target=store.persistir_sesion, args=("abc1",))
    vieja.start()
    primera.wait(1)
    sesion.historial.append({"role": "user", "parts": ["duda"]})
    store.persistir_sesion("abc1")
    vieja.join()

    recuperada = SessionStore(JsonSesionesTutoriaRepo())._cargar("abc1")
    assert recuperada is not None and recuperada.historial == sesion.historial
