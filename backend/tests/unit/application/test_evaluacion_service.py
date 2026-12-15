"""Tests unitarios para EvaluacionService usando FakeLLM y adaptadores en memoria."""

from __future__ import annotations

import pytest

from modular_learning.core.application.evaluacion import (
    EvaluacionService,
    mezclar_opciones,
)
from modular_learning.core.domain.materias import NombreMateriaInvalido
from tests.unit.application.fake_adapters import (
    FakeLLM,
    InMemoryCronogramaRepo,
    InMemoryMateriaRepo,
)


@pytest.fixture
def evaluacion_env():
    # Cronograma con 1 clase completada
    cronograma_repo = InMemoryCronogramaRepo(
        {
            "redes": [
                {"tema": "Arquitectura TCP/IP", "estado": "completado"},
                {"tema": "Modelo OSI", "estado": "pendiente"},
            ]
        }
    )

    fake_llm = FakeLLM(
        json_default={
            "preguntas": [
                {
                    "enunciado": "¿Qué capa de TCP/IP maneja el direccionamiento IP?",
                    "opciones": ["A) Aplicación", "B) Internet", "C) Transporte", "D) Enlace"],
                    "respuesta_correcta": "B) Internet",
                }
            ]
        }
    )

    service = EvaluacionService(llm=fake_llm, cronograma_repo=cronograma_repo)

    return {"service": service, "llm": fake_llm}


def test_generar_quiz_exitoso(evaluacion_env):
    service = evaluacion_env["service"]
    preguntas = service.generar_quiz()

    assert len(preguntas) == 1
    p = preguntas[0]
    assert p["enunciado"] == "¿Qué capa de TCP/IP maneja el direccionamiento IP?"
    assert len(p["opciones"]) == 4
    assert any("Internet" in opt for opt in p["opciones"])
    assert "Internet" in p["respuesta_correcta"]


def test_generar_quiz_sin_temas_completados():
    # Cronograma sin clases completadas
    cronograma_repo = InMemoryCronogramaRepo(
        {"materia": [{"tema": "Tema 1", "estado": "pendiente"}]}
    )
    service = EvaluacionService(llm=FakeLLM(), cronograma_repo=cronograma_repo)

    with pytest.raises(ValueError, match="No hay temas marcados con estado 'completado'"):
        service.generar_quiz()


def _servicio_con_dos_materias(llm: FakeLLM | None = None) -> EvaluacionService:
    cronograma_repo = InMemoryCronogramaRepo(
        {
            "redes": [{"tema": "Modelo OSI", "estado": "completado"}],
            "bases-de-datos": [
                {"tema": "Normalización", "estado": "completado"},
                {"tema": "Índices", "estado": "pendiente"},
            ],
            "sin-avance": [{"tema": "Tema 1", "estado": "pendiente"}],
        }
    )
    return EvaluacionService(llm=llm or FakeLLM(), cronograma_repo=cronograma_repo)


def test_temas_completados_filtra_por_materia_con_slug():
    servicio = _servicio_con_dos_materias()

    assert servicio.obtener_temas_completados("Bases de Datos") == [
        {"materia": "bases-de-datos", "tema": "Normalización"}
    ]
    assert servicio.obtener_temas_completados("REDES") == [
        {"materia": "redes", "tema": "Modelo OSI"}
    ]
    assert len(servicio.obtener_temas_completados()) == 2
    assert len(servicio.obtener_temas_completados("   ")) == 2


def test_generar_quiz_por_materia_solo_envia_sus_clases_y_pide_la_cantidad():
    llm = FakeLLM(
        json_default={
            "preguntas": [
                {
                    "enunciado": "¿Qué es una forma normal?",
                    "opciones": ["A) Uno", "B) Dos", "C) Tres", "D) Cuatro"],
                    "respuesta_correcta": "A) Uno",
                }
            ]
        }
    )
    servicio = _servicio_con_dos_materias(llm)

    servicio.generar_quiz(materia="Bases de Datos", cantidad=5)

    prompt = llm.llamadas_json[-1]
    assert "Normalización" in prompt
    assert "Modelo OSI" not in prompt
    assert "exactamente 5 preguntas" in prompt


def test_generar_quiz_materia_sin_clases_completadas_explica_que_hacer():
    servicio = _servicio_con_dos_materias()

    with pytest.raises(ValueError, match="aún no tiene clases completadas"):
        servicio.generar_quiz(materia="Sin Avance")


@pytest.mark.parametrize("materia", ["!!!", "../../", "\x00", "+++"])
def test_materia_sin_letras_ni_numeros_no_equivale_a_todas(materia):
    llm = FakeLLM()
    servicio = _servicio_con_dos_materias(llm)

    with pytest.raises(NombreMateriaInvalido):
        servicio.generar_quiz(materia=materia)
    assert llm.llamadas_json == []


def test_materia_inexistente_se_distingue_de_la_que_no_tiene_avance():
    servicio = _servicio_con_dos_materias()

    with pytest.raises(LookupError, match="No encuentro la asignatura"):  # 404
        servicio.generar_quiz(materia="Cálculo Avanzado")


