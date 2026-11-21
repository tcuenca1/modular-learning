"""Configuración global de fixtures para pytest."""

from __future__ import annotations

from pathlib import Path

import pytest

# `data/` del repositorio son los datos reales del autor (salvo `data/examples/`): ningún test
# debe escribir ahí. Ver AGENTS.md, regla 2.
DATOS_DEL_REPO = Path(__file__).resolve().parents[2] / "data"


def _contenido_de_datos() -> set[str]:
    if not DATOS_DEL_REPO.is_dir():
        return set()
    return {
        str(p.relative_to(DATOS_DEL_REPO))
        for p in DATOS_DEL_REPO.rglob("*")
        if p.relative_to(DATOS_DEL_REPO).parts[0] != "examples"
    }


@pytest.fixture(autouse=True)
def _hosts_de_prueba(monkeypatch):
    """El TestClient de Starlette usa el host `testserver`; el API solo acepta los configurados."""
    monkeypatch.setenv("ML_HOSTS_PERMITIDOS", "testserver,localhost")


@pytest.fixture(autouse=True)
def _datos_aislados(tmp_path_factory, monkeypatch):
    """
    Cada test empieza con su propia carpeta de datos. Así, un adaptador creado sin almacén
    explícito (p. ej. un plugin) escribe en una carpeta temporal y no en el `data/` real.
    Los tests que necesitan otra la fijan con `monkeypatch.setenv("ML_DATA_DIR", ...)`.
    """
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path_factory.mktemp("datos")))
    monkeypatch.delenv("DATABASE_URL", raising=False)


@pytest.fixture(autouse=True, scope="session")
def _no_tocar_los_datos_reales():
    """Falla la sesión si algún test creó o cambió algo en `data/` fuera de `examples/`."""
    antes = _contenido_de_datos()
    yield
    nuevos = sorted(_contenido_de_datos() - antes)
    assert not nuevos, f"Un test escribió en data/ del repositorio: {nuevos}"
