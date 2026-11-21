"""Elige el proveedor de IA según `ML_PROVEEDOR_IA` (por defecto, Google Gemini)."""

from __future__ import annotations

import os
from typing import Any

from modular_learning.core.ports.llm import LLMAdapterBase
from modular_learning.infrastructure.llm.cuota import ContadorUsoIA

PROVEEDORES = ("gemini", "openai")


def proveedor_ia() -> str:
    """`gemini` (por defecto) u `openai` (cualquier API compatible con la de OpenAI)."""
    valor = (os.getenv("ML_PROVEEDOR_IA") or "gemini").strip().lower()
    if valor not in PROVEEDORES:
        raise ValueError(f"ML_PROVEEDOR_IA={valor!r} no es válido: usa {' u '.join(PROVEEDORES)}.")
    return valor


def obtener_llm() -> LLMAdapterBase:
    """El adaptador del proveedor configurado."""
    if proveedor_ia() == "openai":
        from modular_learning.infrastructure.llm.openai_compatible import LLMOpenAICompatible

        return LLMOpenAICompatible()
    from modular_learning.infrastructure.llm.gemini_adapter import LLM_GeminiAdapter

    return LLM_GeminiAdapter()


def ia_configurada() -> bool:
    """Si el proveedor elegido tiene lo necesario para responder (clave o servidor propio)."""
    if proveedor_ia() == "openai":
        from modular_learning.infrastructure.llm.openai_compatible import configurado

        return configurado()
    from modular_learning.infrastructure.llm.gemini_adapter import clave_configurada

    return bool(clave_configurada())


class EstadoIA:
    """
    Lo que la web muestra de la IA: si el proveedor tiene lo necesario para responder, cuál es y
    las consultas de hoy de la cuenta. Usa el mismo contador que descuenta las consultas.
    """

    def __init__(self, contador: ContadorUsoIA) -> None:
        self._contador = contador

    def resumen(self) -> dict[str, Any]:
        return {
            "ia_configurada": ia_configurada(),
            "proveedor_ia": proveedor_ia(),
            # Con cuentas: consultas usadas hoy y tope diario (None si no hay cuota)
            "cuota_ia": self._contador.estado(),
        }


__all__ = ["PROVEEDORES", "EstadoIA", "ia_configurada", "obtener_llm", "proveedor_ia"]
