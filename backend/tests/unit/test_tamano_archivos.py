"""
Ningún módulo del backend pasa de MAXIMO_LINEAS. Cuando uno crece, se parte por lo que hace (como
`json_repositorios.py`, que se dividió en un archivo por repositorio): un archivo enorme es más
difícil de leer y de revisar, para personas y para agentes.
"""

from __future__ import annotations

from pathlib import Path

PAQUETE = Path(__file__).resolve().parents[2] / "src" / "modular_learning"
MAXIMO_LINEAS = 500


def test_ningun_modulo_pasa_del_maximo():
    largos = {
        str(ruta.relative_to(PAQUETE)): n
        for ruta in PAQUETE.rglob("*.py")
        if (n := len(ruta.read_text(encoding="utf-8").splitlines())) > MAXIMO_LINEAS
    }
    assert largos == {}, f"Parte estos módulos (más de {MAXIMO_LINEAS} líneas): {largos}"


def test_el_paquete_tiene_modulos():
    assert len(list(PAQUETE.rglob("*.py"))) > 50
