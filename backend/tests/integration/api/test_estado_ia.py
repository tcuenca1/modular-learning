"""
El estado de la IA (proveedor, si está configurada y cuota de hoy) lo da el contenedor, y el
`.env` se lee solo desde los puntos de entrada.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import dotenv
from fastapi.testclient import TestClient

from modular_learning import bootstrap, settings
from modular_learning.apps.api.main import create_app
from modular_learning.infrastructure.llm.gestor_llm import EstadoIA

SRC = Path(__file__).resolve().parents[3] / "src" / "modular_learning"


class EstadoIAFijo(EstadoIA):
    def __init__(self) -> None:
        pass

    def resumen(self):
        return {
            "ia_configurada": True,
            "proveedor_ia": "openai",
            "cuota_ia": {"usadas": 3, "limite": 9},
        }


def test_la_configuracion_muestra_el_estado_de_ia_del_contenedor():
    contenedor = bootstrap.build_container()
    contenedor.estado_ia = EstadoIAFijo()
    datos = TestClient(create_app(contenedor)).get("/api/config").json()
    assert datos["ia_configurada"] is True
    assert datos["proveedor_ia"] == "openai"
    assert datos["cuota_ia"] == {"usadas": 3, "limite": 9}


def test_el_estado_usa_el_mismo_contador_que_el_llm():
    contenedor = bootstrap.build_container()
    assert contenedor.estado_ia._contador is contenedor.llm.contador
    assert contenedor.estado_ia.resumen() == {
        "ia_configurada": False,  # los tests nunca ven la clave (conftest)
        "proveedor_ia": "gemini",
        "cuota_ia": None,  # sin cuentas no hay cuota
    }


def test_load_dotenv_solo_se_llama_desde_settings():
    llamadas = [
        str(ruta.relative_to(SRC))
        for ruta in SRC.rglob("*.py")
        if re.search(r"\bload_dotenv\(", ruta.read_text(encoding="utf-8"))
    ]
    assert llamadas == ["settings.py"]


def test_cargar_entorno_lee_el_env_sin_pisar_lo_definido(tmp_path, monkeypatch):
    original = dotenv.main.load_dotenv  # el de verdad (conftest anula `dotenv.load_dotenv`)
    archivo = tmp_path / ".env"
    archivo.write_text("ML_PRUEBA_ENV=del_archivo\nML_PRUEBA_ENV_2=del_archivo\n", encoding="utf-8")
    monkeypatch.setenv("ML_PRUEBA_ENV_2", "de_la_terminal")
    monkeypatch.delenv("ML_PRUEBA_ENV", raising=False)
    monkeypatch.setattr(dotenv, "load_dotenv", lambda: original(archivo))
    settings.cargar_entorno()
    assert os.environ["ML_PRUEBA_ENV"] == "del_archivo"
    assert os.environ["ML_PRUEBA_ENV_2"] == "de_la_terminal"
    monkeypatch.delenv("ML_PRUEBA_ENV")
