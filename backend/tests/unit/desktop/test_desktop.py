"""Tests para la App Desktop (entorno, servidor embebido, puente nativo y /api/config/ia)."""

from __future__ import annotations

import os
import urllib.request

from fastapi.testclient import TestClient

from modular_learning import bootstrap
from modular_learning.apps.api.main import create_app
from modular_learning.apps.api.seguridad import modo_local
from modular_learning.apps.desktop.entorno import (
    carpeta_datos_escritorio,
    preparar_entorno_escritorio,
)
from modular_learning.apps.desktop.puente import PuenteEscritorio
from modular_learning.apps.desktop.servidor import ServidorEscritorio, encontrar_puerto_libre


def test_carpeta_datos_respeta_ml_data_dir(tmp_path, monkeypatch):
    destino = tmp_path / "mis_datos"
    monkeypatch.setenv("ML_DATA_DIR", str(destino))
    assert carpeta_datos_escritorio() == destino.resolve()

    creada = preparar_entorno_escritorio()
    assert creada == destino.resolve()
    assert creada.is_dir()
    assert os.environ["ML_MODO_LOCAL"] == "1"
    assert os.environ["ML_EN_NUBE"] == "0"
    assert os.environ["ML_REQUIERE_ACCESO"] == "0"


def test_preparar_entorno_carga_dotenv_de_carpeta_datos(tmp_path, monkeypatch):
    destino = tmp_path / "datos_env"
    destino.mkdir()
    (destino / ".env").write_text("GEMINI_API_KEY=clave-de-prueba-desktop\n", encoding="utf-8")
    monkeypatch.setenv("ML_DATA_DIR", str(destino))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    preparar_entorno_escritorio()
    assert os.environ.get("GEMINI_API_KEY") == "clave-de-prueba-desktop"


def test_servidor_escritorio_arranca_responde_salud_y_detiene(tmp_path, monkeypatch):
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("ML_MODO_LOCAL", "1")
    monkeypatch.delenv("ML_EN_NUBE", raising=False)
    monkeypatch.delenv("ML_REQUIERE_ACCESO", raising=False)

    puerto = encontrar_puerto_libre()
    servidor = ServidorEscritorio(puerto=puerto)
    try:
        url = servidor.iniciar(timeout_segundos=10.0)
        assert url == f"http://127.0.0.1:{puerto}"
        with urllib.request.urlopen(f"{url}/api/salud", timeout=3.0) as resp:
            assert resp.status == 200
    finally:
        servidor.detener(timeout_segundos=5.0)


def test_puente_abrir_externo_valida_esquema(monkeypatch):
    abiertos: list[str] = []
    monkeypatch.setattr(
        "modular_learning.apps.desktop.puente.webbrowser.open",
        lambda u: abiertos.append(u) or True,
    )
    puente = PuenteEscritorio()
    assert puente.abrir_externo("https://github.com/tcuenca1/modular-learning") is True
    assert puente.abrir_externo("http://localhost:8000") is True
    assert puente.abrir_externo("file:///C:/Windows/System32") is False
    assert puente.abrir_externo("javascript:alert(1)") is False
    assert len(abiertos) == 2


def test_config_ia_bloqueado_en_web_y_funciona_en_modo_local(tmp_path, monkeypatch):
    datos = tmp_path / "data"
    monkeypatch.setenv("ML_DATA_DIR", str(datos))
    monkeypatch.delenv("ML_MODO_LOCAL", raising=False)
    monkeypatch.delenv("ML_EN_NUBE", raising=False)
    monkeypatch.delenv("ML_REQUIERE_ACCESO", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    app = create_app(bootstrap.build_container(escribir_en_disco=modo_local))
    cliente = TestClient(app)

    # En modo web puro devuelve 403
    bloqueado = cliente.post(
        "/api/config/ia",
        json={"proveedor": "gemini", "api_key": "secreto-123"},
    )
    assert bloqueado.status_code == 403

    # En modo local guarda en <ML_DATA_DIR>/.env sin devolver la clave
    monkeypatch.setenv("ML_MODO_LOCAL", "1")
    ok = cliente.post(
        "/api/config/ia",
        json={"proveedor": "gemini", "api_key": "secreto-real-xyz"},
    )
    assert ok.status_code == 200
    cuerpo = ok.json()
    assert cuerpo["ok"] is True
    assert cuerpo["ia_configurada"] is True
    assert cuerpo["proveedor_ia"] == "gemini"
    assert "secreto-real-xyz" not in ok.text

    archivo_env = datos / ".env"
    assert archivo_env.is_file()
    assert "GEMINI_API_KEY=secreto-real-xyz" in archivo_env.read_text(encoding="utf-8")
