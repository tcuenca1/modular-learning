"""
Formato guardado de `SesionTutoria`: cada explicación se guarda una sola vez (en el historial),
el documento lleva versión y las sesiones guardadas con la versión 1 se siguen retomando.
"""

from __future__ import annotations

import json
import threading

import pytest

from modular_learning.core.application.tutoria import (
    VERSION_SESION,
    SesionTutoria,
    TutoriaService,
)
from tests.unit.application.fake_adapters import (
    FakeLLM,
    InMemoryAjustesPort,
    InMemoryBovedaPort,
    InMemoryCronogramaRepo,
    InMemoryLectorDocumentosPort,
)

EXPLICACION = "Texto largo de la explicación del primer paso, con $x^2$."


def _sesion() -> SesionTutoria:
    return SesionTutoria(
        "s1", "Redes", "Subredes", "INTERMEDIO", [{"titulo": "P1"}, {"titulo": "P2"}]
    )


@pytest.fixture
def servicio() -> TutoriaService:
    return TutoriaService(
        llm=FakeLLM(texto_default=EXPLICACION, stream_chunks=["Paso ", "dos"]),
        cronograma_repo=InMemoryCronogramaRepo(),
        boveda_port=InMemoryBovedaPort(),
        lector_docs=InMemoryLectorDocumentosPort(),
        ajustes_port=InMemoryAjustesPort(),
    )


def test_la_explicacion_se_guarda_una_sola_vez(servicio):
    sesion = _sesion()
    servicio.explicar_paso(sesion, 0)
    assert "".join(servicio.explicar_paso_stream(sesion, 1)) == "Paso dos"

    datos = sesion.a_dict()
    assert datos["version"] == VERSION_SESION == 2
    assert "explicaciones" not in datos
    assert json.dumps(datos, ensure_ascii=False).count(EXPLICACION) == 1
    assert sesion.explicacion(0) == EXPLICACION
    assert sesion.explicacion(1) == "Paso dos"
    assert sesion.explicacion(5) is None


def test_ida_y_vuelta_con_la_version_2(servicio):
    sesion = _sesion()
    servicio.explicar_paso(sesion, 1)
    servicio.responder_duda(sesion, 1, "¿Y la máscara?")
    recuperada = SesionTutoria.desde_dict(json.loads(json.dumps(sesion.a_dict())))
    assert recuperada == sesion
    assert recuperada.explicacion(1) == EXPLICACION
    assert recuperada.explicacion(0) is None


def test_una_sesion_guardada_con_la_version_1_se_retoma():
    # Así guardaba la sesión la versión 1.0.0: sin «version» y el texto también en «explicaciones»
    v1 = {
        "sesion_id": "s1",
        "materia": "Redes",
        "tema": "Subredes",
        "nivel_profundidad": "INTERMEDIO",
        "pasos": [{"titulo": "P1"}, {"titulo": "P2"}, {"titulo": "P3"}],
        "historial": [
            {"role": "user", "parts": ["roadmap"]},
            {"role": "model", "parts": ["{}"]},
            {"role": "user", "parts": ["explica P1"]},
            {"role": "model", "parts": ["Explicación de P1"]},
            {"role": "user", "parts": ["duda"]},
            {"role": "model", "parts": ["Respuesta"]},
        ],
        "pasos_completados": [0, 2],
        "explicaciones": {"0": "Explicación de P1", "2": "Un texto que no está en el historial"},
    }
    sesion = SesionTutoria.desde_dict(v1)
    assert sesion.explicacion(0) == "Explicación de P1"
    assert sesion.explicadas == {0: 3}
    # El paso cuyo texto no aparece se olvida: se vuelve a explicar al pedirlo
    assert sesion.explicacion(2) is None
    assert sesion.pasos_completados == {0, 2}
    assert len(sesion.historial) == 6

    guardada_de_nuevo = sesion.a_dict()
    assert guardada_de_nuevo["version"] == 2 and "explicaciones" not in guardada_de_nuevo


def test_posiciones_que_no_apuntan_a_una_respuesta_se_descartan():
    datos = _sesion().a_dict()
    datos["historial"] = [{"role": "user", "parts": ["a"]}, {"role": "model", "parts": ["b"]}]
    datos["explicadas"] = {"0": 1, "1": 0, "2": 9}  # la 0 apunta al estudiante, la 9 no existe
    assert SesionTutoria.desde_dict(datos).explicadas == {0: 1}


def test_registrar_intercambio_devuelve_la_posicion_aunque_otro_hilo_anada():
    sesion = _sesion()
    listo = threading.Barrier(9)

    def anadir(i: int) -> int:
        listo.wait()
        return sesion.registrar_intercambio(f"pregunta {i}", f"respuesta {i}")

    resultados: dict[int, int] = {}
    hilos = [
        threading.Thread(target=lambda i=i: resultados.__setitem__(i, anadir(i))) for i in range(8)
    ]
    for hilo in hilos:
        hilo.start()
    listo.wait()
    for hilo in hilos:
        hilo.join()

    assert len(sesion.historial) == 16
    for i, posicion in resultados.items():
        assert sesion.historial[posicion] == {"role": "model", "parts": [f"respuesta {i}"]}
        assert sesion.historial[posicion - 1] == {"role": "user", "parts": [f"pregunta {i}"]}
