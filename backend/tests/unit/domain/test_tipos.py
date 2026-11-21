"""Los TypedDict del dominio describen los datos guardados sin cambiarlos."""

from __future__ import annotations

import json
import typing

from modular_learning.core.domain import tipos
from modular_learning.core.ports.repositorios import CronogramaRepo


def test_un_typeddict_es_un_dict_normal_y_se_guarda_igual():
    clase: tipos.Clase = {"id": "a1", "tema": "Subredes", "estado": "pendiente"}
    assert type(clase) is dict
    assert json.loads(json.dumps(clase)) == {"id": "a1", "tema": "Subredes", "estado": "pendiente"}


def test_todos_los_campos_son_opcionales():
    for tipo in (tipos.Clase, tipos.Parcial, tipos.Pregunta):
        assert tipo.__required_keys__ == frozenset(), tipo


def test_el_puerto_usa_los_tipos():
    pistas = typing.get_type_hints(CronogramaRepo.obtener_parciales)
    assert pistas["return"] == list[tipos.Parcial]
    pistas = typing.get_type_hints(CronogramaRepo.obtener_detalle_clase)
    assert pistas["return"] is tipos.Clase


def test_campos_conocidos():
    assert {"id", "tema", "fecha", "estado", "fin_parcial"} <= set(tipos.Clase.__annotations__)
    assert set(tipos.Parcial.__annotations__) == {"nombre", "hasta"}
    assert {"enunciado", "opciones", "respuesta_correcta", "tarjeta_id"} <= set(
        tipos.Pregunta.__annotations__
    )


def test_el_puerto_llm_declara_formato_json():
    import inspect

    from modular_learning.core.ports.llm import LLMPort

    assert "formato_json" in inspect.signature(LLMPort.generar_texto).parameters
