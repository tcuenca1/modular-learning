"""`ml quiz --materia --cantidad` llega al servicio con esos valores."""

from __future__ import annotations

from types import SimpleNamespace

from typer.testing import CliRunner

from modular_learning.apps.cli import main
from modular_learning.apps.cli.commands import quiz


class _EvaluacionRegistra:
    def __init__(self) -> None:
        self.llamadas: list[tuple[str | None, int]] = []

    def generar_quiz(self, materia=None, cantidad=3):
        self.llamadas.append((materia, cantidad))
        return []


def test_opciones_llegan_al_servicio(monkeypatch):
    servicio = _EvaluacionRegistra()
    monkeypatch.setattr(
        quiz.bootstrap, "get_container", lambda: SimpleNamespace(evaluacion_service=servicio)
    )
    runner = CliRunner()
    r = runner.invoke(main.app, ["quiz", "--materia", "Redes I", "--cantidad", "5"])
    assert r.exit_code == 0, r.output
    r = runner.invoke(main.app, ["quiz"])
    assert r.exit_code == 0, r.output
    assert servicio.llamadas == [("Redes I", 5), (None, 3)]


def test_cantidad_fuera_de_rango_se_rechaza():
    r = CliRunner().invoke(main.app, ["quiz", "--cantidad", "11"])
    assert r.exit_code != 0
