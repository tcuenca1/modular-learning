"""
`core/` no hace E/S (regla de AGENTS.md): ni `open`, ni `print`, ni `os.walk/listdir/remove/stat`,
ni `os.path.isdir/isfile/exists`, ni `settings`. Lo comprueba sobre el árbol sintáctico, así que un
comentario o un texto que nombre esas funciones no cuenta.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

CORE = Path(__file__).resolve().parents[2] / "src" / "modular_learning" / "core"

LLAMADAS_PROHIBIDAS = {"open", "print"}
ATRIBUTOS_OS = {"walk", "listdir", "remove", "stat", "scandir", "makedirs", "rmdir", "unlink"}
ATRIBUTOS_OS_PATH = {"isdir", "isfile", "exists", "getsize", "getmtime"}


def _infracciones(ruta: Path) -> list[str]:
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
    halladas = []
    for nodo in ast.walk(arbol):
        if (
            isinstance(nodo, ast.Call)
            and isinstance(nodo.func, ast.Name)
            and nodo.func.id in LLAMADAS_PROHIBIDAS
        ):
            halladas.append(f"{nodo.func.id}() en la línea {nodo.lineno}")
        if isinstance(nodo, ast.Attribute):
            base = nodo.value
            if isinstance(base, ast.Name) and base.id == "os" and nodo.attr in ATRIBUTOS_OS:
                halladas.append(f"os.{nodo.attr} en la línea {nodo.lineno}")
            if (
                isinstance(base, ast.Attribute)
                and isinstance(base.value, ast.Name)
                and base.value.id == "os"
                and base.attr == "path"
                and nodo.attr in ATRIBUTOS_OS_PATH
            ):
                halladas.append(f"os.path.{nodo.attr} en la línea {nodo.lineno}")
        if isinstance(nodo, (ast.Import, ast.ImportFrom)):
            nombres = [a.name for a in nodo.names]
            modulo = getattr(nodo, "module", None) or ""
            if "modular_learning.settings" in nombres or modulo == "modular_learning.settings":
                halladas.append(f"import de settings en la línea {nodo.lineno}")
            if modulo == "modular_learning" and "settings" in nombres:
                halladas.append(f"import de settings en la línea {nodo.lineno}")
    return halladas


ARCHIVOS = sorted(CORE.rglob("*.py"))


def test_hay_archivos_que_revisar():
    assert len(ARCHIVOS) > 20


@pytest.mark.parametrize("ruta", ARCHIVOS, ids=lambda p: str(p.relative_to(CORE)))
def test_core_no_hace_entrada_salida(ruta):
    assert _infracciones(ruta) == []


def test_el_detector_encuentra_lo_prohibido(tmp_path):
    malo = tmp_path / "malo.py"
    malo.write_text(
        "import os\nfrom modular_learning import settings\n"
        "print(1)\nopen('x')\nos.walk('.')\nos.path.exists('x')\n"
        "# open('comentario') no cuenta\nTEXTO = 'print(2)'\n",
        encoding="utf-8",
    )
    assert len(_infracciones(malo)) == 5
