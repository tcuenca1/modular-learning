"""Cuota diaria de IA por cuenta: envuelve al adaptador del modelo y cuenta cada consulta.

Con acceso por cuentas todas comparten la clave de IA del servidor; la cuota impide que una
sola agote el uso de todas. Sin cuentas (modo local) no se cuenta nada.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Iterator
from datetime import datetime, timezone
from typing import Any

from modular_learning.core.ports.llm import CuotaIAAgotada, LLMAdapterBase, MensajeHistorial
from modular_learning.infrastructure.persistence.almacen import (
    AlmacenDocumentos,
    almacen_por_defecto,
    cuenta_actual,
    cuentas_activas,
)

CUOTA_DIARIA_POR_DEFECTO = 100
CLAVE_USO = "uso_ia.json"


def cuota_diaria() -> int:
    """Consultas de IA por cuenta y día (`ML_CUOTA_IA_DIARIA`); 0 la desactiva."""
    try:
        valor = int(os.environ.get("ML_CUOTA_IA_DIARIA", ""))
    except ValueError:
        return CUOTA_DIARIA_POR_DEFECTO
    return max(valor, 0)


def _hoy() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


class ContadorUsoIA:
    """Consultas de IA de la cuenta activa en el día (UTC), guardadas en su propio almacén."""

    def __init__(
        self,
        almacen: Callable[[], AlmacenDocumentos] = almacen_por_defecto,
        limite: Callable[[], int] = cuota_diaria,
        hoy: Callable[[], str] = _hoy,
        al_consumir: Callable[[str], None] | None = None,
    ):
        self._almacen = almacen
        self._limite = limite
        self._hoy = hoy
        self._al_consumir = al_consumir

    @staticmethod
    def aplica() -> bool:
        """Solo se cuenta con cuentas activas y dentro de una petición con sesión."""
        return cuentas_activas() and cuenta_actual() is not None

    def _leer(self, almacen: AlmacenDocumentos) -> int:
        try:
            datos = json.loads(almacen.leer(CLAVE_USO) or "{}")
        except json.JSONDecodeError:
            return 0
        usadas = datos.get("usadas") if datos.get("fecha") == self._hoy() else 0
        return usadas if isinstance(usadas, int) and usadas > 0 else 0

    def estado(self) -> dict[str, int] | None:
        """{"usadas", "limite"} de la cuenta activa; None si la cuota no aplica o está desactivada."""
        limite = self._limite()
        if not self.aplica() or limite <= 0:
            return None
        return {"usadas": self._leer(self._almacen()), "limite": limite}

    def consumir(self) -> None:
        """Anota una consulta; lanza CuotaIAAgotada si la cuenta ya gastó las de hoy."""
        limite = self._limite()
        if not self.aplica() or limite <= 0:
            return
        almacen = self._almacen()
        with almacen.bloquear(CLAVE_USO):
            usadas = self._leer(almacen)
            if usadas >= limite:
                raise CuotaIAAgotada(
                    f"Ya usaste las {limite} consultas de IA de hoy. "
                    "Mañana vuelves a tenerlas; mientras tanto puedes repasar lo que ya generaste."
                )
            almacen.escribir(CLAVE_USO, json.dumps({"fecha": self._hoy(), "usadas": usadas + 1}))
        cuenta = cuenta_actual()
        if self._al_consumir and cuenta:
            self._al_consumir(cuenta)


class LLMConCuota(LLMAdapterBase):
    """El mismo modelo, pero cada consulta descuenta de la cuota diaria de la cuenta activa."""

    def __init__(self, llm: LLMAdapterBase, contador: ContadorUsoIA | None = None):
        self._llm = llm
        self.contador = contador or ContadorUsoIA()

    def generar_texto(
        self, prompt: str, contexto_previo: list[MensajeHistorial] | None = None, **opciones: Any
    ) -> str:
        self.contador.consumir()
        return self._llm.generar_texto(prompt, contexto_previo, **opciones)

    def generar_texto_con_archivo(self, archivo_inline: dict, prompt: str) -> str:
        self.contador.consumir()
        return self._llm.generar_texto_con_archivo(archivo_inline, prompt)

    def generar_json_estructurado(self, prompt: str) -> dict[str, Any]:
        self.contador.consumir()
        return self._llm.generar_json_estructurado(prompt)

    def generar_respuesta_stream(
        self, prompt: str, contexto_previo: list[MensajeHistorial] | None = None
    ) -> Iterator[str]:
        # Generador: la cuota se comprueba al empezar a leer, dentro del manejo de errores del flujo
        self.contador.consumir()
        yield from self._llm.generar_respuesta_stream(prompt, contexto_previo)

    def __getattr__(self, nombre: str) -> Any:
        # Atributos propios del adaptador real (p. ej. el nombre del modelo)
        return getattr(self._llm, nombre)


__all__ = ["CUOTA_DIARIA_POR_DEFECTO", "ContadorUsoIA", "LLMConCuota", "cuota_diaria"]
