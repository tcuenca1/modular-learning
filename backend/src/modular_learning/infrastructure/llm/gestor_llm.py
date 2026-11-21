"""Elige el proveedor de IA según `ML_PROVEEDOR_IA` (por defecto, Google Gemini)."""

from __future__ import annotations

import os

from dotenv import load_dotenv

from modular_learning.core.ports.llm import LLMAdapterBase

load_dotenv()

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


__all__ = ["PROVEEDORES", "ia_configurada", "obtener_llm", "proveedor_ia"]
