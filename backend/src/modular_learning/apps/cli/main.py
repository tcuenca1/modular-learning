"""Punto de entrada principal para la interfaz de línea de comandos (CLI) de Modular Learning."""

from __future__ import annotations

import os
import sys
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as version_paquete

import typer
from rich.console import Console

app = typer.Typer(
    add_completion=False,
    help=(
        "Modular Learning CLI (ml) — herramienta local de terminal para sílabos, "
        "ingesta hacia Obsidian, tutoría, cuestionarios y plugins prácticos."
    ),
)
console = Console()

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def _version_actual() -> str:
    try:
        return version_paquete("modular-learning")
    except PackageNotFoundError:
        return "desarrollo"


def _callback_version(mostrar: bool) -> None:
    if mostrar:
        console.print(f"modular-learning {_version_actual()}")
        raise typer.Exit()


def _ejecutar_tutoria() -> None:
    from modular_learning.apps.cli.commands import init

    init.run()


def _ejecutar_silabo(ruta: str | None = None) -> None:
    from modular_learning.apps.cli.commands import es

    es.run(ruta=ruta)


def _ejecutar_ingestar() -> None:
    from modular_learning.apps.cli.commands import im

    im.run()


def _ejecutar_plugins(carpeta: str | None) -> None:
    from modular_learning.apps.cli.commands import up

    if carpeta is not None:
        carpeta = os.path.abspath(os.path.expanduser(carpeta))  # relativa al directorio actual
        if not os.path.isdir(carpeta):
            console.print(f"[red]❌ La carpeta no existe: {carpeta}[/red]")
            raise typer.Exit(code=1)
    up.run(carpeta=carpeta)


@app.command("tutoria")
def cmd_tutoria() -> None:
    """Inicia la sesión de tutoría interactiva personalizada (alias: init)."""
    _ejecutar_tutoria()


@app.command("init", hidden=True)
def cmd_init() -> None:
    """Alias corto de `ml tutoria`."""
    _ejecutar_tutoria()


@app.command("silabo")
def cmd_silabo(
    ruta: str | None = typer.Argument(
        None, help="Ruta a un archivo o carpeta de sílabos (si se omite, se pide en consola)."
    ),
) -> None:
    """Extrae cronogramas de sílabos desde archivos o carpetas (alias: es)."""
    _ejecutar_silabo(ruta)


@app.command("es", hidden=True)
def cmd_es(
    ruta: str | None = typer.Argument(
        None, help="Ruta a un archivo o carpeta de sílabos (si se omite, se pide en consola)."
    ),
) -> None:
    """Alias corto de `ml silabo`."""
    _ejecutar_silabo(ruta)


@app.command("ingestar")
def cmd_ingestar() -> None:
    """Ingesta material de estudio multimodal hacia tu bóveda de Obsidian (alias: im)."""
    _ejecutar_ingestar()


@app.command("im", hidden=True)
def cmd_im() -> None:
    """Alias corto de `ml ingestar`."""
    _ejecutar_ingestar()


@app.command("quiz")
def cmd_quiz(
    materia: str | None = typer.Option(
        None, "--materia", "-m", help="Solo preguntas de esta asignatura (por defecto, todas)."
    ),
    cantidad: int = typer.Option(
        3, "--cantidad", "-n", min=1, max=10, help="Número de preguntas nuevas (1 a 10)."
    ),
) -> None:
    """Motor de recuerdo activo: cuestionario interactivo de temas completados."""
    from modular_learning.apps.cli.commands import quiz

    quiz.run(materia=materia, cantidad=cantidad)


@app.command("stats")
def cmd_stats() -> None:
    """Muestra el resumen de progreso académico y plugins activos."""
    from modular_learning.apps.cli.commands import stats

    stats.run()


@app.command("plugins")
def cmd_plugins(
    carpeta: str | None = typer.Option(
        None,
        "--carpeta",
        "-c",
        help="Analiza esta carpeta (dentro de la de material) en vez de la configurada.",
    ),
) -> None:
    """Actualiza e inspecciona plugins prácticos locales: Cisco, Web, Node-RED (alias: up)."""
    _ejecutar_plugins(carpeta)


@app.command("up", hidden=True)
def cmd_up(
    carpeta: str | None = typer.Option(
        None,
        "--carpeta",
        "-c",
        help="Analiza esta carpeta (dentro de la de material) en vez de la configurada.",
    ),
) -> None:
    """Alias corto de `ml plugins`."""
    _ejecutar_plugins(carpeta)


@app.command("config")
def cmd_config(
    material: str | None = typer.Option(
        None, "--material", help="Ruta local de la carpeta con tu material de clase."
    ),
    obsidian: str | None = typer.Option(
        None, "--obsidian", help="Ruta local de tu bóveda de Obsidian / carpeta de notas."
    ),
) -> None:
    """Muestra o configura las rutas locales (material y bóveda Obsidian) desde terminal."""
    from modular_learning.apps.cli.commands import config

    config.run(material=material, obsidian=obsidian)


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: bool = typer.Option(
        False,
        "--version",
        "-V",
        callback=_callback_version,
        is_eager=True,
        help="Muestra la versión instalada de Modular Learning y sale.",
    ),
) -> None:
    """Modular Learning CLI (ml)."""
    _ = version
    if ctx.invoked_subcommand is None:
        console.print("[bold cyan]🎓 Modular Learning CLI (ml)[/bold cyan]")
        console.print("Usa [bold yellow]ml --help[/bold yellow] para ver los comandos disponibles.")


if __name__ == "__main__":
    app()
