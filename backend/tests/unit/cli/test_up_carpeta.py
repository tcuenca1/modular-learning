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


def test_carpeta_llega_al_servicio(monkeypatch, tmp_path):
    servicio = _PluginsRegistra()
    monkeypatch.setattr(
        up.bootstrap, "get_container", lambda: SimpleNamespace(plugins_service=servicio)
    )
    monkeypatch.setattr(
        up.questionary, "select", lambda *a, **k: SimpleNamespace(ask=lambda: "Web (Proyectos)")
    )
    carpeta = tmp_path / "material" / "web" / "tienda"
    carpeta.mkdir(parents=True)
    runner = CliRunner()
    assert runner.invoke(main.app, ["up", "--carpeta", str(carpeta)]).exit_code == 0
    assert runner.invoke(main.app, ["up"]).exit_code == 0
    assert servicio.llamadas == [
        ("Web (Proyectos)", str(carpeta)),
        ("Web (Proyectos)", None),
    ]


def test_snapshot_ya_no_existe():
    import importlib.util

    assert importlib.util.find_spec("modular_learning.apps.cli.commands.snapshot") is None


def test_carpeta_inexistente_avisa_y_no_analiza_otra(monkeypatch, tmp_path):
    # Hallazgo QA-08 de la ronda 3
    servicio = _PluginsRegistra()
    monkeypatch.setattr(
        up.bootstrap, "get_container", lambda: SimpleNamespace(plugins_service=servicio)
    )
    monkeypatch.setattr(
        up.questionary, "select", lambda *a, **k: SimpleNamespace(ask=lambda: "Web (Proyectos)")
    )
    r = CliRunner().invoke(main.app, ["up", "--carpeta", str(tmp_path / "no-existe")])
    assert r.exit_code != 0
    assert "no existe" in r.output
    assert servicio.llamadas == []


def test_carpeta_relativa_se_resuelve_desde_el_directorio_actual(monkeypatch, tmp_path):
    servicio = _PluginsRegistra()
    monkeypatch.setattr(
        up.bootstrap, "get_container", lambda: SimpleNamespace(plugins_service=servicio)
    )
    monkeypatch.setattr(
        up.questionary, "select", lambda *a, **k: SimpleNamespace(ask=lambda: "Web (Proyectos)")
    )
    (tmp_path / "material" / "web").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    assert CliRunner().invoke(main.app, ["up", "--carpeta", "material/web"]).exit_code == 0
    assert servicio.llamadas == [("Web (Proyectos)", str(tmp_path / "material" / "web"))]
