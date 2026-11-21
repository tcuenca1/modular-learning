"""Utilidades puras para interpretar respuestas JSON devueltas por un LLM."""

from __future__ import annotations

import json
from typing import Any


def limpiar_bloque_markdown(texto: str) -> str:
    """Elimina delimitadores ```json ... ``` que los LLM suelen añadir alrededor del JSON."""
    limpio = texto.strip()
    if "```json" in limpio:
        limpio = limpio.split("```json", 1)[1]
    elif "```" in limpio:
        limpio = limpio.split("```", 1)[1]
    if "```" in limpio:
        limpio = limpio.split("```", 1)[0]
    return limpio.strip()


def parsear_json_llm(texto: str) -> Any:
    """Parsea la respuesta del LLM como JSON tolerando bloques Markdown."""
    return json.loads(limpiar_bloque_markdown(texto))


def limpiar_claves_json(dato: Any) -> Any:
    """Quita espacios, saltos de línea y comillas sobrantes de las claves (también anidadas)."""
    if isinstance(dato, dict):
        return {
            str(k).strip().strip('"').strip("'").strip(): limpiar_claves_json(v)
            for k, v in dato.items()
        }
    if isinstance(dato, list):
        return [limpiar_claves_json(item) for item in dato]
    return dato


def parsear_json_tolerante(texto: str) -> Any:
    """
    El primer JSON válido (objeto o arreglo) de una respuesta del LLM, con las claves limpias.
    Tolera bloques Markdown y texto antes o después; lanza json.JSONDecodeError si no hay JSON.
    """
    limpio = limpiar_bloque_markdown(texto)
    try:
        return limpiar_claves_json(json.loads(limpio))
    except json.JSONDecodeError:
        pass
    decoder = json.JSONDecoder()
    for i, caracter in enumerate(limpio):
        if caracter in "[{":
            try:
                objeto, _ = decoder.raw_decode(limpio[i:])
                return limpiar_claves_json(objeto)
            except json.JSONDecodeError:
                continue
    raise json.JSONDecodeError("La respuesta no contiene JSON válido", limpio, 0)


__all__ = [
    "limpiar_bloque_markdown",
    "limpiar_claves_json",
    "parsear_json_llm",
    "parsear_json_tolerante",
]
