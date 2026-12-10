"""Contrato para la exportación y sincronización de notas en bóvedas (Obsidian)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BovedaNotasPort(ABC):
    """Puerto de integración para la persistencia de resúmenes y notas en la bóveda de Obsidian."""

    @abstractmethod
    def guardar_resumen(
        self, materia: str, tema: str, contenido: str, ruta_boveda: str | None = None
    ) -> bool:
        """Guarda un resumen o guía de estudio en formato Markdown dentro de la bóveda."""

    @abstractmethod
    def guardar_nota(
        self,
        materia: str,
        subcarpeta: str,
        nombre_base: str,
        contenido: str,
        ruta_boveda: str | None = None,
    ) -> str:
        """Guarda una nota Markdown en <bóveda>/<materia>/<subcarpeta> y retorna su ruta absoluta."""

    @abstractmethod
    def actualizar_indice_materia(
        self, materia: str, tema_sanitizado: str, ruta_boveda: str | None = None
    ) -> bool:
        """Actualiza el archivo índice de la asignatura con un enlace bidireccional a la nota."""

    @abstractmethod
    def eliminar_nota(self, ruta: str, ruta_boveda: str | None = None) -> bool:
        """Borra una nota Markdown de la bóveda; solo actúa dentro de ella. False si no existía."""

    @abstractmethod
    def listar_notas(
        self, materia: str | None = None, tipo: str | None = None
    ) -> list[dict[str, Any]]:
        """Lista los metadatos de las notas Markdown persistidas (filtrables por materia y tipo)."""

    @abstractmethod
    def leer_nota(
        self, nota_id: str | None = None, ruta: str | None = None
    ) -> dict[str, Any] | None:
        """Devuelve una nota Markdown con su contenido por `nota_id` o `ruta`, o None si no existe."""

    @abstractmethod
    def actualizar_nota(self, nota_id: str, contenido: str) -> dict[str, Any] | None:
        """Actualiza el contenido Markdown de una nota existente por `nota_id`, o None si no existe."""


__all__ = ["BovedaNotasPort"]
