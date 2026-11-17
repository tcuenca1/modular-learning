"""La CLI valida el nombre de una asignatura nueva con las mismas reglas que la web."""

from __future__ import annotations

from modular_learning.apps.cli.ui.interaccion import pedir_nueva_asignatura
from modular_learning.core.application.materias import MateriasService
from tests.unit.application.fake_adapters import InMemoryCronogramaRepo, InMemoryMateriaRepo


def _servicio(nombres: list[str]) -> MateriasService:
    return MateriasService(
        materia_repo=InMemoryMateriaRepo(nombres), cronograma_repo=InMemoryCronogramaRepo()
    )


def test_rechaza_nombres_invalidos_hasta_recibir_uno_valido(capsys):
    servicio = _servicio([])
    respuestas = iter(["", "   ", "!!!", "../secreto", "Redes   de Datos"])
    nombre = pedir_nueva_asignatura(servicio, leer=lambda _: next(respuestas))
    assert nombre == "Redes de Datos"
    assert servicio.listar_materias() == ["Redes de Datos"]
    assert capsys.readouterr().out.count("⚠️") == 4


def test_si_ya_existe_usa_la_del_catalogo():
    servicio = _servicio(["Redes de Datos"])
    nombre = pedir_nueva_asignatura(servicio, leer=lambda _: "redes de datos")
    assert nombre == "Redes de Datos"
    assert servicio.listar_materias() == ["Redes de Datos"]
