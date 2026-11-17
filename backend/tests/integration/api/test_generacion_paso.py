"""Un paso de tutoría sigue generándose aunque el navegador se desconecte, y no se paga dos veces."""

from __future__ import annotations

import json
import threading

import pytest
from fastapi.testclient import TestClient

from modular_learning import bootstrap
from modular_learning.apps.api.dependencies import get_tutoria_service
from modular_learning.apps.api.generacion import (
    FALLIDA,
    TERMINADA,
    GeneracionPaso,
    RegistroGeneraciones,
)
from modular_learning.apps.api.main import create_app
from modular_learning.core.application import tutoria as servicio_tutoria
from modular_learning.infrastructure.persistence.almacen import cuenta_actual, en_cuenta


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("ML_REQUIERE_ACCESO", raising=False)
    return create_app(bootstrap.build_container())


@pytest.fixture
def client(app):
    return TestClient(app)


def _fuente(trozos, puerta=None, fallo=None, llamadas=None):
    def generar():
        if llamadas is not None:
            llamadas.append(1)
        for i, t in enumerate(trozos):
            if puerta is not None and i == 1:
                puerta.wait(5)
            yield t
        if fallo:
            raise fallo

    return generar


def test_quien_llega_tarde_recibe_todo_lo_escrito():
    puerta = threading.Event()
    gen = GeneracionPaso(_fuente(["Hola ", "mundo"], puerta=puerta))
    lector = gen.seguir()
    assert next(lector) == "Hola "  # el primero ya está; el segundo espera a la puerta
    puerta.set()
    assert "".join(lector) == "mundo"
    assert gen.esperar(5) and gen.estado == TERMINADA
    # Una segunda lectura (p. ej. al volver a la pantalla) repite todo sin generar otra vez
    assert "".join(gen.seguir()) == "Hola mundo"


def test_si_el_navegador_se_va_la_generacion_termina_igual():
    puerta = threading.Event()
    gen = GeneracionPaso(_fuente(["a", "b", "c"], puerta=puerta))
    lector = gen.seguir()
    next(lector)
    lector.close()  # el navegador corta la conexión a mitad
    puerta.set()
    assert gen.esperar(5)
    assert gen.estado == TERMINADA and gen.texto == "abc"


def test_un_fallo_se_entrega_al_lector_tras_lo_ya_escrito():
    gen = GeneracionPaso(_fuente(["medio "], fallo=RuntimeError("IA caída")))
    gen.esperar(5)
    lector = gen.seguir()
    assert next(lector) == "medio "
    with pytest.raises(RuntimeError, match="IA caída"):
        next(lector)
    assert gen.estado == FALLIDA


def test_el_registro_reutiliza_la_generacion_y_reintenta_las_fallidas():
    registro = RegistroGeneraciones()
    llamadas: list[int] = []
    primera = registro.obtener_o_iniciar("s", 0, _fuente(["x"], llamadas=llamadas))
    primera.esperar(5)
    assert registro.obtener_o_iniciar("s", 0, _fuente(["y"], llamadas=llamadas)) is primera
    assert len(llamadas) == 1

    rota = registro.obtener_o_iniciar("s", 1, _fuente([], fallo=RuntimeError("x")))
    rota.esperar(5)
    nueva = registro.obtener_o_iniciar("s", 1, _fuente(["ok"]))
    assert nueva is not rota  # «Reintentar» tras un fallo sí vuelve a consultar
    registro.descartar_sesion("s")
    assert registro.obtener_o_iniciar("s", 0, _fuente(["z"])) is not primera


def test_el_hilo_conserva_la_cuenta_de_la_peticion():
    vista: list[str | None] = []

    def generar():
        vista.append(cuenta_actual())
        yield "x"

    with en_cuenta("ana1"):
        gen = GeneracionPaso(generar)
    gen.esperar(5)
    assert vista == ["ana1"]


def test_la_api_no_vuelve_a_consultar_a_la_ia_al_reconectar(app, client):
    sesion = servicio_tutoria.SesionTutoria(
        sesion_id="s1",
        materia="Programacion Web",
        tema="HTML",
        nivel_profundidad="INTERMEDIO",
        pasos=[{"titulo": "Paso 1", "descripcion": "d"}],
    )
    consultas: list[int] = []

    class TutoriaFalsa:
        def iniciar_sesion(self, **_):
            return sesion

        def explicar_paso_stream(self, s, i):
            consultas.append(i)
            yield from ["Hola ", "mundo"]

    app.dependency_overrides[get_tutoria_service] = TutoriaFalsa
    sid = client.post(
        "/api/tutoria/iniciar", json={"materia": "Programacion Web", "tema": "HTML"}
    ).json()["sesion_id"]

    def leer() -> str:
        with client.stream("GET", f"/api/tutoria/{sid}/paso/0/stream") as s:
            texto = "".join(s.iter_text())
        assert "event: fin" in texto
        return "".join(
            json.loads(linea[6:])["chunk"]
            for linea in texto.splitlines()
            if linea.startswith('data: {"chunk')
        )

    assert leer() == "Hola mundo"
    assert leer() == "Hola mundo"  # al volver a la pantalla
    assert consultas == [0]
