"""Utilidades de spinner para feedback visual en CLI usando Rich."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from rich.console import Console
from rich.status import Status


class _SpinnerRich:
    """Wrapper ligero sobre `rich.status.Status` con interfaz compatible (`text`, `succeed`, `fail`, `stop`)."""

    def __init__(self, console: Console, texto: str, spinner_style: str) -> None:
        self._console = console
        self._text = texto
        self._status: Status = console.status(texto, spinner=spinner_style)
        self._cerrado = False

    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, nuevo: str) -> None:
        self._text = nuevo
        self._status.update(nuevo)

    def start(self) -> None:
        self._status.start()

    def stop(self) -> None:
        if not self._cerrado:
            self._status.stop()
            self._cerrado = True

    def succeed(self, texto: str | None = None) -> None:
        self.stop()
        self._console.print(f"[green]✓[/green] {texto or self._text}")

    def fail(self, texto: str | None = None) -> None:
        self.stop()
        self._console.print(f"[red]✗[/red] {texto or self._text}")


@contextmanager
def spinner(texto: str = "Procesando...", spinner_style: str = "dots") -> Iterator[_SpinnerRich]:
    """Context manager para mostrar un spinner de consola durante operaciones prolongadas."""
    console = Console()
    sp = _SpinnerRich(console, texto, spinner_style)
    sp.start()
    try:
        yield sp
    except Exception:
        sp.fail(f"Fallo durante: {texto}")
        raise
    else:
        if sp.text == texto:
            sp.succeed()
        else:
            sp.stop()


__all__ = ["spinner"]
