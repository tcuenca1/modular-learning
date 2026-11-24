"""Servicio de aplicación de telemetría y dashboard de avance académico."""

from __future__ import annotations

from typing import Any

from modular_learning.core.domain.materias import resolver_materia
from modular_learning.core.ports.plugin_practico import PluginPracticoBase
from modular_learning.core.ports.repositorios import CronogramaRepo, MateriaRepo


class TelemetriaService:
    """Caso de uso para el cálculo de progreso global, por materia y plugins activos."""

    def __init__(
        self,
        cronograma_repo: CronogramaRepo,
        plugins: dict[str, PluginPracticoBase] | None = None,
        materia_repo: MateriaRepo | None = None,
    ):
        self.cronograma_repo = cronograma_repo
        self.plugins = dict(plugins or {})
        self.materia_repo = materia_repo

    def _contar_plugins_activos(self) -> int:
        """Un plugin está activo cuando ya acumuló memoria de contexto técnico."""
        activos = 0
        for plugin in self.plugins.values():
            try:
                if plugin.cargar_contexto_reciente():
                    activos += 1
            except Exception:
                continue
        return activos

    def obtener_estadisticas(self) -> dict[str, Any]:
        """Calcula estadísticas de avance académico y estado de módulos."""
        total_temas = 0
        temas_completados = 0
        materias_stats: dict[str, dict[str, Any]] = {}

        catalogo = self.materia_repo.listar() if self.materia_repo else []

        for materia, clases in self.cronograma_repo.listar_cronogramas().items():
            m_obj = resolver_materia(catalogo, materia) if catalogo else None
            if catalogo and (m_obj is None or m_obj.archivada):
                # Cronograma de una asignatura borrada, renombrada o archivada: no cuenta en el avance
                continue
            clave_materia = m_obj.nombre if m_obj else materia

            m_total = len(clases)
            m_completados = sum(
                1 for c in clases if str(c.get("estado", "")).lower() == "completado"
            )
            total_temas += m_total
            temas_completados += m_completados

            previo = materias_stats.get(clave_materia, {"total": 0, "completados": 0})
            total = previo["total"] + m_total
            completados = previo["completados"] + m_completados
            materias_stats[clave_materia] = {
                "total": total,
                "completados": completados,
                "porcentaje": (completados / total * 100) if total > 0 else 0,
            }

        porcentaje_global = (temas_completados / total_temas * 100) if total_temas > 0 else 0

        return {
            "total_temas": total_temas,
            "temas_completados": temas_completados,
            "porcentaje_global": porcentaje_global,
            "materias": materias_stats,
            "plugins_activos": self._contar_plugins_activos(),
        }


__all__ = ["TelemetriaService"]
