"""`ml up --carpeta` pasa la carpeta al servicio (sustituye al antiguo `snapshot.py`)."""

from __future__ import annotations

from types import SimpleNamespace

from typer.testing import CliRunner

from modular_learning.apps.cli import main
from modular_learning.apps.cli.commands import up


class _PluginsRegistra:
    def __init__(self) -> None:
        self.llamadas: list[tuple[str, str | None]] = []

    def actualizar_plugin(self, seleccion, carpeta_override=None):
        self.llamadas.append((seleccion, carpeta_override))
        return "ok"


def test_carpeta_llega_al_servicio(monkeypatch):
    servicio = _PluginsRegistra()
    monkeypatch.setattr(
        up.bootstrap, "get_container", lambda: SimpleNamespace(plugins_service=servicio)
    )
    monkeypatch.setattr(
        up.questionary, "select", lambda *a, **k: SimpleNamespace(ask=lambda: "Web (Proyectos)")
    )
    runner = CliRunner()
    assert runner.invoke(main.app, ["up", "--carpeta", "material/web/tienda"]).exit_code == 0
    assert runner.invoke(main.app, ["up"]).exit_code == 0
    assert servicio.llamadas == [
        ("Web (Proyectos)", "material/web/tienda"),
        ("Web (Proyectos)", None),
    ]


def test_snapshot_ya_no_existe():
    import importlib.util

    assert importlib.util.find_spec("modular_learning.apps.cli.commands.snapshot") is None
