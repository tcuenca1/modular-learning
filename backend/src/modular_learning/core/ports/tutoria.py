"""Puerto de persistencia de las sesiones de tutoría en curso."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class SesionesTutoriaRepo(ABC):
    """
    Guarda las tutorías en curso de la cuenta actual para retomarlas tras un reinicio.

    Trabaja con la forma serializable de la sesión (`SesionTutoria.a_dict()`) y la hora de su
    última actividad (segundos desde la época). Un identificador no válido (vacío, de más de 64
    caracteres o no alfanumérico) no toca el almacenamiento: `cargar` devuelve None y `guardar` y
    `eliminar` no hacen nada.
    """

    @abstractmethod
    def guardar(self, sesion_id: str, datos: dict[str, Any], actualizada: float) -> None:
        """Guarda (o sustituye) la sesión con su hora de última actividad."""

    @abstractmethod
    def cargar(self, sesion_id: str) -> tuple[dict[str, Any], float] | None:
        """La sesión guardada y su hora de última actividad; None si no existe o está dañada."""

    @abstractmethod
    def eliminar(self, sesion_id: str) -> None:
        """Borra la sesión guardada (no falla si no existe)."""

    @abstractmethod
    def listar(self) -> list[tuple[str, float]]:
        """Identificador y hora de última actividad de cada sesión guardada."""


def id_de_sesion_valido(sesion_id: str) -> bool:
    """Los identificadores son alfanuméricos y cortos (los genera la API con `uuid4().hex`)."""
    return bool(sesion_id) and len(sesion_id) <= 64 and sesion_id.isalnum()


__all__ = ["SesionesTutoriaRepo", "id_de_sesion_valido"]
