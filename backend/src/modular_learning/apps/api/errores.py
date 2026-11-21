"""Errores HTTP que no filtran detalles del servidor (rutas absolutas, trazas)."""

from __future__ import annotations

import logging
import re

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from modular_learning.core.domain.errores import (
    Conflicto,
    DatoInvalido,
    DemasiadasSolicitudes,
    ErrorDominio,
    NoEncontrado,
    NoPermitido,
)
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


def error_cliente(e: Exception, status: int | None = None) -> HTTPException:
    """
    Error 4xx con el mensaje de la excepción, sin rutas absolutas; el detalle va al log. Sin
    `status`, un error del dominio usa el código de su familia (404, 409, 422…) y el resto, 400.
    """
    estado = status or estado_error_dominio(e) or 400
    logger.warning("Solicitud rechazada (%s): %s", estado, e)
    excepcion = HTTPException(status_code=estado, detail=sin_rutas(str(e)))
    if isinstance(e, DemasiadasSolicitudes) and estado == 429:
        excepcion.headers = {"Retry-After": str(e.espera_segundos)}
    return excepcion


# Familia de error del dominio → código HTTP. El orden importa: la primera que coincide gana
ESTADOS_DOMINIO: tuple[tuple[type[ErrorDominio], int], ...] = (
    (NoEncontrado, 404),
    (Conflicto, 409),
    (DatoInvalido, 422),
    (NoPermitido, 403),
    (DemasiadasSolicitudes, 429),
)


def estado_error_dominio(e: BaseException) -> int | None:
    """Código HTTP de un error del dominio; None si no es uno de ellos."""
    for familia, estado in ESTADOS_DOMINIO:
        if isinstance(e, familia):
            return estado
    return 400 if isinstance(e, ErrorDominio) else None


def error_dominio(e: ErrorDominio) -> HTTPException:
    """HTTPException de un error del dominio (sin rutas; 429 con `Retry-After`)."""
    return error_cliente(e)


async def _manejar_error_dominio(_request: Request, e: Exception) -> JSONResponse:
    excepcion = error_dominio(e)  # type: ignore[arg-type]
    return JSONResponse(
        {"detail": excepcion.detail}, status_code=excepcion.status_code, headers=excepcion.headers
    )


def registrar_manejadores(app: FastAPI) -> None:
    """
    Manejador central: un error del dominio que llega sin capturar a FastAPI se responde con su
    código (404, 409, 422, 403, 429) en vez de 500. Los routers ya no repiten esa traducción.
    """
    app.add_exception_handler(ErrorDominio, _manejar_error_dominio)


def error_interno(e: Exception) -> HTTPException:
    """
    Error 500 genérico; la excepción completa se registra en el log. Si la IA no está disponible
    es un problema pasajero y se responde 503 con un mensaje que el estudiante puede entender.
    Un error del dominio que llegue aquí (por un `except Exception` del router) conserva su
    código propio.
    """
    if isinstance(e, ErrorDominio):
        return error_dominio(e)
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
    "ESTADOS_DOMINIO",
    "MENSAJE_ERROR_INTERNO",
    "error_cliente",
    "error_dominio",
    "error_interno",
    "estado_error_dominio",
    "mensaje_evento_error",
    "registrar_manejadores",
    "sin_rutas",
]
