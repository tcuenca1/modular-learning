"""Tests de integración para los endpoints /api/sync (exportar, importar y aislamiento)."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient


def _entrar(cliente: TestClient, correo: str, contrasena: str) -> None:
    resp = cliente.post("/api/auth/login", json={"correo": correo, "contrasena": contrasena})
    assert resp.status_code == 200, resp.text


def test_sync_exportar_e_importar_aisla_cuentas_y_rechaza_claves_prohibidas(tmp_path, monkeypatch):
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("ML_REQUIERE_ACCESO", "1")
    monkeypatch.setenv("ML_REGISTRO_ABIERTO", "1")
    monkeypatch.setenv("ML_USUARIO", "uno@ejemplo.local")
    monkeypatch.setenv("ML_CONTRASENA", "ClaveSegura123!")

    from modular_learning.apps.api.main import create_app

    app = create_app()
    with TestClient(app) as cliente_a, TestClient(app) as cliente_b:
        # Sin sesión no se puede exportar ni importar
        assert cliente_a.get("/api/sync/exportar").status_code == 401

        _entrar(cliente_a, "uno@ejemplo.local", "ClaveSegura123!")
        reg = cliente_b.post(
            "/api/auth/registro",
            json={
                "correo": "dos@ejemplo.local",
                "nombre": "Dos",
                "contrasena": "OtraClaveSegura123!",
            },
        )
        assert reg.status_code == 201, reg.text

        # Cuenta A importa una asignatura y un cronograma
        materias_a = json.dumps([{"slug": "redes", "nombre": "Redes", "carpeta": ""}])
        crono_a = json.dumps([{"id": "c1", "tema": "OSI", "estado": "pendiente"}])
        imp = cliente_a.post(
            "/api/sync/importar",
            json={
                "documentos": {
                    "config/materias.json": materias_a,
                    "schedules/redes_cronograma.json": crono_a,
                },
                "modo": "fusionar",
            },
        )
        assert imp.status_code == 200
        assert imp.json()["escritos"] == 2

        # Cuenta A ve sus documentos al exportar; cuenta B no ve nada de A
        exp_a = cliente_a.get("/api/sync/exportar").json()
        exp_b = cliente_b.get("/api/sync/exportar").json()
        assert "config/materias.json" in exp_a["documentos"]
        assert "schedules/redes_cronograma.json" in exp_a["documentos"]
        assert exp_b["documentos"] == {}

        # Rechazo estricto (422) de claves no permitidas (secretos o traversal)
        malo = cliente_a.post(
            "/api/sync/importar",
            json={"documentos": {"config/ajustes.json": "{}"}, "modo": "fusionar"},
        )
        assert malo.status_code == 422

        traversal = cliente_a.post(
            "/api/sync/importar",
            json={"documentos": {"../cuentas/otro.json": "{}"}, "modo": "fusionar"},
        )
        assert traversal.status_code == 422

        # Rechazo (422) si config/materias.json no es una lista JSON válida
        materias_roto = cliente_a.post(
            "/api/sync/importar",
            json={"documentos": {"config/materias.json": "{roto"}, "modo": "fusionar"},
        )
        assert materias_roto.status_code == 422

        # Rechazo (422) si supera el tope de 500 documentos en una sola petición
        demasiados = {f"notas/doc_{i}.md": "x" for i in range(501)}
        dos = cliente_a.post(
            "/api/sync/importar",
            json={"documentos": demasiados, "modo": "fusionar"},
        )
        assert dos.status_code == 422


def test_cliente_sync_exige_https_en_servidores_remotos():
    import pytest

    from modular_learning.infrastructure.sync.cliente_nube import (
        ErrorSyncNube,
        _normalizar_url_servidor,
    )

    assert _normalizar_url_servidor("http://127.0.0.1:8017/") == "http://127.0.0.1:8017"
    assert _normalizar_url_servidor("https://mi-app.onrender.com/") == "https://mi-app.onrender.com"
    with pytest.raises(ErrorSyncNube, match="HTTPS"):
        _normalizar_url_servidor("http://mi-app.onrender.com")
