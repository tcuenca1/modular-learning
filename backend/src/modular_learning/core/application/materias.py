"""Servicio de aplicación para la gestión de asignaturas académicas y sus clases."""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any

from modular_learning.core.domain.cronograma import buscar_clase, nuevo_id_clase
from modular_learning.core.domain.errores import DatoInvalido, NoEncontrado
from modular_learning.core.domain.materias import (
    Materia,
    MateriaDuplicada,
    MateriaNoEncontrada,
    resolver_materia,
    slug_materia,
    validar_nombre_carpeta,
    validar_nombre_materia,
)
from modular_learning.core.domain.tipos import Clase, Cronograma, Parcial
from modular_learning.core.ports.proyectos import ProyectosRepo
from modular_learning.core.ports.repositorios import (
    CronogramaRepo,
    MateriaRepo,
    RegistroMaterialesRepo,
)


class MateriasService:
    """Caso de uso y operaciones para catálogo de asignaturas, cronogramas y reversibilidad."""

    def __init__(
        self,
        materia_repo: MateriaRepo,
        cronograma_repo: CronogramaRepo | None = None,
        registro_repo: RegistroMaterialesRepo | None = None,
        proyectos_repo: ProyectosRepo | None = None,
        proyectos_service: Any = None,
    ):
        self.materia_repo = materia_repo
        self.cronograma_repo = cronograma_repo
        self.registro_repo = registro_repo
        self.proyectos_repo = proyectos_repo
        self.proyectos_service = proyectos_service

    # ------------------------------------------------------------------ Catálogo de materias
    def listar_materias(self, incluir_archivadas: bool = False) -> list[str]:
        """Retorna los nombres de las asignaturas registradas (por defecto solo activas)."""
        if incluir_archivadas:
            return self.materia_repo.cargar_materias()
        return [m.nombre for m in self.materia_repo.listar() if not m.archivada]

    def listar_catalogo(self) -> list[dict[str, Any]]:
        """Retorna las materias como [{slug, nombre, carpeta, archivada}] ordenadas por nombre."""
        return [m.a_dict() for m in self.materia_repo.listar()]

    def listar_carpetas(self) -> list[str]:
        """Nombres distintos de carpetas no vacías usados en el catálogo, ordenados."""
        carpetas = {m.carpeta for m in self.materia_repo.listar() if m.carpeta}
        return sorted(carpetas, key=str.casefold)

    def obtener_materia(self, slug_o_nombre: str) -> Materia | None:
        """Busca una asignatura por su slug o por su nombre."""
        return resolver_materia(self.materia_repo.listar(), slug_o_nombre)

    def agregar_materia(self, nueva_materia: str) -> list[str]:
        """
        Añade una asignatura al catálogo y retorna la lista de nombres actualizada. Es
        idempotente (una repetida se ignora) y no valida: la usan flujos que "aseguran" que
        la asignatura exista. Para altas del usuario usar `crear_materia`.
        """
        self.materia_repo.agregar_materia(nueva_materia)
        return self.materia_repo.cargar_materias()

    def crear_materia(self, nombre: str, carpeta: str = "") -> Materia:
        """Crea una asignatura o curso nuevo: valida el nombre y la carpeta y rechaza duplicados."""
        materia = Materia.desde_nombre(
            validar_nombre_materia(nombre),
            carpeta=validar_nombre_carpeta(carpeta),
        )
        if self._nombre_ocupado(materia.slug):
            raise MateriaDuplicada(f"Ya existe una asignatura llamada «{materia.nombre}».")
        self.materia_repo.guardar(materia)
        return materia

    def _nombre_ocupado(self, slug: str, excepto: str | None = None) -> bool:
        """
        Otra asignatura ya usa ese slug o ese nombre. Al renombrar se conserva el slug, así que
        «Química» renombrada a «Física» ocupa los dos: no puede crearse otra «Física».
        """
        return any(
            m.slug != excepto and slug in (m.slug, slug_materia(m.nombre))
            for m in self.materia_repo.listar()
        )

    def validar_materia_recibida(self, texto: str) -> None:
        """
        Comprueba una asignatura recibida del cliente que puede ser nueva: si ya está en el
        catálogo vale tal cual; si no, su nombre debe ser válido (ver `validar_nombre_materia`).
        """
        if self.obtener_materia(texto) is None:
            validar_nombre_materia(texto)

    def _exigir_materia(self, materia: str) -> Materia:
        encontrada = self.obtener_materia(materia)
        if encontrada is None:
            raise MateriaNoEncontrada("Asignatura no encontrada.")
        return encontrada

    def renombrar_materia(self, slug: str, nuevo_nombre: str) -> Materia:
        """Cambia el nombre para mostrar de una asignatura conservando su slug, carpeta y estado."""
        return self.actualizar_materia(slug, nombre=nuevo_nombre)

    def actualizar_materia(
        self,
        slug: str,
        *,
        nombre: str | None = None,
        carpeta: str | None = None,
        archivada: bool | None = None,
    ) -> Materia:
        """Actualiza nombre, carpeta y/o estado archivado de una asignatura existente."""
        existente = self._exigir_materia(slug)
        nombre_final = existente.nombre
        if nombre is not None:
            nombre_final = validar_nombre_materia(nombre)
            nuevo_slug = slug_materia(nombre_final)
            if self._nombre_ocupado(nuevo_slug, excepto=existente.slug):
                raise MateriaDuplicada(f"Ya existe una asignatura llamada «{nombre_final}».")
        carpeta_final = (
            validar_nombre_carpeta(carpeta) if carpeta is not None else existente.carpeta
        )
        archivada_final = existente.archivada if archivada is None else bool(archivada)
        materia = Materia(
            slug=existente.slug,
            nombre=nombre_final,
            carpeta=carpeta_final,
            archivada=archivada_final,
        )
        self.materia_repo.guardar(materia)
        return materia

    def archivar_carpeta(self, carpeta: str, archivada: bool = True) -> int:
        """Archiva o restaura todas las asignaturas de una carpeta; retorna cuántas cambiaron."""
        objetivo = validar_nombre_carpeta(carpeta)
        if not objetivo:
            raise DatoInvalido("Debes indicar el nombre de la carpeta.")
        actualizadas = 0
        for m in self.materia_repo.listar():
            if m.carpeta.casefold() == objetivo.casefold():
                self.materia_repo.guardar(
                    Materia(
                        slug=m.slug,
                        nombre=m.nombre,
                        carpeta=m.carpeta,
                        archivada=bool(archivada),
                    )
                )
                actualizadas += 1
        return actualizadas

    def eliminar_materia(self, slug_o_nombre: str, borrar_cronograma: bool = True) -> bool:
        """
        Elimina la materia del catálogo. Si borrar_cronograma es True, también elimina
        su cronograma y desvincula sus materiales registrados. Además elimina los proyectos
        asociados a esa asignatura.
        """
        existente = self.obtener_materia(slug_o_nombre)
        slug = existente.slug if existente else slug_materia(slug_o_nombre)
        eliminada = self.materia_repo.eliminar(slug)
        if borrar_cronograma and self.cronograma_repo:
            self.cronograma_repo.eliminar_cronograma(slug)
        if self.registro_repo:
            self.registro_repo.eliminar_de_materia(slug)
        if self.proyectos_service:
            for p in self.proyectos_service.listar_proyectos(slug):
                self.proyectos_service.eliminar_proyecto(p.id)
        elif self.proyectos_repo:
            for p in self.proyectos_repo.listar(slug):
                self.proyectos_repo.eliminar(p.id)
        return eliminada

    # ------------------------------------------------------------------ Cronogramas y clases
    def obtener_cronograma(self, materia: str) -> Cronograma | None:
        if not self.cronograma_repo:
            return None
        return self.cronograma_repo.obtener_cronograma(materia)

    def obtener_proximas_clases(self, materia: str) -> Cronograma:
        """Retorna las clases pendientes del cronograma de la asignatura."""
        if not self.cronograma_repo:
            return []
        return self.cronograma_repo.obtener_proximas_clases(materia)

    def listar_cronogramas(self, incluir_archivadas: bool = False) -> dict[str, Cronograma]:
        """Todas las clases de los cronogramas (excluye asignaturas archivadas por defecto)."""
        if not self.cronograma_repo:
            return {}
        todos = self.cronograma_repo.listar_cronogramas()
        if incluir_archivadas:
            return todos
        catalogo = self.materia_repo.listar()
        archivadas = {
            s for m in catalogo if m.archivada for s in (m.slug, slug_materia(m.nombre)) if s
        }
        if not archivadas:
            return todos
        return {k: v for k, v in todos.items() if slug_materia(k) not in archivadas}

    def eliminar_cronograma(self, materia: str, borrar_materia: bool = True) -> bool:
        """Elimina el cronograma de una asignatura y opcionalmente la materia del catálogo."""
        if not self.cronograma_repo:
            return False
        ok = self.cronograma_repo.eliminar_cronograma(materia)
        if borrar_materia:
            self.eliminar_materia(materia, borrar_cronograma=False)
        return ok

    def agregar_clase(self, materia: str, datos_clase: dict[str, Any]) -> Clase:
        """Añade manualmente una clase al cronograma de una asignatura del catálogo."""
        if not self.cronograma_repo:
            raise ValueError("No hay repositorio de cronogramas configurado.")
        self._exigir_materia(materia)
        nueva = dict(datos_clase)
        if not nueva.get("id"):
            nueva["id"] = nuevo_id_clase()
        if not nueva.get("estado"):
            nueva["estado"] = "pendiente"
        self.cronograma_repo.actualizar_cronograma(materia, lambda clases: clases.append(nueva))
        return nueva

    def editar_clase(self, materia: str, clase_id: str, campos: dict[str, Any]) -> Clase:
        """Actualiza los campos de una clase específica dentro del cronograma."""
        if not self.cronograma_repo:
            raise ValueError("No hay repositorio de cronogramas configurado.")
        editada: Clase = {}

        def aplicar(clases: Cronograma) -> None:
            if not clases:
                raise NoEncontrado(f"No hay cronograma para la asignatura {materia}.")
            clase = buscar_clase(clases, clase_id=clase_id)
            if clase is None:
                raise NoEncontrado(f"Clase {clase_id} no encontrada en el cronograma.")
            for k, v in campos.items():
                if k != "id":  # El id nunca cambia
                    clase[k] = v
            editada.update(clase)

        self.cronograma_repo.actualizar_cronograma(materia, aplicar)
        return editada

    def eliminar_clase(self, materia: str, clase_id: str) -> bool:
        """Quita una clase del cronograma."""
        if not self.cronograma_repo:
            return False
        if not self.cronograma_repo.obtener_cronograma(materia):
            return False
        quitada = False

        def quitar(clases: Cronograma) -> Cronograma:
            nonlocal quitada
            restantes = [c for c in clases if str(c.get("id")) != clase_id]
            quitada = len(restantes) != len(clases)
            return restantes if quitada else clases

        self.cronograma_repo.actualizar_cronograma(materia, quitar)
        return quitada

    def cambiar_estado_clase(self, materia: str, clase_id: str, nuevo_estado: str) -> bool:
        """Modifica el estado de una clase ('pendiente' o 'completado')."""
        if not self.cronograma_repo:
            return False
        return self.cronograma_repo.marcar_clase(materia, clase_id=clase_id, estado=nuevo_estado)

    # ------------------------------------------------------------------ Cortes de parcial
    def obtener_parciales(self, materia: str) -> list[Parcial]:
        """Retorna los cortes de parcial definidos para la asignatura."""
        if not self.cronograma_repo:
            return []
        return self.cronograma_repo.obtener_parciales(materia)

    def guardar_parciales(self, materia: str, parciales: list[Parcial]) -> list[Parcial]:
        """Guarda los cortes de parcial (ej. [{'nombre': 'Parcial 1', 'hasta': 'clase_id'}])"""
        if not self.cronograma_repo:
            raise ValueError("No hay repositorio de cronogramas.")
        self._exigir_materia(materia)
        ids = {str(c.get("id")) for c in self.cronograma_repo.obtener_cronograma(materia) or []}
        for parcial in parciales:
            nombre = str(parcial.get("nombre") or "").strip()
            hasta = str(parcial.get("hasta") or "").strip()
            if not nombre:
                raise DatoInvalido("Cada parcial necesita un nombre.")
            # El id de una clase del cronograma; los cortes antiguos guardaban una fecha
            if hasta not in ids and not _FECHA_ANTIGUA.fullmatch(hasta):
                raise DatoInvalido(
                    f"«{nombre[:40]}» termina en una clase que no está en el cronograma."
                )
        self.cronograma_repo.guardar_parciales(materia, parciales)
        return parciales

    def crear_asignatura_ejemplo(self, hoy: date | None = None) -> tuple[Materia, bool]:
        """Crea una asignatura de ejemplo con 4 clases (sin llamar a la IA).

        Es idempotente: si la asignatura de ejemplo ya existe en el catálogo, la devuelve
        con `creada=False` sin sobrescribir su cronograma.
        """
        nombre = "Fundamentos de Redes (Ejemplo)"
        existente = self.obtener_materia(nombre)
        if existente:
            return existente, False

        materia = self.crear_materia(nombre, carpeta="Ejemplo")
        base = hoy or date.today()
        clases: Cronograma = [
            {
                "id": nuevo_id_clase(),
                "semana": 1,
                "fecha": (base - timedelta(days=3)).isoformat(),
                "tema": "Modelo OSI y encapsulación de paquetes",
                "objetivo": "Distinguir las capas del modelo OSI y cómo viajan los datos.",
                "estado": "completado",
            },
            {
                "id": nuevo_id_clase(),
                "semana": 2,
                "fecha": base.isoformat(),
                "tema": "Direccionamiento IPv4 y subredes (CIDR)",
                "objetivo": "Calcular máscaras de subred, direcciones de red y broadcast.",
                "estado": "pendiente",
            },
            {
                "id": nuevo_id_clase(),
                "semana": 3,
                "fecha": (base + timedelta(days=4)).isoformat(),
                "tema": "Protocolos TCP vs UDP y control de flujo",
                "objetivo": "Comparar fiabilidad, latencia y handshake de 3 vías.",
                "estado": "pendiente",
            },
            {
                "id": nuevo_id_clase(),
                "semana": 4,
                "fecha": (base + timedelta(days=8)).isoformat(),
                "tema": "DNS, HTTP/HTTPS y resolución de nombres",
                "objetivo": "Seguir el recorrido completo desde una URL hasta la respuesta web.",
                "estado": "pendiente",
            },
        ]
        if self.cronograma_repo:
            self.cronograma_repo.guardar_cronograma(materia.nombre, clases)
        return materia, True


# Formato de los cortes de parcial antiguos (`hasta` era la fecha de la clase)
_FECHA_ANTIGUA = re.compile(r"\d{1,2}/\d{1,2}/\d{2,4}|\d{4}-\d{2}-\d{2}")

__all__ = ["MateriasService"]
