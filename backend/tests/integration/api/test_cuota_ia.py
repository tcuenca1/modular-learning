"""Cuota diaria de IA por cuenta: el contador, el envoltorio del modelo y su reflejo en la API."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from modular_learning import bootstrap
from modular_learning.apps.api.errores import error_interno
from modular_learning.apps.api.main import create_app
from modular_learning.core.ports.llm import CuotaIAAgotada, LLMAdapterBase
from modular_learning.infrastructure.llm.cuota import (
    CUOTA_DIARIA_POR_DEFECTO,
    ContadorUsoIA,
    LLMConCuota,
    cuota_diaria,
)
from modular_learning.infrastructure.persistence.almacen import en_cuenta


class ModeloFalso(LLMAdapterBase):
    modelo_nombre = "falso"

    def __init__(self):
        self.llamadas = 0

    def generar_texto(self, prompt, contexto_previo=None, formato_json=False):
        self.llamadas += 1
        return "texto"

    def generar_texto_con_archivo(self, archivo_inline, prompt):
        self.llamadas += 1
        return "archivo"

    def generar_json_estructurado(self, prompt):
        self.llamadas += 1
        return {"ok": True}

    def generar_respuesta_stream(self, prompt, contexto_previo=None):
        self.llamadas += 1
        yield "a"
        yield "b"


@pytest.fixture
def con_cuentas(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("ML_REQUIERE_ACCESO", "1")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("ML_CUOTA_IA_DIARIA", "3")
    return tmp_path


def test_cuota_diaria_lee_el_entorno(monkeypatch):
    monkeypatch.delenv("ML_CUOTA_IA_DIARIA", raising=False)
    assert cuota_diaria() == CUOTA_DIARIA_POR_DEFECTO
    monkeypatch.setenv("ML_CUOTA_IA_DIARIA", "abc")
    assert cuota_diaria() == CUOTA_DIARIA_POR_DEFECTO
    monkeypatch.setenv("ML_CUOTA_IA_DIARIA", "0")
    assert cuota_diaria() == 0
    monkeypatch.setenv("ML_CUOTA_IA_DIARIA", "-5")
    assert cuota_diaria() == 0
    monkeypatch.setenv("ML_CUOTA_IA_DIARIA", "40")
    assert cuota_diaria() == 40


def test_cada_consulta_descuenta_y_al_agotarse_no_llega_al_modelo(con_cuentas):
    modelo = ModeloFalso()
    llm = LLMConCuota(modelo)
    with en_cuenta("ana1"):
        assert llm.generar_texto("p", formato_json=True) == "texto"
        assert llm.generar_json_estructurado("p") == {"ok": True}
        assert list(llm.generar_respuesta_stream("p")) == ["a", "b"]
        assert llm.contador.estado() == {"usadas": 3, "limite": 3}
        with pytest.raises(CuotaIAAgotada, match="3 consultas de IA de hoy"):
            llm.generar_texto_con_archivo({}, "p")
        with pytest.raises(CuotaIAAgotada):
            list(llm.generar_respuesta_stream("p"))
    assert modelo.llamadas == 3
    assert llm.modelo_nombre == "falso"  # los atributos del adaptador real siguen accesibles


def test_la_cuota_es_de_cada_cuenta_y_se_reinicia_cada_dia(con_cuentas):
    dia = ["2026-11-17"]
    llm = LLMConCuota(ModeloFalso(), ContadorUsoIA(hoy=lambda: dia[0]))
    with en_cuenta("ana1"):
        for _ in range(3):
            llm.generar_texto("p")
        with pytest.raises(CuotaIAAgotada):
            llm.generar_texto("p")
    with en_cuenta("luis2"):
        llm.generar_texto("p")
        assert llm.contador.estado() == {"usadas": 1, "limite": 3}
    dia[0] = "2026-11-18"
    with en_cuenta("ana1"):
        assert llm.contador.estado() == {"usadas": 0, "limite": 3}
        llm.generar_texto("p")


def test_sin_cuentas_o_con_cuota_cero_no_se_cuenta(con_cuentas, monkeypatch):
    llm = LLMConCuota(ModeloFalso())
    monkeypatch.setenv("ML_CUOTA_IA_DIARIA", "0")
    with en_cuenta("ana1"):
        for _ in range(5):
            llm.generar_texto("p")
        assert llm.contador.estado() is None
    monkeypatch.setenv("ML_CUOTA_IA_DIARIA", "1")
    monkeypatch.setenv("ML_REQUIERE_ACCESO", "")
    for _ in range(5):
        llm.generar_texto("p")  # modo local: sin límite
    assert llm.contador.estado() is None


def test_cuota_agotada_responde_429_con_el_mensaje():
    error = error_interno(CuotaIAAgotada("Ya usaste las 3 consultas de IA de hoy."))
    assert error.status_code == 429 and "consultas de IA de hoy" in error.detail


def test_la_configuracion_informa_del_uso_de_la_cuenta(con_cuentas, monkeypatch):
    monkeypatch.setenv("ML_USUARIO", "admin")
    monkeypatch.setenv("ML_CONTRASENA", "clave-del-administrador-1")
    with TestClient(create_app(bootstrap.build_container())) as c:
        entrada = c.post(
            "/api/auth/login", json={"correo": "admin", "contrasena": "clave-del-administrador-1"}
        )
        assert entrada.status_code == 200
        assert c.get("/api/config").json()["cuota_ia"] == {"usadas": 0, "limite": 3}


def test_sin_login_la_configuracion_no_trae_cuota(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("ML_REQUIERE_ACCESO", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(create_app(bootstrap.build_container())) as c:
        assert c.get("/api/config").json()["cuota_ia"] is None
