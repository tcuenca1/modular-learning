"""Formas de los datos del dominio como `TypedDict`.

Solo describen los diccionarios que ya se guardan y viajan por la API: no cambian nada de lo
guardado ni añaden validación en tiempo de ejecución (un `TypedDict` es un `dict` normal). Sirven
para leer las firmas de puertos y servicios y para el autocompletado. Todos los campos son
opcionales (`total=False`) porque los datos antiguos o escritos a mano pueden no traerlos, y
pueden llevar claves adicionales que el núcleo conserva sin tocar.
"""

from __future__ import annotations

from typing import TypedDict


class Clase(TypedDict, total=False):
    """Una clase del cronograma de una asignatura."""

    id: str
    clase: int | str
    semana: int | str
    fecha: str  # dd/mm/aaaa
    tema: str
    objetivo: str
    contenido: str
    estado: str  # "pendiente" o "completado"
    materiales_asociados: list[str]
    subtemas_adicionales: list[str]
    fin_parcial: str  # marca temporal al leer un sílabo; se convierte en un Parcial


class Parcial(TypedDict, total=False):
    """Corte de un parcial: abarca las clases hasta `hasta` (id de clase), incluida."""

    nombre: str
    hasta: str


class Pregunta(TypedDict, total=False):
    """Pregunta de opción múltiple de un cuestionario o de un repaso."""

    enunciado: str
    opciones: list[str]
    respuesta_correcta: str
    explicacion: str
    materia: str
    tema: str
    tarjeta_id: str  # solo en las preguntas de un repaso: la tarjeta que se reprograma


Cronograma = list[Clase]
"""Las clases de una asignatura, en orden."""


__all__ = ["Clase", "Cronograma", "Parcial", "Pregunta"]
