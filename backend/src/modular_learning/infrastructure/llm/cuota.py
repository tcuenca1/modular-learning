"""Cuota diaria de IA por cuenta: envuelve al adaptador del modelo y cuenta cada consulta.

Con acceso por cuentas todas comparten la clave de IA del servidor; la cuota impide que una
sola agote el uso de todas. El administrador tiene un límite propio más amplio y puede ajustar
ambos límites desde su panel (con un tope máximo de seguridad). Sin cuentas (modo local) no se
cuenta nada.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any

from modular_learning.core.domain.errores import DatoInvalido
from modular_learning.core.ports.llm import CuotaIAAgotada, LLMAdapterBase
from modular_learning.infrastructure.persistence.almacen import (
    AlmacenDocumentos,
    almacen_global,
    almacen_por_defecto,
    cuenta_actual,
    cuentas_activas,
)

CUOTA_DIARIA_POR_DEFECTO = 100
CUOTA_ADMIN_POR_DEFECTO = 500
CUOTA_MAXIMA_POR_DEFECTO = 2000
CLAVE_USO = "uso_ia.json"
CLAVE_CONFIG_CUOTAS = "auth/cuotas.json"

_es_admin_actual: ContextVar[bool] = ContextVar("ml_es_admin_actual", default=False)


@contextmanager
def en_rol_admin(es_admin: bool) -> Iterator[None]:
    """Fija si la petición actual pertenece a una cuenta administradora."""
    token = _es_admin_actual.set(bool(es_admin))
    try:
        yield
    finally:
        _es_admin_actual.reset(token)


def es_admin_actual() -> bool:
    """Devuelve True si la petición actual corre bajo una cuenta administradora."""
    return _es_admin_actual.get()


def cuota_diaria() -> int:
    """Consultas de IA por cuenta de usuario y día (`ML_CUOTA_IA_DIARIA`); 0 la desactiva."""
    try:
        valor = int(os.environ.get("ML_CUOTA_IA_DIARIA", ""))
    except ValueError:
        return CUOTA_DIARIA_POR_DEFECTO
    return max(valor, 0)


def cuota_maxima() -> int:
    """Tope máximo de seguridad configurable por el administrador (`ML_CUOTA_IA_MAXIMA`)."""
    try:
        valor = int(os.environ.get("ML_CUOTA_IA_MAXIMA", ""))
    except ValueError:
        return CUOTA_MAXIMA_POR_DEFECTO
    return max(valor, 1)


def cuota_admin() -> int:
    """Consultas de IA por día para administradores (`ML_CUOTA_IA_ADMIN`)."""
    crudo = os.environ.get("ML_CUOTA_IA_ADMIN", "").strip()
    if crudo:
        try:
            return max(int(crudo), 0)
        except ValueError:
            return CUOTA_ADMIN_POR_DEFECTO
    # Si las cuotas están desactivadas globalmente (ML_CUOTA_IA_DIARIA=0), también para el admin
    if cuota_diaria() == 0:
        return 0
    return CUOTA_ADMIN_POR_DEFECTO


def _leer_overrides(almacen: AlmacenDocumentos) -> dict[str, int]:
    try:
        datos = json.loads(almacen.leer(CLAVE_CONFIG_CUOTAS) or "{}")
    except json.JSONDecodeError:
        return {}
    if not isinstance(datos, dict):
        return {}
    salida: dict[str, int] = {}
    for clave in ("usuario", "admin"):
        valor = datos.get(clave)
        if isinstance(valor, int) and not isinstance(valor, bool) and valor > 0:
            salida[clave] = valor
    return salida


def leer_cuotas(almacen: AlmacenDocumentos | None = None) -> dict[str, int]:
    """Límites efectivos de IA para usuarios y administradores, junto con el tope de seguridad."""
    maximo = cuota_maxima()
    overrides = _leer_overrides(almacen or almacen_global())
    usuario = overrides.get("usuario", cuota_diaria())
    admin = overrides.get("admin", cuota_admin())
    return {
        "usuario": min(usuario, maximo) if usuario > 0 else 0,
        "admin": min(admin, maximo) if admin > 0 else 0,
        "maximo": maximo,
    }


def guardar_cuotas(
    usuario: int, admin: int, almacen: AlmacenDocumentos | None = None
) -> dict[str, int]:
    """Guarda los límites diarios de usuarios y administradores respetando el tope de seguridad."""
    maximo = cuota_maxima()
    if usuario < 1 or usuario > maximo:
        raise DatoInvalido(f"El límite diario para usuarios debe estar entre 1 y {maximo}.")
    if admin < 1 or admin > maximo:
        raise DatoInvalido(f"El límite diario para administradores debe estar entre 1 y {maximo}.")
    destino = almacen or almacen_global()
    with destino.bloquear(CLAVE_CONFIG_CUOTAS):
        destino.escribir(CLAVE_CONFIG_CUOTAS, json.dumps({"usuario": usuario, "admin": admin}))
    return {"usuario": usuario, "admin": admin, "maximo": maximo}


def cuota_efectiva_actual() -> int:
    """Límite diario aplicable a la cuenta activa (distingue admin de usuario estándar)."""
    cuotas = leer_cuotas()
    return cuotas["admin"] if es_admin_actual() else cuotas["usuario"]


def _hoy() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


class ContadorUsoIA:
    """Consultas de IA de la cuenta activa en el día (UTC), guardadas en su propio almacén."""

    def __init__(
        self,
        almacen: Callable[[], AlmacenDocumentos] = almacen_por_defecto,
        limite: Callable[[], int] = cuota_efectiva_actual,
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
        self, prompt: str, contexto_previo: list[dict] | None = None, **opciones: Any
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
        self, prompt: str, contexto_previo: list[dict] | None = None
    ) -> Iterator[str]:
        # Generador: la cuota se comprueba al empezar a leer, dentro del manejo de errores del flujo
        self.contador.consumir()
        yield from self._llm.generar_respuesta_stream(prompt, contexto_previo)

    def __getattr__(self, nombre: str) -> Any:
        # Atributos propios del adaptador real (p. ej. el nombre del modelo)
        return getattr(self._llm, nombre)


__all__ = [
    "CUOTA_ADMIN_POR_DEFECTO",
    "CUOTA_DIARIA_POR_DEFECTO",
    "CUOTA_MAXIMA_POR_DEFECTO",
    "ContadorUsoIA",
    "LLMConCuota",
    "cuota_admin",
    "cuota_diaria",
    "cuota_efectiva_actual",
    "cuota_maxima",
    "en_rol_admin",
    "es_admin_actual",
    "guardar_cuotas",
    "leer_cuotas",
]
