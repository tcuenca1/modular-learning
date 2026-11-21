"""Registro de materiales ya convertidos en notas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from modular_learning.core.domain.materias import slug_materia
from modular_learning.core.ports.repositorios import (
    RegistroMaterialesRepo,
)
from modular_learning.infrastructure.persistence.almacen import (
    AlmacenDocumentos,
    DocumentoJson,
)


class JsonRegistroMaterialesRepo(RegistroMaterialesRepo):
    """Registro de material en config/registro_materiales.json como [{nombre, materia, ...}]."""

    def __init__(self, ruta_archivo: str | None = None, almacen: AlmacenDocumentos | None = None):
        self._documento = DocumentoJson("config/registro_materiales.json", ruta_archivo, almacen)

    def _cargar(self) -> list[dict[str, Any]]:
        try:
            contenido = self._documento.leer(None)
        except Exception:
            return []
        if isinstance(contenido, list):
            return [r for r in contenido if isinstance(r, dict)]
        if isinstance(contenido, dict):
            return [
                {"nombre": k, "materia": v.get("materia", ""), "fecha": v.get("fecha", "")}
                for k, v in contenido.items()
                if isinstance(v, dict)
            ]
        return []

    def _escribir(self, registro: list[dict[str, Any]]) -> None:
        self._documento.escribir(registro, sangria=4)

    def verificar_material_ingestado(self, nombre_archivo: str) -> bool:
        buscado = nombre_archivo.lower()
        return any(str(r.get("nombre", "")).lower() == buscado for r in self._cargar())

    def registrar_material(
        self, nombre_archivo: str, materia: str, nota: str | None = None
    ) -> None:
        with self._documento.bloqueo():
            buscado = nombre_archivo.lower()
            registro = [r for r in self._cargar() if str(r.get("nombre", "")).lower() != buscado]
            entrada: dict[str, Any] = {
                "nombre": nombre_archivo,
                "materia": slug_materia(materia),
                "fecha": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            if nota:
                entrada["nota"] = nota
            registro.append(entrada)
            self._escribir(registro)

    def listar_materiales(self) -> list[dict[str, Any]]:
        return self._cargar()

    def eliminar_material(self, nombre_archivo: str) -> dict[str, Any] | None:
        with self._documento.bloqueo():
            buscado = nombre_archivo.lower()
            registro = self._cargar()
            quitado = next(
                (r for r in registro if str(r.get("nombre", "")).lower() == buscado), None
            )
            if quitado is None:
                return None
            self._escribir([r for r in registro if r is not quitado])
            return quitado

    def eliminar_de_materia(self, materia: str) -> int:
        with self._documento.bloqueo():
            slug = slug_materia(materia)
            registro = self._cargar()
            restantes = [r for r in registro if slug_materia(str(r.get("materia", ""))) != slug]
            if len(restantes) != len(registro):
                self._escribir(restantes)
            return len(registro) - len(restantes)

    def vaciar(self) -> int:
        with self._documento.bloqueo():
            registro = self._cargar()
            total = len(registro)
            self._escribir([])
            return total


__all__ = [
    "JsonRegistroMaterialesRepo",
]
