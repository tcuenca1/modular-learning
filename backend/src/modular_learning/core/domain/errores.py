"""Familias de errores del dominio.

Cada excepción propia hereda de una de estas familias; la API las traduce a HTTP en un solo sitio
(`apps/api/errores.py`) en lugar de repetir `try/except` en cada router. Siguen heredando de
`ValueError` o `LookupError` para que el código que ya las capturaba así siga funcionando.
El mensaje debe poder leerlo el estudiante.
"""

from __future__ import annotations


class ErrorDominio(Exception):
    """Base de los errores previstos del dominio (no son fallos del servidor)."""


class DatoInvalido(ErrorDominio, ValueError):
    """Un dato no cumple las reglas (nombre vacío, demasiado largo…). En la API: 422."""


class NoEncontrado(ErrorDominio, LookupError):
    """Lo pedido no existe (asignatura, clase, guía, cuenta…). En la API: 404."""


class Conflicto(ErrorDominio, ValueError):
    """Choca con algo que ya existe (nombre duplicado…). En la API: 409."""


class NoPermitido(ErrorDominio):
    """La operación no está permitida en este estado (registro cerrado…). En la API: 403."""


class DemasiadasSolicitudes(ErrorDominio):
    """Hay que esperar `espera_segundos` antes de volver a intentarlo. En la API: 429."""

    def __init__(self, mensaje: str, espera_segundos: int):
        super().__init__(mensaje)
        self.espera_segundos = espera_segundos


__all__ = [
    "Conflicto",
    "DatoInvalido",
    "DemasiadasSolicitudes",
    "ErrorDominio",
    "NoEncontrado",
    "NoPermitido",
]
