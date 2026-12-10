"""Pruebas unitarias para la alineación multi-clase y de asignatura completa."""

from __future__ import annotations

import json
from typing import Any

from modular_learning.core.domain.alineador_curricular import (
    aplicar_asignacion,
    asignar_a_toda_la_asignatura,
    asignar_material_a_clase,
    muestrear_contenido,
)
from modular_learning.core.ports.llm import LLMPort


class _FakeLLMTexto(LLMPort):
    def __init__(self, respuesta: dict[str, Any]) -> None:
        self.respuesta = respuesta
        self.llamadas = 0
        self.ultimo_prompt = ""

    def generar_texto(self, prompt: str, **kwargs: Any) -> str:
        self.llamadas += 1
        self.ultimo_prompt = prompt
        return json.dumps(self.respuesta, ensure_ascii=False)

    def generar_json_estructurado(self, prompt: str, **kwargs: Any) -> dict[str, Any]:
        self.llamadas += 1
        self.ultimo_prompt = prompt
        return dict(self.respuesta)

    def generar_texto_con_archivo(self, archivo: Any, prompt: str, **kwargs: Any) -> str:
        return ""

    def iniciar_chat(self, historial: list[dict[str, Any]] | None = None) -> Any:
        return None

    def generar_respuesta_stream(self, chat: Any, mensaje: str) -> Any:
        return iter(())


def _clases_ejemplo() -> list[dict[str, Any]]:
    return [
        {"id": "c1", "tema": "Introducción y modelo OSI", "contenido": "Capas OSI"},
        {"id": "c2", "tema": "Direccionamiento IPv4 y subredes", "contenido": "VLSM y CIDR"},
        {"id": "c3", "tema": "Enrutamiento dinámico OSPF", "contenido": "Áreas OSPF"},
        {"id": "c4", "tema": "Seguridad y ACLs", "contenido": "ACLs estándar y extendidas"},
    ]


def test_muestrear_contenido_incluye_encabezados_inicio_medio_y_final() -> None:
    bloque_inicio = "# Unidad 1: Fundamentos\n" + ("inicio " * 400)
    bloque_medio = "\n## Unidad 2: Subredes VLSM\n" + ("medio " * 400)
    bloque_final = "\n## Unidad 4: Seguridad ACLs\n" + ("final " * 400)
    doc = bloque_inicio + bloque_medio + bloque_final

    extracto = muestrear_contenido(doc)

    assert "ÍNDICE DE SECCIONES" in extracto
    assert "# Unidad 1: Fundamentos" in extracto
    assert "## Unidad 2: Subredes VLSM" in extracto
    assert "## Unidad 4: Seguridad ACLs" in extracto
    assert "INICIO DEL MATERIAL:" in extracto
    assert "PARTE MEDIA DEL MATERIAL:" in extracto
    assert "FINAL DEL MATERIAL:" in extracto


def test_asignar_material_toda_la_asignatura_vincula_todas_las_clases() -> None:
    clases = _clases_ejemplo()
    llm = _FakeLLMTexto(
        {
            "alcance": "toda_la_asignatura",
            "clase_asignada": 1,
            "peso_afinidad": 95,
            "clases_asignadas": [
                {"clase": 1, "peso_afinidad": 95, "subtemas": ["OSI"]},
                {"clase": 4, "peso_afinidad": 85, "subtemas": ["ACL"]},
            ],
            "justificacion": "Diapositivas completas del semestre.",
            "subtemas_a_incorporar": ["Guía general"],
        }
    )

    res = asignar_material_a_clase(clases, "# Todo el curso", "curso_completo.pptx", llm)

    assert res["alcance"] == "toda_la_asignatura"
    assert res["asignado"] is True
    for c in clases:
        assert "curso_completo.pptx" in c["materiales_asociados"]
        assert "Guía general" in c["subtemas_adicionales"]
    assert "OSI" in clases[0]["subtemas_adicionales"]
    assert "ACL" in clases[3]["subtemas_adicionales"]


def test_asignar_material_varias_clases_filtra_por_umbral() -> None:
    clases = _clases_ejemplo()
    llm = _FakeLLMTexto(
        {
            "alcance": "varias_clases",
            "clase_asignada": 2,
            "peso_afinidad": 92,
            "clases_asignadas": [
                {"clase": 2, "peso_afinidad": 92, "subtemas": ["VLSM"]},
                {"clase": 3, "peso_afinidad": 78, "subtemas": ["OSPF área 0"]},
                {"clase": 4, "peso_afinidad": 30, "subtemas": ["Irrelevante"]},
            ],
            "justificacion": "Cubre direccionamiento y enrutamiento.",
            "subtemas_a_incorporar": [],
        }
    )

    res = asignar_material_a_clase(clases, "contenido", "parcial1.pptx", llm)

    assert res["alcance"] == "varias_clases"
    assert res["asignado"] is True
    assert len(res["clases_asignadas"]) == 2
    assert "materiales_asociados" not in clases[0]
    assert "parcial1.pptx" in clases[1]["materiales_asociados"]
    assert "VLSM" in clases[1]["subtemas_adicionales"]
    assert "parcial1.pptx" in clases[2]["materiales_asociados"]
    assert "OSPF área 0" in clases[2]["subtemas_adicionales"]
    assert "materiales_asociados" not in clases[3]


def test_retrocompatibilidad_con_respuesta_antigua_una_clase() -> None:
    clases = _clases_ejemplo()
    llm = _FakeLLMTexto(
        {
            "clase_asignada": 3,
            "peso_afinidad": 88,
            "justificacion": "Trata sobre OSPF.",
            "subtemas_a_incorporar": ["LSA"],
        }
    )

    res = asignar_material_a_clase(clases, "OSPF", "ospf.pdf", llm)

    assert res["alcance"] == "clase"
    assert res["asignado"] is True
    assert res["clase_asignada"] == 3
    assert "ospf.pdf" in clases[2]["materiales_asociados"]
    assert "LSA" in clases[2]["subtemas_adicionales"]
    assert "materiales_asociados" not in clases[0]


def test_asignar_a_toda_la_asignatura_manual_sin_llm() -> None:
    clases = _clases_ejemplo()
    res = asignar_a_toda_la_asignatura(clases, "diapositivas_semestre.pptx")

    assert res["alcance"] == "toda_la_asignatura"
    assert res["asignado"] is True
    assert all("diapositivas_semestre.pptx" in c["materiales_asociados"] for c in clases)

    # Aplicar sobre una copia fresca reproduce el resultado
    copia = _clases_ejemplo()
    assert aplicar_asignacion(copia, res, "diapositivas_semestre.pptx") is True
    assert all("diapositivas_semestre.pptx" in c["materiales_asociados"] for c in copia)
