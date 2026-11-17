"""Registro de actividad para el administrador: accesos, acciones por cuenta y visitas.

Un documento por día en el almacén global (`auth/actividad/AAAA-MM-DD.json`), que se borra a
los 30 días. Guarda lo justo para saber quién entró, cuándo, desde dónde y qué hizo en resumen;
de las visitas a la portada solo se cuenta el número, sin datos de quien visita.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from typing import Any

from modular_learning.infrastructure.persistence.almacen import (
    AlmacenDocumentos,
    DocumentoJson,
    almacen_global,
)

logger = logging.getLogger(__name__)

PREFIJO = "auth/actividad/"
DIAS_CONSERVADOS = 30
MAXIMO_EVENTOS_POR_DIA = 2000  # tope de tamaño ante una avalancha de intentos


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


class RegistroActividad:
    def __init__(
        self,
        almacen: Callable[[], AlmacenDocumentos] = almacen_global,
        ahora: Callable[[], datetime] = _ahora,
    ):
        self._almacen = almacen
        self._ahora = ahora
        self._podado: str = ""

    # ------------------------------------------------------------------ escritura
    def _documento(self, dia: str) -> DocumentoJson:
        return DocumentoJson(f"{PREFIJO}{dia}.json", None, self._almacen())

    def _modificar(self, cambio: Callable[[dict[str, Any]], None]) -> None:
        """Aplica `cambio` al documento de hoy. Un fallo aquí nunca rompe la petición."""
        try:
            dia = self._ahora().date().isoformat()
            documento = self._documento(dia)
            with documento.bloqueo():
                datos = documento.leer({})
                if not isinstance(datos, dict):
                    datos = {}
                cambio(datos)
                documento.escribir(datos)
            if self._podado != dia:
                self._podado = dia
                self._podar(self._ahora().date())
        except Exception as e:  # el registro es auxiliar: se avisa en el log y se sigue
            logger.warning("No se pudo anotar la actividad: %s", e)

    def evento(
        self,
        tipo: str,
        cuenta_id: str = "",
        correo: str = "",
        origen: str = "",
        detalle: str = "",
    ) -> None:
        """Un acceso o cambio de cuenta (inicio de sesión, fallo, registro, salida…)."""
        entrada = {
            "hora": self._ahora().isoformat(timespec="seconds"),
            "tipo": tipo,
            "cuenta_id": cuenta_id,
            "correo": correo[:120],
            "origen": origen[:64],
            "detalle": detalle[:200],
        }

        def cambio(datos: dict[str, Any]) -> None:
            eventos = datos.setdefault("eventos", [])
            if len(eventos) < MAXIMO_EVENTOS_POR_DIA:
                eventos.append(entrada)

        self._modificar(cambio)

    def accion(self, cuenta_id: str, accion: str) -> None:
        """Suma una acción al resumen del día de esa cuenta (p. ej. «Guías creadas»)."""
        if not cuenta_id:
            return

        def cambio(datos: dict[str, Any]) -> None:
            cuenta = datos.setdefault("acciones", {}).setdefault(cuenta_id, {})
            cuenta[accion] = int(cuenta.get(accion, 0)) + 1

        self._modificar(cambio)

    def visita(self) -> None:
        """Una carga de la web sin sesión (portada o acceso). Solo se cuenta."""

        def cambio(datos: dict[str, Any]) -> None:
            datos["visitas"] = int(datos.get("visitas", 0)) + 1

        self._modificar(cambio)

    def _podar(self, hoy: date) -> None:
        limite = (hoy - timedelta(days=DIAS_CONSERVADOS)).isoformat()
        almacen = self._almacen()
        for clave in almacen.listar(PREFIJO):
            dia = clave[len(PREFIJO) :].removesuffix(".json")
            if dia < limite:
                almacen.eliminar(clave)

    # ------------------------------------------------------------------ lectura
    def dias(self, cuantos: int = 7) -> list[dict[str, Any]]:
        """Los últimos `cuantos` días, del más reciente al más antiguo, aunque estén vacíos."""
        hoy = self._ahora().date()
        salida: list[dict[str, Any]] = []
        for atras in range(max(1, min(cuantos, DIAS_CONSERVADOS))):
            dia = (hoy - timedelta(days=atras)).isoformat()
            try:
                datos = self._documento(dia).leer({})
            except Exception:
                datos = {}
            if not isinstance(datos, dict):
                datos = {}
            salida.append(
                {
                    "fecha": dia,
                    "visitas": int(datos.get("visitas", 0)),
                    "eventos": list(reversed(datos.get("eventos", []))),
                    "acciones": datos.get("acciones", {}),
                }
            )
        return salida


__all__ = ["DIAS_CONSERVADOS", "RegistroActividad"]
