"""Comando CLI `ml config`: consulta y configura rutas locales (material y bóveda Obsidian)."""

from __future__ import annotations

import os

import typer
from rich.console import Console
from rich.table import Table

from modular_learning import settings
from modular_learning.bootstrap import get_container
from modular_learning.infrastructure.llm.gestor_llm import ia_configurada, proveedor_ia

console = Console()


def _normalizar_ruta(ruta: str) -> str:
    return os.path.abspath(os.path.expanduser(ruta.strip()))


def _mostrar_tabla(ajustes: dict[str, object]) -> None:
    tabla = Table(title="Configuración local de Modular Learning", show_header=True)
    tabla.add_column("Ajuste", style="cyan", no_wrap=True)
    tabla.add_column("Valor", style="white")
    tabla.add_column("Estado", no_wrap=True)

    carpeta_mat = str(ajustes.get("carpeta_material") or "")
    existe_mat = bool(ajustes.get("carpeta_material_existe"))
    ruta_obs = str(ajustes.get("ruta_obsidian") or "")
    existe_obs = bool(ajustes.get("ruta_obsidian_existe"))
    ia_ok = ia_configurada()

    tabla.add_row("Datos (ML_DATA_DIR)", str(settings.DATA_DIR), "[green]Activo[/green]")
    tabla.add_row(
        "Carpeta de material",
        carpeta_mat or "(sin configurar)",
        "[green]✓ Existe[/green]" if existe_mat else "[yellow]✗ No existe[/yellow]",
    )
    tabla.add_row(
        "Carpeta de notas (Obsidian)",
        ruta_obs or "(sin configurar)",
        "[green]✓ Existe[/green]" if existe_obs else "[yellow]✗ No existe[/yellow]",
    )
    tabla.add_row(
        "Proveedor de IA",
        proveedor_ia(),
        "[green]✓ Configurada[/green]" if ia_ok else "[yellow]✗ Falta clave en .env[/yellow]",
    )
    console.print(tabla)


def run(material: str | None = None, obsidian: str | None = None) -> None:
    """Muestra o actualiza la configuración local de carpetas desde la terminal."""
    servicio = get_container().configuracion_service
    actual = servicio.obtener_ajustes()

    if material is None and obsidian is None:
        _mostrar_tabla(actual)
        console.print(
            "\n[dim]Para cambiar rutas:[/dim] "
            "[bold]ml config --material <ruta> --obsidian <ruta>[/bold]"
        )
        return

    nueva_material = (
        _normalizar_ruta(material)
        if material is not None
        else str(actual.get("carpeta_material") or "")
    )
    nueva_obsidian = (
        _normalizar_ruta(obsidian)
        if obsidian is not None
        else str(actual.get("ruta_obsidian") or "")
    )

    try:
        guardada = servicio.guardar_ajustes(nueva_material, nueva_obsidian)
    except (FileNotFoundError, ValueError) as exc:
        console.print(f"[red]❌ {exc}[/red]")
        raise typer.Exit(code=1) from exc

    console.print("[green]✓ Configuración local guardada correctamente.[/green]")
    _mostrar_tabla(guardada)


__all__ = ["run"]
