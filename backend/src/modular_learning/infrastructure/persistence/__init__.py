"""Adaptadores de persistencia en disco y JSON."""

from modular_learning.infrastructure.persistence.json_ajustes import (
    DEFAULT_CARPETA_MATERIAL,
    DEFAULT_OBSIDIAN,
    JsonAjustesRepo,
)
from modular_learning.infrastructure.persistence.json_cronogramas import JsonCronogramaRepo
from modular_learning.infrastructure.persistence.json_materiales import JsonRegistroMaterialesRepo
from modular_learning.infrastructure.persistence.json_materias import JsonMateriaRepo

__all__ = [
    "DEFAULT_CARPETA_MATERIAL",
    "DEFAULT_OBSIDIAN",
    "JsonAjustesRepo",
    "JsonCronogramaRepo",
    "JsonMateriaRepo",
    "JsonRegistroMaterialesRepo",
]
