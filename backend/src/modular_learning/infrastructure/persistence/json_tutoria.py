"""Sesiones de tutoría en curso guardadas en el almacén de la cuenta (`tutoria/sesiones/`)."""

from __future__ import annotations

from typing import Any

from modular_learning.core.ports.tutoria import SesionesTutoriaRepo, id_de_sesion_valido
from modular_learning.infrastructure.persistence.almacen import (
    AlmacenDocumentos,
    DocumentoJson,
    almacen_por_defecto,
)

PREFIJO_SESIONES = "tutoria/sesiones/"


class JsonSesionesTutoriaRepo(SesionesTutoriaRepo):
    """
    Un documento JSON por sesión: `{"actualizada": <segundos>, "sesion": {...}}`. Con login, el
    almacén es el de la cuenta de la petición (`cuentas/<id>/tutoria/sesiones/`), así que otra
    cuenta no puede leer ni borrar la tutoría. `almacen` fija otro (los tests).
    """

    def __init__(self, almacen: AlmacenDocumentos | None = None) -> None:
        self._almacen_fijo = almacen

    def _almacen(self) -> AlmacenDocumentos:
        return self._almacen_fijo or almacen_por_defecto()

    def _documento(self, sesion_id: str) -> DocumentoJson | None:
        if not id_de_sesion_valido(sesion_id):
            return None
        return DocumentoJson(f"{PREFIJO_SESIONES}{sesion_id}.json", almacen=self._almacen())

    def guardar(self, sesion_id: str, datos: dict[str, Any], actualizada: float) -> None:
        documento = self._documento(sesion_id)
        if documento is not None:
            documento.escribir({"actualizada": actualizada, "sesion": datos})

    def cargar(self, sesion_id: str) -> tuple[dict[str, Any], float] | None:
        documento = self._documento(sesion_id)
        if documento is None:
            return None
        guardado = documento.leer(None)
        if not isinstance(guardado, dict) or not isinstance(guardado.get("sesion"), dict):
            return None
        try:
            actualizada = float(guardado.get("actualizada", 0))
        except (TypeError, ValueError):
            actualizada = 0.0
        return guardado["sesion"], actualizada

    def eliminar(self, sesion_id: str) -> None:
        documento = self._documento(sesion_id)
        if documento is not None:
            documento.almacen.eliminar(documento.clave)

    def listar(self) -> list[tuple[str, float]]:
        almacen = self._almacen()
        sesiones: list[tuple[str, float]] = []
        for clave in almacen.listar(PREFIJO_SESIONES):
            sesion_id = clave[len(PREFIJO_SESIONES) :].removesuffix(".json")
            guardado = DocumentoJson(clave, almacen=almacen).leer(None)
            try:
                actualizada = float(guardado.get("actualizada", 0))  # type: ignore[union-attr]
            except (AttributeError, TypeError, ValueError):
                actualizada = 0.0
            sesiones.append((sesion_id, actualizada))
        return sesiones


__all__ = ["PREFIJO_SESIONES", "JsonSesionesTutoriaRepo"]
