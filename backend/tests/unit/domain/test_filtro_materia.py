"""Filtro por asignatura del cuestionario y del repaso (`filtro_materia`, `slug_de_filtro`)."""

from __future__ import annotations

import pytest

from modular_learning.core.domain.materias import (
    NombreMateriaInvalido,
    filtro_materia,
    slug_de_filtro,
)


@pytest.mark.parametrize("vacio", [None, "", "   "])
def test_sin_filtro_acepta_todo(vacio):
    assert slug_de_filtro(vacio) is None
    es_de = filtro_materia(vacio)
    assert es_de("Redes I") and es_de("Cualquier cosa")


def test_compara_por_slug_con_cualquiera_de_los_nombres():
    es_de = filtro_materia("Redes I")
    assert es_de("REDES_I")
    assert es_de("Otra", "redes-i")
    assert not es_de("Redes II")
    assert not es_de("", None)


@pytest.mark.parametrize("hostil", ["???", "!!!", "日本語", "../../", "x" * 81])
def test_texto_sin_slug_o_invalido_es_error_y_no_todas(hostil):
    with pytest.raises(NombreMateriaInvalido):
        slug_de_filtro(hostil)
    with pytest.raises(NombreMateriaInvalido):
        filtro_materia(hostil)


@pytest.mark.parametrize(
    ("nombre", "slug"),
    [
        ("Inglés B1 – Intermedio", "ingles-b1-intermedio"),
        ("Física/Química I", "fisica-quimica-i"),
        ("Cálculo «avanzado»", "calculo-avanzado"),
        ("x" * 80, "x" * 80),
    ],
)
def test_acepta_nombres_del_catalogo_que_no_valdrian_como_nuevos(nombre, slug):
    # Hallazgo QA-01 de la ronda 3: estos nombres pueden llegar al catálogo desde un sílabo
    assert slug_de_filtro(nombre) == slug
    assert filtro_materia(nombre)(slug)
