"""Pruebas de integración para edición e importación de notas y endpoints de actualización."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from modular_learning.apps.api.main import app


@pytest.fixture
def cliente_notas(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("ML_MODO_LOCAL", "0")
    monkeypatch.delenv("ML_EN_NUBE", raising=False)
    monkeypatch.delenv("ML_REQUIERE_ACCESO", raising=False)
    app.state.container = None
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        yield client
    app.state.container = None


def test_importar_md_y_editar_nota_sin_ia(cliente_notas: TestClient) -> None:
    contenido_inicial = "# Apuntes de Redes\n\nContenido original."
    res_imp = cliente_notas.post(
        "/api/material/notas/importar",
        data={"materia": "Redes"},
        files={"archivo": ("apuntes_ospf.md", contenido_inicial.encode("utf-8"), "text/markdown")},
    )
    assert res_imp.status_code == 200
    datos = res_imp.json()
    assert datos["importadas"] == 1
    assert datos["omitidas"] == 0
    assert "Redes" in datos["materias"]

    # Re-importar el mismo archivo sin sobrescribir lo omite
    res_dup = cliente_notas.post(
        "/api/material/notas/importar",
        data={"materia": "Redes"},
        files={"archivo": ("apuntes_ospf.md", contenido_inicial.encode("utf-8"), "text/markdown")},
    )
    assert res_dup.status_code == 200
    assert res_dup.json()["importadas"] == 0
    assert res_dup.json()["omitidas"] == 1

    # Listar notas y editar la nota importada
    notas = cliente_notas.get("/api/material/notas?materia=Redes").json()["notas"]
    assert len(notas) == 1
    nota_id = notas[0]["id"]

    nuevo_contenido = "# Apuntes de Redes\n\nContenido actualizado con $O(n)$."
    res_put = cliente_notas.put(
        "/api/material/notas",
        json={"id": nota_id, "contenido": nuevo_contenido},
    )
    assert res_put.status_code == 200
    assert res_put.json()["contenido"] == nuevo_contenido

    # Leer de nuevo confirma persistencia
    res_ver = cliente_notas.get("/api/material/notas/ver", params={"id": nota_id})
    assert res_ver.status_code == 200
    assert res_ver.json()["contenido"] == nuevo_contenido

    # Nota inexistente retorna 404
    res_404 = cliente_notas.put(
        "/api/material/notas",
        json={"id": "no/existe/nota.md", "contenido": "x"},
    )
    assert res_404.status_code == 404


def test_importar_zip_respeta_estructura_y_filtra_rutas_inseguras(
    cliente_notas: TestClient,
) -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("Fisica/Material/cinematica.md", "# Cinemática\nMRU")
        zf.writestr("Fisica/Tutoria/sesion_leyes.md", "# Leyes de Newton")
        zf.writestr("__MACOSX/Fisica/._basura.md", "ignorar")
        zf.writestr("../escape.md", "no importar")
        zf.writestr("archivo_plano.txt", "no es markdown")

    res = cliente_notas.post(
        "/api/material/notas/importar",
        files={"archivo": ("respaldo.zip", buf.getvalue(), "application/zip")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["importadas"] == 2
    assert body["omitidas"] == 0
    assert "Fisica" in body["materias"]

    notas = cliente_notas.get("/api/material/notas?materia=Fisica").json()["notas"]
    tipos = {n["tipo"] for n in notas}
    assert tipos == {"material", "tutoria"}


def test_actualizacion_desactivada_en_modo_web(cliente_notas: TestClient) -> None:
    res = cliente_notas.get("/api/config/actualizacion")
    assert res.status_code == 200
    assert res.json()["disponible"] is False

    res_inst = cliente_notas.post("/api/config/actualizacion/instalar")
    assert res_inst.status_code == 403


def test_actualizacion_en_modo_local_consulta_actualizador(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("ML_MODO_LOCAL", "1")
    monkeypatch.delenv("ML_EN_NUBE", raising=False)
    monkeypatch.delenv("ML_REQUIERE_ACCESO", raising=False)

    from modular_learning.apps.api.routers import config as config_router

    monkeypatch.setattr(
        config_router,
        "comprobar_actualizacion",
        lambda version_actual, forzar=False: {
            "disponible": True,
            "version_actual": version_actual,
            "version_nueva": "9.9.9",
            "descarga_url": "https://github.com/tcuenca1/modular-learning/releases/download/v9.9.9/ModularLearning-Setup.exe",
        },
    )

    app.state.container = None
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        res: Any = client.get("/api/config/actualizacion")
        assert res.status_code == 200
        assert res.json()["disponible"] is True
        assert res.json()["version_nueva"] == "9.9.9"
    app.state.container = None
