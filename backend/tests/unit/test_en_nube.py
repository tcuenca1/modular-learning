"""`ML_EN_NUBE` se lee en un solo sitio (`seguridad.en_nube`) y con los mismos valores que el resto."""

from __future__ import annotations

from pathlib import Path

import pytest

from modular_learning.apps.api.seguridad import en_nube

RAIZ = Path(__file__).resolve().parents[2] / "src" / "modular_learning"


@pytest.mark.parametrize("valor", ["1", "true", "TRUE", " si ", "sí"])
def test_valores_que_activan_la_nube(monkeypatch, valor):
    monkeypatch.setenv("ML_EN_NUBE", valor)
    assert en_nube() is True


@pytest.mark.parametrize("valor", ["", "0", "false", "no", "yes"])
def test_valores_que_no(monkeypatch, valor):
    monkeypatch.setenv("ML_EN_NUBE", valor)
    assert en_nube() is False


def test_nadie_mas_lee_la_variable():
    lectores = [
        str(p.relative_to(RAIZ))
        for p in RAIZ.rglob("*.py")
        if 'getenv("ML_EN_NUBE"' in p.read_text(encoding="utf-8")
    ]
    assert lectores == ["apps/api/seguridad.py"]


def test_la_api_de_config_usa_en_nube(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from modular_learning import bootstrap
    from modular_learning.apps.api.main import create_app

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("ML_REQUIERE_ACCESO", raising=False)
    monkeypatch.setenv("ML_EN_NUBE", "true")
    datos = TestClient(create_app(bootstrap.build_container())).get("/api/config").json()
    assert datos["en_nube"] is True


@pytest.mark.parametrize("valor", ["1", "true", "si", "sí", "yes", "no"])
def test_mismos_valores_que_ml_requiere_acceso(monkeypatch, valor):
    from modular_learning.infrastructure.persistence.almacen import cuentas_activas

    monkeypatch.setenv("ML_EN_NUBE", valor)
    monkeypatch.setenv("ML_REQUIERE_ACCESO", valor)
    assert en_nube() is cuentas_activas()
