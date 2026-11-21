"""Configuración de los plugins prácticos (carpetas y asignaturas vinculadas)."""

from __future__ import annotations

from typing import Any

from modular_learning.core.ports.plugin_practico import PluginConfigRepoPort
from modular_learning.infrastructure.persistence.almacen import (
    AlmacenDocumentos,
    DocumentoJson,
)


class JsonPluginConfigRepo(PluginConfigRepoPort):
    """Implementación de PluginConfigRepoPort persistiendo en config/plugins.json."""

    def __init__(self, ruta_archivo: str | None = None, almacen: AlmacenDocumentos | None = None):
        self._documento = DocumentoJson("config/plugins.json", ruta_archivo, almacen)

    def obtener_configuraciones(self) -> dict[str, dict[str, Any]]:
        datos = self._documento.leer({})
        return datos if isinstance(datos, dict) else {}

    def guardar_configuracion(
        self, clave: str, carpeta: str | None = None, materia: str | None = None
    ) -> dict[str, Any]:
        with self._documento.bloqueo():
            datos = self.obtener_configuraciones()
            clave_norm = clave.lower().strip()
            actual = dict(datos.get(clave_norm, {}))

            if carpeta is not None:
                actual["carpeta"] = carpeta.strip()
            if materia is not None:
                actual["materia"] = materia.strip()

            datos[clave_norm] = actual
            self._documento.escribir(datos, sangria=4)
            return actual


__all__ = [
    "JsonPluginConfigRepo",
]
