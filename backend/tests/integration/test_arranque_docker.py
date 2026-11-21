"""
`deploy/arranque.sh` (el CMD de la imagen sin root) avisa si una carpeta de datos o de notas no
se puede escribir. Se ejecuta como un usuario sin privilegios con `runuser` (necesita root).
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "deploy" / "arranque.sh"

pytestmark = pytest.mark.skipif(
    os.geteuid() != 0 or shutil.which("runuser") is None,
    reason="necesita root y runuser para probar como usuario sin privilegios",
)


def _arrancar(tmp_path: Path, datos: Path, boveda: Path | None) -> subprocess.CompletedProcess:
    binarios = tmp_path / "bin"
    binarios.mkdir(exist_ok=True)
    falso = binarios / "ml-web"
    falso.write_text("#!/bin/sh\necho SERVIDOR-ARRANCADO\n")
    falso.chmod(0o755)
    entorno = {
        "PATH": f"{binarios}:/usr/bin:/bin",
        "ML_DATA_DIR": str(datos),
        "DATABASE_URL": "postgresql://simulado",  # sin sembrar ejemplos
    }
    if boveda is not None:
        entorno["RUTA_OBSIDIAN"] = str(boveda)
    return subprocess.run(
        [shutil.which("runuser") or "runuser", "-u", "nobody", "--", "sh", str(SCRIPT)],
        env=entorno,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def tmp_path():
    """Carpeta temporal que `nobody` puede atravesar (la de pytest es solo de root)."""
    import tempfile

    base = Path(tempfile.mkdtemp(prefix="arranque-"))
    base.chmod(0o755)
    yield base
    shutil.rmtree(base, ignore_errors=True)


def _carpeta(tmp_path: Path, nombre: str, de_nobody: bool) -> Path:
    carpeta = tmp_path / nombre
    carpeta.mkdir()
    if de_nobody:
        shutil.chown(carpeta, user="nobody")
    return carpeta


def test_arranca_si_todo_se_puede_escribir(tmp_path):
    datos = _carpeta(tmp_path, "datos", de_nobody=True)
    boveda = _carpeta(tmp_path, "boveda", de_nobody=True)
    r = _arrancar(tmp_path, datos, boveda)
    assert r.returncode == 0, r.stderr
    assert "SERVIDOR-ARRANCADO" in r.stdout


def test_avisa_si_la_carpeta_de_notas_es_de_root(tmp_path):
    # Hallazgo AT-11 de la ronda 3: solo se comprobaba ML_DATA_DIR
    datos = _carpeta(tmp_path, "datos", de_nobody=True)
    boveda = _carpeta(tmp_path, "boveda", de_nobody=False)
    r = _arrancar(tmp_path, datos, boveda)
    assert r.returncode == 1
    assert f"no puede escribir en {boveda}" in r.stderr
    assert "SERVIDOR-ARRANCADO" not in r.stdout


def test_avisa_si_una_subcarpeta_es_de_root(tmp_path):
    datos = _carpeta(tmp_path, "datos", de_nobody=True)
    (datos / "material").mkdir()  # creada por root, como en un volumen antiguo
    r = _arrancar(tmp_path, datos, None)
    assert r.returncode == 1
    assert "material" in r.stderr
