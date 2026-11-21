"""Fecha de una clase escrita a mano (hallazgo NOV-03 de la ronda con navegador)."""

from __future__ import annotations

import pytest

from modular_learning.core.domain.cronograma import validar_fecha_clase
from modular_learning.core.domain.errores import DatoInvalido


@pytest.mark.parametrize(
    ("entrada", "salida"),
    [
        ("", ""),
        (None, ""),
        ("  ", ""),
        ("15/03/2026", "15/03/2026"),
        ("5/3/2026", "05/03/2026"),
        ("2026-03-15", "15/03/2026"),
        ("29/02/2028", "29/02/2028"),
    ],
)
def test_fechas_validas(entrada, salida):
    assert validar_fecha_clase(entrada) == salida


@pytest.mark.parametrize(
    ("entrada", "motivo"),
    [
        ("31/02/2026", "no existe"),
        ("31/13/2026", "no existe"),
        ("29/02/2026", "no existe"),
        ("mañana", "formato"),
        ("15-03-2026", "formato"),
        ("15/03/26", "formato"),
    ],
)
def test_fechas_invalidas(entrada, motivo):
    with pytest.raises(DatoInvalido, match=motivo):
        validar_fecha_clase(entrada)
