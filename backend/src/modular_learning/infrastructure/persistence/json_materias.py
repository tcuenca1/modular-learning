"""Catálogo de asignaturas (`config/materias.json`)."""

from __future__ import annotations

from typing import ClassVar

from modular_learning.core.domain.materias import Materia, slug_materia
from modular_learning.core.ports.repositorios import (
    MateriaRepo,
)
from modular_learning.infrastructure.persistence.almacen import (
    AlmacenDocumentos,
    DocumentoJson,
    cuentas_activas,
)


class JsonMateriaRepo(MateriaRepo):
    """Catálogo de asignaturas en config/materias.json como [{slug, nombre}]."""

    MATERIAS_INICIALES: ClassVar[list[str]] = [
        "Seguridad de la Informacion",
        "Ingenieria de Software II",
        "Programacion Web",
        "Internet de las Cosas",
        "Tecnologias de Conmutacion I",
    ]

    def __init__(self, ruta_archivo: str | None = None, almacen: AlmacenDocumentos | None = None):
        self._documento = DocumentoJson("config/materias.json", ruta_archivo, almacen)

    def _escribir(self, materias: list[Materia]) -> None:
        self._documento.escribir([m.a_dict() for m in materias], sangria=4)

    def listar(self) -> list[Materia]:
        with self._documento.bloqueo():
            return self._listar()

    def _listar(self) -> list[Materia]:
        datos = self._documento.leer(None)
        if datos is None:
            # Migración automática desde config/materias.txt si existe
            texto_legado = self._documento.almacen.leer("config/materias.txt")
            if texto_legado:
                lineas = [l.strip() for l in texto_legado.splitlines() if l.strip()]
                materias = [Materia.desde_nombre(n) for n in lineas if n]
            elif cuentas_activas():
                materias = []  # una cuenta nueva empieza sin asignaturas
            else:
                materias = [Materia.desde_nombre(n) for n in self.MATERIAS_INICIALES]
            self._escribir(materias)
            return materias
        materias: list[Materia] = []
        for item in datos if isinstance(datos, list) else []:
            materia = Materia.desde_dict(item) if isinstance(item, dict) else None
            if materia and all(m.slug != materia.slug for m in materias):
                materias.append(materia)
        return materias

    def guardar(self, materia: Materia) -> None:
        with self._documento.bloqueo():
            materias = self.listar()
            for i, m in enumerate(materias):
                if m.slug == materia.slug:
                    materias[i] = materia
                    break
            else:
                materias.append(materia)
            self._escribir(materias)

    def eliminar(self, slug: str) -> bool:
        with self._documento.bloqueo():
            buscado = slug_materia(slug)
            materias = self.listar()
            restantes = [m for m in materias if m.slug != buscado]
            if len(restantes) == len(materias):
                return False
            self._escribir(restantes)
            return True

    def cargar_materias(self) -> list[str]:
        return [m.nombre for m in self.listar()]

    def agregar_materia(self, nueva_materia: str) -> None:
        with self._documento.bloqueo():
            if nueva_materia and nueva_materia.strip():
                materia = Materia.desde_nombre(nueva_materia.strip())
                materias = self.listar()
                if any(m.slug == materia.slug for m in materias):
                    return
                materias.append(materia)
                self._escribir(materias)


__all__ = [
    "JsonMateriaRepo",
]
