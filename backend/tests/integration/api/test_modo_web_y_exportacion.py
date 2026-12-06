"""Tests del modo web puro (ML_MODO_LOCAL=False), aislamiento de notas y exportación .zip."""

from __future__ import annotations

import io
import zipfile

import pytest
from fastapi.testclient import TestClient

from modular_learning import bootstrap
from modular_learning.apps.api.main import create_app
from modular_learning.apps.api.seguridad import modo_local
from modular_learning.infrastructure.obsidian.boveda_obsidian import BovedaObsidianAdapter
from modular_learning.infrastructure.persistence.almacen import AlmacenArchivos


@pytest.fixture
def cliente_web(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("ML_MODO_LOCAL", raising=False)
    monkeypatch.delenv("ML_EN_NUBE", raising=False)
    monkeypatch.delenv("ML_REQUIERE_ACCESO", raising=False)
    app = create_app(bootstrap.build_container(escribir_en_disco=modo_local))
    return TestClient(app)


def test_modo_local_reglas_de_activacion(monkeypatch):
    monkeypatch.delenv("ML_MODO_LOCAL", raising=False)
    monkeypatch.delenv("ML_EN_NUBE", raising=False)
    monkeypatch.delenv("ML_REQUIERE_ACCESO", raising=False)
    assert modo_local() is False

    monkeypatch.setenv("ML_MODO_LOCAL", "1")
    assert modo_local() is True

    # En la nube siempre queda desactivado
    monkeypatch.setenv("ML_EN_NUBE", "1")
    assert modo_local() is False
    monkeypatch.delenv("ML_EN_NUBE", raising=False)

    # Con cuentas activas siempre queda desactivado
    monkeypatch.setenv("ML_REQUIERE_ACCESO", "1")
    assert modo_local() is False


def test_boveda_solo_almacen_no_toca_disco_externo(tmp_path):
    almacen = AlmacenArchivos(str(tmp_path / "almacen"))
    boveda_externa = tmp_path / "obsidian_prohibido"

    adaptador = BovedaObsidianAdapter(
        ruta_boveda_defecto=str(boveda_externa),
        almacen=lambda: almacen,
        escribir_en_disco=False,
    )

    nota_id = adaptador.guardar_nota("Redes", "Material", "Subredes", "# Apuntes de subredes")
    assert not boveda_externa.exists()
    assert nota_id.endswith(".md")

    ok_resumen = adaptador.guardar_resumen("Redes", "OSPF", "Resumen de OSPF")
    assert ok_resumen is True
    assert not boveda_externa.exists()

    notas = adaptador.listar_notas("Redes")
    assert len(notas) == 2

    leida = adaptador.leer_nota(ruta=nota_id)
    assert leida is not None
    assert "Apuntes de subredes" in leida["contenido"]

    assert adaptador.eliminar_nota(nota_id) is True
    assert len(adaptador.listar_notas("Redes")) == 1


def test_endpoints_locales_bloqueados_en_modo_web_puro(cliente_web):
    cfg = cliente_web.get("/api/config")
    assert cfg.status_code == 200
    datos = cfg.json()
    assert datos["modo_local"] is False
    assert datos["carpeta_material"] == ""
    assert datos["ruta_obsidian"] == ""

    assert (
        cliente_web.post(
            "/api/config",
            json={"carpeta_material": "/tmp", "ruta_obsidian": "/tmp/obs"},
        ).status_code
        == 403
    )
    assert cliente_web.get("/api/plugins").status_code == 403
    assert (
        cliente_web.post(
            "/api/plugins/config",
            json={"clave": "web", "carpeta": "/tmp"},
        ).status_code
        == 403
    )
    assert (
        cliente_web.post(
            "/api/proyectos/ingestar",
            json={"materia": "Redes", "nombre": "Demo", "ruta": "/tmp/demo"},
        ).status_code
        == 403
    )
    assert cliente_web.get("/api/proyectos").json() == {"proyectos": []}
    assert cliente_web.get("/api/proyectos/escanear").json() == {"candidatos": []}
    assert cliente_web.get("/api/material/escanear").json() == {"escaneos": []}
    assert (
        cliente_web.post(
            "/api/material/sincronizar/stream",
            json={"materia": "__todas__"},
        ).status_code
        == 403
    )


def test_exportar_notas_zip_vacio_y_con_filtro(cliente_web):
    # Sin notas devuelve 404 claro
    vacio = cliente_web.get("/api/material/notas/exportar")
    assert vacio.status_code == 404

    # Guardamos notas directamente en el adaptador del contenedor (sin disco externo)
    boveda = cliente_web.app.state.container.boveda_port
    boveda.guardar_nota("Redes", "Material", "Tema1", "# Redes\nContenido 1")
    boveda.guardar_resumen("Redes", "Clase 2", "Resumen clase 2")
    boveda.guardar_nota("Cálculo", "Material", "Limites", "# Límites\nContenido 3")

    # Exportar todas
    res_todas = cliente_web.get("/api/material/notas/exportar")
    assert res_todas.status_code == 200
    assert res_todas.headers["content-type"] == "application/zip"
    assert "notas-modular-learning.zip" in res_todas.headers["content-disposition"]

    with zipfile.ZipFile(io.BytesIO(res_todas.content)) as zf:
        nombres = zf.namelist()
        assert len(nombres) == 3
        assert any(n.startswith("Redes/Material/") and n.endswith("Tema1.md") for n in nombres)
        assert any(n.startswith("Redes/Tutoria/") and n.endswith("Clase_2.md") for n in nombres)
        assert any(n.startswith("Cálculo/Material/") and n.endswith("Limites.md") for n in nombres)

    # Exportar filtrando por asignatura
    res_redes = cliente_web.get("/api/material/notas/exportar", params={"materia": "Redes"})
    assert res_redes.status_code == 200
    assert "notas-redes.zip" in res_redes.headers["content-disposition"]
    with zipfile.ZipFile(io.BytesIO(res_redes.content)) as zf:
        nombres = zf.namelist()
        assert len(nombres) == 2
        assert all(n.startswith("Redes/") for n in nombres)