def test_materia_del_catalogo_sin_cronograma_dice_que_no_tiene_clases_completadas():
    cronograma_repo = InMemoryCronogramaRepo(
        {"redes": [{"tema": "Modelo OSI", "estado": "completado"}]}
    )
    materia_repo = InMemoryMateriaRepo(["Física II"])
    servicio = EvaluacionService(
        llm=FakeLLM(), cronograma_repo=cronograma_repo, materia_repo=materia_repo
    )

    with pytest.raises(ValueError, match="aún no tiene clases completadas"):
        servicio.generar_quiz(materia="Física II")


def test_generar_quiz_limita_la_cantidad(evaluacion_env):
    servicio = evaluacion_env["service"]

    assert len(servicio.generar_quiz(cantidad=0)) == 1
    assert len(servicio.generar_quiz(cantidad=999)) == 1


def test_evaluar_respuestas():
    service = EvaluacionService(llm=FakeLLM(), cronograma_repo=InMemoryCronogramaRepo())
    preguntas = [
        {
            "enunciado": "P1",
            "opciones": ["A) Opt1", "B) Opt2"],
            "respuesta_correcta": "A) Opt1",
        },
        {
            "enunciado": "P2",
            "opciones": ["A) Opt1", "B) Opt2"],
            "respuesta_correcta": "B) Opt2",
        },
    ]

    resultado = service.evaluar_respuestas(preguntas, ["A) Opt1", "A) Opt1"])
    assert resultado["aciertos"] == 1
    assert resultado["total"] == 2
    assert resultado["porcentaje"] == 50
    assert resultado["detalle"][0]["correcto"] is True
    assert resultado["detalle"][1]["correcto"] is False


def test_generar_quiz_sin_cronogramas():
    service = EvaluacionService(llm=FakeLLM(), cronograma_repo=InMemoryCronogramaRepo())
    with pytest.raises(FileNotFoundError):
        service.generar_quiz()


def test_mezclar_opciones():
    pregunta = {
        "enunciado": "Capital de Francia",
        "opciones": ["A) Madrid", "B) París", "C) Roma", "D) Berlín"],
        "respuesta_correcta": "B) París",
    }
    mezclada = mezclar_opciones(pregunta)
    assert len(mezclada["opciones"]) == 4
    assert "París" in mezclada["respuesta_correcta"]
    for opt in mezclada["opciones"]:
        assert opt[0] in "ABCD"


def test_nombre_materia_con_catalogo():
    materia_repo = InMemoryMateriaRepo(["Ingeniería de Software II"])
    service = EvaluacionService(
        llm=FakeLLM(), cronograma_repo=InMemoryCronogramaRepo(), materia_repo=materia_repo
    )
    assert service._nombre_materia("ingenieria-de-software-ii") == "Ingeniería de Software II"
    assert service._nombre_materia("otra-materia") == "otra-materia"


def test_nombre_materia_sin_catalogo():
    service = EvaluacionService(llm=FakeLLM(), cronograma_repo=InMemoryCronogramaRepo())
    assert service._nombre_materia("ingenieria-de-software-ii") == "ingenieria-de-software-ii"


def _pregunta(n: int, **extra) -> dict:
    return {
        "enunciado": f"Pregunta {n}",
        "opciones": ["A) Uno", "B) Dos", "C) Tres", "D) Cuatro"],
        "respuesta_correcta": "A) Uno",
        **extra,
    }


def test_no_devuelve_mas_preguntas_de_las_pedidas():
    # Hallazgo QA-05 de la ronda 3
    llm = FakeLLM(json_default={"preguntas": [_pregunta(i) for i in range(10)]})
    preguntas = _servicio_con_dos_materias(llm).generar_quiz(cantidad=3)
    assert len(preguntas) == 3


def test_pregunta_sin_materia_la_toma_de_su_clase():
    # Hallazgo QA-06 de la ronda 3: sin materia la pregunta no creaba tarjeta de repaso
    llm = FakeLLM(
        json_default={
            "preguntas": [_pregunta(1), _pregunta(2, tema="Modelo OSI"), _pregunta(3, tema="?")]
        }
    )
    filtrado = _servicio_con_dos_materias(llm).generar_quiz(materia="Bases de Datos")
    assert {p["materia"] for p in filtrado} == {"bases-de-datos"}
    todas = _servicio_con_dos_materias(llm).generar_quiz()
    assert [p["materia"] for p in todas] == ["", "redes", ""]  # ambigua: no se inventa


def test_comprobar_pregunta_evalua_al_instante_sin_tocar_repaso():
    servicio = _servicio_con_dos_materias()
    pregunta = _pregunta(1, explicacion="Porque A es correcta.")
    bien = servicio.comprobar_pregunta(pregunta, "  a) uno  ")
    assert bien["correcto"] is True
    assert bien["respuesta_correcta"] == "A) Uno"
    assert bien["explicacion"] == "Porque A es correcta."

    mal = servicio.comprobar_pregunta(pregunta, "B) Dos")
    assert mal["correcto"] is False
    assert mal["respuesta_correcta"] == "A) Uno"

    vacia = servicio.comprobar_pregunta({"respuesta_correcta": "", "explicacion": ""}, "")
    assert vacia["correcto"] is False


def test_mezclar_opciones_rechaza_mas_de_cuatro_opciones():
    from modular_learning.core.application.evaluacion import mezclar_opciones

    with pytest.raises(ValueError, match="entre 1 y 4 opciones"):
        mezclar_opciones(
            {
                "enunciado": "P",
                "opciones": ["A) 1", "B) 2", "C) 3", "D) 4", "E) 5"],
                "respuesta_correcta": "A) 1",
            }
        )
