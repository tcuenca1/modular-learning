"""Catálogo de proyectos de asignatura registrados."""

from __future__ import annotations

from modular_learning.core.domain.materias import slug_materia
from modular_learning.core.domain.proyectos import Proyecto
from modular_learning.core.ports.proyectos import ProyectosRepo
from modular_learning.infrastructure.persistence.almacen import (
    AlmacenDocumentos,
    DocumentoJson,
)


class JsonProyectosRepo(ProyectosRepo):
    """Implementación de ProyectosRepo persistiendo en config/proyectos.json."""

    def __init__(self, ruta_archivo: str | None = None, almacen: AlmacenDocumentos | None = None):
        self._documento = DocumentoJson("config/proyectos.json", ruta_archivo, almacen)

    def guardar(self, proyecto: Proyecto) -> None:
        with self._documento.bloqueo():
            datos = self._documento.leer({})
            if not isinstance(datos, dict):
                datos = {}
            datos[proyecto.id] = proyecto.a_dict()
            self._documento.escribir(datos, sangria=4)

    def obtener(self, id_proyecto: str) -> Proyecto | None:
        datos = self._documento.leer({})
        if not isinstance(datos, dict) or id_proyecto not in datos:
            return None
        return Proyecto.desde_dict(datos[id_proyecto])

    def listar(self, materia: str | None = None) -> list[Proyecto]:
        datos = self._documento.leer({})
        if not isinstance(datos, dict):
            return []
        proyectos = [Proyecto.desde_dict(v) for v in datos.values()]
        if materia:
            buscado = slug_materia(materia)
            proyectos = [p for p in proyectos if slug_materia(p.materia) == buscado]
        return sorted(proyectos, key=lambda p: (p.materia, p.parcial, p.nombre))

    def eliminar(self, id_proyecto: str) -> bool:
        with self._documento.bloqueo():
            datos = self._documento.leer({})
            if not isinstance(datos, dict) or id_proyecto not in datos:
                return False
            del datos[id_proyecto]
            self._documento.escribir(datos, sangria=4)
            return True

    def vaciar(self) -> int:
        with self._documento.bloqueo():
            datos = self._documento.leer({})
            total = len(datos) if isinstance(datos, dict) else 0
            self._documento.escribir({}, sangria=4)
            return total


__all__ = [
    "JsonProyectosRepo",
]
