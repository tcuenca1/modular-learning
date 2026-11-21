"""El evaluador de calidad de la IA (`scripts/evaluar_ia.py`) funciona y detecta respuestas malas."""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pytest

RUTA = Path(__file__).resolve().parents[3] / "scripts" / "evaluar_ia.py"


@pytest.fixture
def evaluador(monkeypatch, tmp_path):
    # El script cambia ML_DATA_DIR; así queda como estaba al terminar
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("ML_REQUIERE_ACCESO", "")
    spec = importlib.util.spec_from_file_location("evaluar_ia", RUTA)
    modulo = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "evaluar_ia", modulo)  # dataclasses lo necesitan
    spec.loader.exec_module(modulo)
    return modulo


def test_con_respuestas_correctas_todo_pasa(evaluador):
    resultados = evaluador.ejecutar(simulado=True)
    assert [r.caso for r in resultados] == [
        "Lectura de sílabo",
        "Cronograma desde el nombre",
        "Tutoría: ruta y primera explicación",
    ]
    assert all(r.ok for r in resultados), [
        (c.nombre, c.detalle) for r in resultados for c in r.comprobaciones if not c.ok
    ]


def test_detecta_un_silabo_mal_leido(evaluador, monkeypatch):
    original = evaluador.IASimulada.generar_json_estructurado

    def mal(self, prompt):
        datos = original(self, prompt)
        if "Sección del Sílabo" not in prompt:
            return datos
        for clase in datos:
            clase["fin_parcial"] = ""  # no detecta los parciales
        datos.append({"fecha": "26/05/2027", "tema": "Examen final", "estado": "pendiente"})
        return datos

    monkeypatch.setattr(evaluador.IASimulada, "generar_json_estructurado", mal)
    silabo = evaluador.ejecutar(simulado=True, solo=["silabo"])[0]
    fallidas = {c.nombre for c in silabo.comprobaciones if not c.ok}
    assert "Las filas que solo son examen no son clases" in fallidas
    assert "Detecta 2 parciales" in fallidas
    assert not silabo.ok


def test_un_caso_que_lanza_no_detiene_los_demas(evaluador, monkeypatch):
    def roto(*_):
        raise RuntimeError("IA caída")

    monkeypatch.setitem(evaluador.CASOS, "cronograma", roto)
    resultados = evaluador.ejecutar(simulado=True)
    assert resultados[1].error == "RuntimeError: IA caída"
    assert resultados[0].ok and resultados[2].ok


def test_con_ia_real_el_env_no_devuelve_la_base_de_datos(evaluador, monkeypatch):
    # Hallazgo: el `.env` se cargaba al importar bootstrap, después de quitar DATABASE_URL, y la
    # evaluación podía escribir en la base de datos del `.env`
    from modular_learning import bootstrap, settings

    monkeypatch.setattr(
        settings, "cargar_entorno", lambda: monkeypatch.setenv("DATABASE_URL", "postgresql://x")
    )
    vistos = {}
    monkeypatch.setattr(
        bootstrap, "build_container", lambda: vistos.setdefault("url", os.getenv("DATABASE_URL"))
    )
    evaluador.preparar(simulado=False)
    assert vistos == {"url": None}
