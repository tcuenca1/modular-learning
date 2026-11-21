"""Cronogramas por asignatura (`schedules/<slug>_cronograma.json`): clases, parciales y
material transversal."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from modular_learning.core.domain.cronograma import asignar_ids, buscar_clase, es_completada
from modular_learning.core.domain.materias import slug_materia
from modular_learning.core.ports.repositorios import (
    CronogramaRepo,
)
from modular_learning.infrastructure.persistence.almacen import (
    AlmacenArchivos,
    AlmacenDocumentos,
    almacen_por_defecto,
    escribir_json,
    respaldar_corrupto,
)

SUFIJO_CRONOGRAMA = "_cronograma.json"


class JsonCronogramaRepo(CronogramaRepo):
    """
    Gestión de cronogramas con persistencia de clases, material transversal y cortes de parcial.
    Identifica asignaturas por slug o nombre sin importar mayúsculas ni guiones.
    """

    def __init__(
        self, carpeta_schedules: str | None = None, almacen: AlmacenDocumentos | None = None
    ):
        if carpeta_schedules:
            self._almacen: AlmacenDocumentos | None = AlmacenArchivos(carpeta_schedules)
            self.prefijo = ""
        else:
            self._almacen = almacen
            self.prefijo = "schedules/"

    @property
    def almacen(self) -> AlmacenDocumentos:
        return self._almacen or almacen_por_defecto()

    def _nombres(self) -> list[str]:
        """Nombres de documento (sin prefijo) de todos los cronogramas."""
        return [
            clave[len(self.prefijo) :]
            for clave in self.almacen.listar(self.prefijo)
            if clave.endswith((SUFIJO_CRONOGRAMA, ".json"))
            and "/" not in clave[len(self.prefijo) :]
        ]

    @staticmethod
    def _slug(materia: str) -> str:
        return (
            "".join(c if c.isalnum() or c in (" ", "_", "-") else "" for c in materia)
            .strip()
            .replace(" ", "_")
        )

    def _encontrar_clave_cronograma(self, materia: str) -> str | None:
        """
        Documento del cronograma cuyo nombre tiene el mismo slug que la materia. La coincidencia
        es exacta: "Ingenieria de Software" no debe leer, sobrescribir ni borrar el cronograma
        de "Ingenieria de Software II".
        """
        buscado = slug_materia(materia)
        if not buscado:
            return None
        for nombre in self._nombres():
            base = nombre.removesuffix(SUFIJO_CRONOGRAMA).removesuffix(".json")
            if slug_materia(base) == buscado:
                return self.prefijo + nombre
        return None

    def _leer(self, clave: str) -> Any:
        texto = self.almacen.leer(clave)
        if texto is None:
            return None
        try:
            return json.loads(texto)
        except json.JSONDecodeError:
            if texto.strip():
                respaldar_corrupto(self.almacen, clave, texto)  # para poder avisar en la web
            raise

    def _escribir(self, clave: str, datos: Any) -> None:
        escribir_json(self.almacen, clave, datos, sangria=4)

    def obtener_cronograma(self, materia: str) -> list[dict[str, Any]] | None:
        clave = self._encontrar_clave_cronograma(materia)
        if not clave:
            return None
        try:
            data = self._leer(clave)
            if isinstance(data, list):
                return data
            if isinstance(data, dict):
                clases = data.get("clases", data.get("cronograma", []))
                return clases if isinstance(clases, list) else []
            return None
        except Exception as e:
            print(f"⚠️ Error al leer cronograma de {materia}: {e}")
            return None

    def guardar_cronograma(self, materia: str, clases: list[dict[str, Any]]) -> str:
        asignar_ids(clases)
        clave = self._encontrar_clave_cronograma(materia) or (
            f"{self.prefijo}{slug_materia(materia)}{SUFIJO_CRONOGRAMA}"
        )

        with self.almacen.bloquear(clave):
            data_orig: Any = None
            try:
                data_orig = self._leer(clave)
            except Exception:
                pass

            if isinstance(data_orig, dict):
                data_orig["clases"] = clases
                self._escribir(clave, data_orig)
            else:
                self._escribir(clave, {"clases": clases})
        return clave

    def actualizar_cronograma(
        self,
        materia: str,
        transformar: Callable[[list[dict[str, Any]]], list[dict[str, Any]] | None],
    ) -> list[dict[str, Any]]:
        clave = self._encontrar_clave_cronograma(materia) or (
            f"{self.prefijo}{slug_materia(materia)}{SUFIJO_CRONOGRAMA}"
        )
        with self.almacen.bloquear(clave):
            clases = self.obtener_cronograma(materia) or []
            resultado = transformar(clases)
            nuevas = clases if resultado is None else resultado
            self.guardar_cronograma(materia, nuevas)
            return nuevas

    def eliminar_cronograma(self, materia: str) -> bool:
        clave = self._encontrar_clave_cronograma(materia)
        if not clave:
            return False
        return self.almacen.eliminar(clave)

    def listar_cronogramas(self) -> dict[str, list[dict[str, Any]]]:
        cronogramas: dict[str, list[dict[str, Any]]] = {}
        for nombre in sorted(self._nombres()):
            base = nombre.removesuffix(SUFIJO_CRONOGRAMA).removesuffix(".json")
            slug = slug_materia(base)
            try:
                data = self._leer(self.prefijo + nombre)
            except Exception:
                continue
            clases = (
                data.get("clases", data.get("cronograma", [])) if isinstance(data, dict) else data
            )
            if isinstance(clases, list):
                cronogramas[slug] = clases
        return cronogramas

    def obtener_proximas_clases(self, materia: str) -> list[dict[str, Any]]:
        clases = self.obtener_cronograma(materia) or []
        pendientes = [c for c in clases if not es_completada(c)]
        for c in pendientes:
            c.setdefault("subtemas_adicionales", [])
            c.setdefault("materiales_asociados", [])
        return pendientes[:5]

    def obtener_detalle_clase(
        self, materia: str, tema: str | None = None, clase_id: str | None = None
    ) -> dict[str, Any]:
        clases = self.obtener_cronograma(materia) or []
        clase = buscar_clase(clases, clase_id=clase_id, tema=tema)
        if clase is not None:
            clase.setdefault("subtemas_adicionales", [])
            clase.setdefault("materiales_asociados", [])
            return clase
        return {"subtemas_adicionales": [], "materiales_asociados": []}

    def marcar_clase(
        self,
        materia: str,
        clase_id: str | None = None,
        tema: str | None = None,
        estado: str = "completado",
    ) -> bool:
        clave = self._encontrar_clave_cronograma(materia)
        if not clave:
            return False
        with self.almacen.bloquear(clave):
            data = self._leer(clave)
            if isinstance(data, list):
                clases = data
                es_lista = True
            elif isinstance(data, dict):
                clases = data.get("clases", data.get("cronograma", []))
                es_lista = False
            else:
                return False

            if not isinstance(clases, list):
                return False

            clase = buscar_clase(clases, clase_id=clase_id, tema=tema)
            if clase is not None:
                clase["estado"] = estado
                if es_lista:
                    self._escribir(clave, {"clases": clases})
                else:
                    data["clases"] = clases
                    self._escribir(clave, data)
                return True
            return False

    def marcar_clase_completada(
        self, materia: str, tema_exacto: str, clase_id: str | None = None
    ) -> bool:
        return self.marcar_clase(materia, clase_id=clase_id, tema=tema_exacto, estado="completado")

    def agregar_material_transversal(self, materia: str, item: dict[str, Any]) -> None:
        clave = self._encontrar_clave_cronograma(materia)
        if not clave:
            return
        with self.almacen.bloquear(clave):
            data = self._leer(clave)
            if isinstance(data, list):
                data = {"clases": data}
            elif not isinstance(data, dict):
                data = {"clases": []}
            data.setdefault("material_transversal", []).append(item)
            self._escribir(clave, data)

    def quitar_material_transversal(self, materia: str, nombre_archivo: str) -> bool:
        clave = self._encontrar_clave_cronograma(materia)
        if not clave:
            return False
        with self.almacen.bloquear(clave):
            data = self._leer(clave)
            if not isinstance(data, dict):
                return False
            items = data.get("material_transversal", [])
            restantes = [i for i in items if str(i.get("archivo", "")) != nombre_archivo]
            if len(restantes) == len(items):
                return False
            data["material_transversal"] = restantes
            self._escribir(clave, data)
            return True

    def limpiar_material_transversal(self, materia: str) -> None:
        clave = self._encontrar_clave_cronograma(materia)
        if not clave:
            return
        with self.almacen.bloquear(clave):
            data = self._leer(clave)
            if isinstance(data, dict) and "material_transversal" in data:
                data["material_transversal"] = []
                self._escribir(clave, data)

    def obtener_parciales(self, materia: str) -> list[dict[str, Any]]:
        clave = self._encontrar_clave_cronograma(materia)
        if not clave:
            return []
        data = self._leer(clave)
        if isinstance(data, dict):
            parciales = data.get("parciales", [])
            return parciales if isinstance(parciales, list) else []
        return []

    def guardar_parciales(self, materia: str, parciales: list[dict[str, Any]]) -> None:
        clave = self._encontrar_clave_cronograma(materia)
        if not clave:
            clave = f"{self.prefijo}{slug_materia(materia)}{SUFIJO_CRONOGRAMA}"
        with self.almacen.bloquear(clave):
            data = self._leer(clave)
            if data is None:
                data = {"clases": [], "parciales": parciales}
            else:
                if isinstance(data, list):
                    data = {"clases": data}
                elif not isinstance(data, dict):
                    data = {"clases": []}
                data["parciales"] = parciales
            self._escribir(clave, data)


__all__ = [
    "SUFIJO_CRONOGRAMA",
    "JsonCronogramaRepo",
]
