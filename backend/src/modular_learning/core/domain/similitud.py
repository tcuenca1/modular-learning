"""Reglas puras para detectar material duplicado o muy similar dentro de una asignatura."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from collections.abc import Iterable
from typing import Any

from modular_learning.core.domain.materias import slug_materia

UMBRAL_SIMILITUD_POR_DEFECTO = 0.90
_MIN_CARACTERES_HUELLA = 20
_NO_ALNUM = re.compile(r"[^a-z0-9\s]+")
_ESPACIOS = re.compile(r"\s+")


def normalizar_texto(texto: str) -> str:
    """Quita tildes, puntuación y mayúsculas para comparar contenido textual."""
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    limpio = _NO_ALNUM.sub(" ", sin_tildes.lower())
    return _ESPACIOS.sub(" ", limpio).strip()


def huella_texto(texto: str, k: int | None = None, max_muestras: int = 128) -> list[str]:
    """
    Construye una huella compacta (bottom-k shingles) del texto normalizado.
    Devuelve lista vacía si no hay texto suficiente (p. ej. un PDF escaneado sin OCR).
    """
    limpio = normalizar_texto(texto)
    if len(limpio) < _MIN_CARACTERES_HUELLA:
        return []
    palabras = limpio.split()
    ventana = k if k is not None else (3 if len(palabras) >= 60 else 2)
    if len(palabras) >= ventana:
        shingles = {" ".join(palabras[i : i + ventana]) for i in range(len(palabras) - ventana + 1)}
    else:
        n = min(5, len(limpio))
        shingles = {limpio[i : i + n] for i in range(len(limpio) - n + 1)}
    hashes = sorted(hashlib.blake2b(s.encode("utf-8"), digest_size=6).hexdigest() for s in shingles)
    return hashes[:max_muestras]


def similitud_huellas(a: Iterable[str], b: Iterable[str]) -> float:
    """Índice de Jaccard entre dos huellas de texto (0.0 a 1.0)."""
    sa = set(a)
    sb = set(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def buscar_duplicado(
    registros: list[dict[str, Any]],
    materia: str,
    *,
    sha256: str | None = None,
    huella: list[str] | None = None,
    umbral: float = UMBRAL_SIMILITUD_POR_DEFECTO,
) -> dict[str, Any] | None:
    """
    Busca un material idéntico (por SHA-256) o con similitud >= `umbral` dentro de la misma
    asignatura. Retorna `{archivo, similitud, exacto}` o None si no hay coincidencia.
    """
    slug_objetivo = slug_materia(materia)
    if not slug_objetivo:
        return None

    mejor: dict[str, Any] | None = None
    mejor_score = 0.0

    for item in registros:
        if slug_materia(str(item.get("materia", ""))) != slug_objetivo:
            continue
        nombre = str(item.get("nombre") or item.get("archivo") or "")
        if not nombre:
            continue
        if sha256 and item.get("sha256") and str(item["sha256"]) == sha256:
            return {"archivo": nombre, "similitud": 100, "exacto": True}
        if huella and isinstance(item.get("huella_texto"), list):
            score = similitud_huellas(huella, item["huella_texto"])
            if score >= umbral and score > mejor_score:
                mejor_score = score
                mejor = {
                    "archivo": nombre,
                    "similitud": round(score * 100),
                    "exacto": False,
                }
    return mejor


__all__ = [
    "UMBRAL_SIMILITUD_POR_DEFECTO",
    "buscar_duplicado",
    "huella_texto",
    "normalizar_texto",
    "similitud_huellas",
]
