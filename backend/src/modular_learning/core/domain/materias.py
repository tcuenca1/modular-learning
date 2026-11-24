"""Identidad de una asignatura: un identificador estable (slug) y un nombre para mostrar."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from dataclasses import asdict, dataclass
from typing import Any

from modular_learning.core.domain.errores import Conflicto, DatoInvalido, NoEncontrado


def slug_materia(texto: str) -> str:
    """
    Identificador de una asignatura a partir de cualquier forma de escribirla.

    "Ingeniería de Software II", "INGENIERIA_DE_SOFTWARE_II" e "ingenieria-de-software-ii"
    dan todos "ingenieria-de-software-ii". Es idempotente: el slug de un slug es el mismo.
    """
    sin_tildes = unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", sin_tildes.lower()).strip("-")


LONGITUD_MAXIMA_NOMBRE = 80
LONGITUD_MAXIMA_CARPETA = 60
_SIGNOS_PERMITIDOS = frozenset(" -_.,()'&+:#ºª°")


class NombreMateriaInvalido(DatoInvalido):
    """El nombre de la asignatura no cumple las reglas (vacío, largo o con caracteres no válidos)."""


class MateriaDuplicada(Conflicto):
    """Ya existe otra asignatura con el mismo nombre (sin contar tildes ni mayúsculas)."""


class MateriaNoEncontrada(NoEncontrado):
    """La asignatura no está en el catálogo."""


def validar_nombre_materia(nombre: str) -> str:
    """
    Normaliza espacios y valida el nombre de una asignatura; retorna el nombre limpio.

    Admite letras, dígitos y unos pocos signos; rechaza vacío, solo símbolos, caracteres de
    control (incluido NUL), `/`, `\\` y `..`, y más de LONGITUD_MAXIMA_NOMBRE caracteres.
    """
    limpio = " ".join(str(nombre).split())
    if not limpio:
        raise NombreMateriaInvalido("El nombre de la asignatura no puede estar vacío.")
    if len(limpio) > LONGITUD_MAXIMA_NOMBRE:
        raise NombreMateriaInvalido(
            f"El nombre de la asignatura no puede superar {LONGITUD_MAXIMA_NOMBRE} caracteres."
        )
    if ".." in limpio or any(not (c.isalnum() or c in _SIGNOS_PERMITIDOS) for c in limpio):
        raise NombreMateriaInvalido(
            "El nombre de la asignatura solo admite letras, números, espacios y los signos "
            "- _ . , ( ) ' & + : # (sin barras ni «..»)."
        )
    if not slug_materia(limpio):
        raise NombreMateriaInvalido("El nombre de la asignatura debe contener letras o números.")
    return limpio


def validar_nombre_carpeta(carpeta: str) -> str:
    """Normaliza y valida el nombre de una carpeta o colección; cadena vacía significa sin carpeta."""
    limpio = " ".join(str(carpeta or "").split())
    if not limpio:
        return ""
    if len(limpio) > LONGITUD_MAXIMA_CARPETA:
        raise NombreMateriaInvalido(
            f"El nombre de la carpeta no puede superar {LONGITUD_MAXIMA_CARPETA} caracteres."
        )
    if ".." in limpio or any(not (c.isalnum() or c in _SIGNOS_PERMITIDOS) for c in limpio):
        raise NombreMateriaInvalido(
            "El nombre de la carpeta solo admite letras, números, espacios y signos básicos "
            "(sin barras ni «..»)."
        )
    return limpio


@dataclass(frozen=True)
class Materia:
    """Asignatura o curso del catálogo. El slug no cambia aunque se corrija el nombre."""

    slug: str
    nombre: str
    carpeta: str = ""
    archivada: bool = False

    @classmethod
    def desde_nombre(cls, nombre: str, carpeta: str = "", archivada: bool = False) -> Materia:
        nombre = " ".join(nombre.split())
        return cls(
            slug=slug_materia(nombre),
            nombre=nombre,
            carpeta=" ".join(carpeta.split()),
            archivada=bool(archivada),
        )

    def a_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def desde_dict(cls, datos: dict[str, Any]) -> Materia | None:
        nombre = " ".join(str(datos.get("nombre") or "").split())
        slug = str(datos.get("slug") or "").strip() or slug_materia(nombre)
        carpeta = " ".join(str(datos.get("carpeta") or "").split())
        archivada = bool(datos.get("archivada", False))
        return (
            cls(slug=slug, nombre=nombre or slug, carpeta=carpeta, archivada=archivada)
            if slug
            else None
        )


def slug_de_filtro(texto: str | None) -> str | None:
    """
    Slug con el que filtrar por asignatura; None si no se pidió filtro (vacío o solo espacios).

    Un texto sin letras ni números (`!!!`, `日本語`, `../`) o de más de LONGITUD_MAXIMA_NOMBRE
    caracteres es un error y no se trata como «todas», porque devolvería todas las asignaturas
    sin avisar. No se exigen las reglas de un nombre nuevo (`validar_nombre_materia`): el filtro
    solo se compara por slug y el catálogo puede tener nombres con «–», «/» o comillas que
    llegaron de un sílabo.
    """
    if texto is None or not texto.strip():
        return None
    limpio = " ".join(texto.split())
    if len(limpio) > LONGITUD_MAXIMA_NOMBRE:
        raise NombreMateriaInvalido(
            f"El nombre de la asignatura no puede superar {LONGITUD_MAXIMA_NOMBRE} caracteres."
        )
    slug = slug_materia(limpio)
    if not slug:
        raise NombreMateriaInvalido("El nombre de la asignatura debe contener letras o números.")
    return slug


def filtro_materia(texto: str | None, catalogo: list[Materia] | None = None) -> Callable[..., bool]:
    """
    Función que dice si alguno de los nombres que recibe es de la asignatura pedida.

    Sin filtro (None o vacío) acepta todo. Compara por slug, así que da igual escribir
    «Redes I», «REDES_I» o «redes-i». Con el `catalogo`, también reconoce los nombres antiguos de
    una asignatura renombrada: su slug no cambia al renombrarla, y los datos guardados antes
    (tarjetas, cronogramas) siguen llevando el nombre viejo. Lanza NombreMateriaInvalido como
    `slug_de_filtro`.
    """
    buscada = slug_de_filtro(texto)
    if buscada is None:
        return lambda *_nombres: True
    aceptados = {buscada}
    materia = resolver_materia(catalogo, texto or "") if catalogo else None
    if materia is not None:
        aceptados |= {materia.slug, slug_materia(materia.nombre)}
    return lambda *nombres: any(slug_materia(str(n)) in aceptados for n in nombres if n)


def resolver_materia(materias: list[Materia], texto: str) -> Materia | None:
    """Busca en el catálogo por slug o por nombre, sin importar mayúsculas, tildes ni separadores."""
    buscado = slug_materia(texto)
    if not buscado:
        return None
    for m in materias:
        if m.slug == buscado:
            return m
    for m in materias:
        if slug_materia(m.nombre) == buscado:
            return m
    return None


__all__ = [
    "LONGITUD_MAXIMA_CARPETA",
    "LONGITUD_MAXIMA_NOMBRE",
    "Materia",
    "MateriaDuplicada",
    "MateriaNoEncontrada",
    "NombreMateriaInvalido",
    "filtro_materia",
    "resolver_materia",
    "slug_de_filtro",
    "slug_materia",
    "validar_nombre_carpeta",
    "validar_nombre_materia",
]
