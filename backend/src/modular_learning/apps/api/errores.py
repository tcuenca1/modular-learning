"""Errores HTTP que no filtran detalles del servidor (rutas absolutas, trazas)."""

from __future__ import annotations

import logging
import re

from fastapi import HTTPException

from modular_learning.core.ports.llm import CuotaIAAgotada, LLMNoDisponible

logger = logging.getLogger("modular_learning.api")

MENSAJE_ERROR_INTERNO = "Ocurrió un error interno. Revisa el registro del servidor."

# Un trozo de ruta no lleva espacios ni comillas; los siguientes trozos separados por un espacio
# siguen siendo de la ruta si contienen una barra («Mis documentos\\x.pdf»)
_TROZO = r"[^\s'\"`<>|]"
_RUTA_WINDOWS = re.compile(rf"[A-Za-z]:[\\/]{_TROZO}*(?: {_TROZO}*\\{_TROZO}*)*")
_RUTA_POSIX = re.compile(
    rf"(?<![\w.:])/(?:[^\s/'\"`<>|]+/)+{_TROZO}*(?: [^\s/'\"`<>|]+/{_TROZO}*)*"
)
# Signos que cierran la frase y no forman parte de la ruta
_CIERRE = ".,;:)]}»!?"


def _reemplazar(coincidencia: re.Match[str]) -> str:
    ruta = coincidencia.group(0)
    recortada = ruta.rstrip(_CIERRE)
    return "<ruta>" + ruta[len(recortada) :]


def sin_rutas(texto: str) -> str:
    """
    Sustituye las rutas absolutas (Windows o POSIX) de un mensaje por «<ruta>» y deja el resto
    del mensaje intacto, incluida la puntuación que sigue a la ruta.
    """
    return _RUTA_POSIX.sub(_reemplazar, _RUTA_WINDOWS.sub(_reemplazar, texto))


def error_cliente(e: Exception, status: int = 400) -> HTTPException:
    """Error 4xx con el mensaje de la excepción, sin rutas absolutas; el detalle va al log."""
    logger.warning("Solicitud rechazada (%s): %s", status, e)
    return HTTPException(status_code=status, detail=sin_rutas(str(e)))


def error_interno(e: Exception) -> HTTPException:
    """
    Error 500 genérico; la excepción completa se registra en el log. Si la IA no está disponible
    es un problema pasajero y se responde 503 con un mensaje que el estudiante puede entender.
    """
    if isinstance(e, CuotaIAAgotada):
        return HTTPException(status_code=429, detail=str(e))
    if isinstance(e, LLMNoDisponible):
        logger.warning("IA no disponible: %s", e)
        return HTTPException(status_code=503, detail=str(e))
    logger.error("Error interno: %s", e, exc_info=e)
    return HTTPException(status_code=500, detail=MENSAJE_ERROR_INTERNO)


def mensaje_evento_error(e: Exception) -> str:
    """Texto para un evento SSE de error: genérico, con el detalle en el log."""
    if isinstance(e, LLMNoDisponible):
        logger.warning("IA no disponible en un flujo de eventos: %s", e)
        return str(e)
    logger.error("Error en un flujo de eventos: %s", e, exc_info=e)
    return MENSAJE_ERROR_INTERNO


__all__ = [
    "MENSAJE_ERROR_INTERNO",
    "error_cliente",
    "error_interno",
    "mensaje_evento_error",
    "sin_rutas",
]
