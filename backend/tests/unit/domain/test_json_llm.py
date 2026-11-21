"""Parseo tolerante del JSON que devuelve un LLM, compartido por todos los adaptadores."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest

from modular_learning.core.domain.json_llm import parsear_json_tolerante


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ('{"a": 1}', {"a": 1}),
        ('```json\n{"pasos": []}\n```', {"pasos": []}),
        ('Claro, aquí va:\n[{"tema": "OSI"}] espero que sirva', [{"tema": "OSI"}]),
        ('{"\\n clave \\"": {" otra ": 2}}', {"clave": {"otra": 2}}),
    ],
)
def test_extrae_el_json(texto, esperado):
    assert parsear_json_tolerante(texto) == esperado


def test_sin_json_lanza_error():
    with pytest.raises(json.JSONDecodeError):
        parsear_json_tolerante("no hay nada")


def test_el_adaptador_openai_no_carga_el_sdk_de_gemini():
    codigo = (
        "import sys; import modular_learning.infrastructure.llm.openai_compatible; "
        "print('google.genai' in sys.modules)"
    )
    salida = subprocess.run(
        [sys.executable, "-c", codigo], capture_output=True, text=True, check=False
    )
    assert salida.stdout.strip() == "False", salida.stderr
