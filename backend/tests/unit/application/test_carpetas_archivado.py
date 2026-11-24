"""Tests de carpetas/colecciones y archivado de materias o cursos."""

from __future__ import annotations

from datetime import date

from modular_learning.core.application.materias import MateriasService
from modular_learning.core.application.repaso import RepasoService
from modular_learning.core.application.telemetria import TelemetriaService
from modular_learning.core.domain.repaso_espaciado import Tarjeta
from tests.unit.application.fake_adapters import (
    InMemoryCronogramaRepo,
    InMemoryHistorialRepo,
    InMemoryMateriaRepo,
    InMemoryTarjetasRepo,
)


def test_carpetas_y_archivado_ocultan_en_cronogramas_telemetria_y_repaso():
    materia_repo = InMemoryMateriaRepo()
    cronograma_repo = InMemoryCronogramaRepo(
        {
            "redes": [{"id": "c1", "tema": "OSPF", "estado": "pendiente"}],
            "python": [{"id": "c2", "tema": "Decoradores", "estado": "completado"}],
        }
    )
    materias = MateriasService(materia_repo=materia_repo, cronograma_repo=cronograma_repo)
    tarjetas_repo = InMemoryTarjetasRepo()
    tarjetas_repo.guardar(
        Tarjeta(
            id="t1",
            materia="Redes",
            tema="OSPF",
            enunciado="¿Qué usa OSPF?",
            opciones=["Dijkstra", "Bellman", "BFS", "DFS"],
            respuesta_correcta="A",
            proxima="2026-11-20",
        )
    )
    tarjetas_repo.guardar(
        Tarjeta(
            id="t2",
            materia="Python",
            tema="Decoradores",
            enunciado="¿Qué retorna un decorador?",
            opciones=["Una función", "Un int", "Nada", "Un dict"],
            respuesta_correcta="A",
            proxima="2026-11-20",
        )
    )
    repaso = RepasoService(
        tarjetas_repo=tarjetas_repo,
        historial_repo=InMemoryHistorialRepo(),
        materia_repo=materia_repo,
    )
    telemetria = TelemetriaService(cronograma_repo=cronograma_repo, materia_repo=materia_repo)

    materias.crear_materia("Redes", carpeta="6.º Semestre")
    materias.crear_materia("Python", carpeta="Cursos IA")
    assert materias.listar_carpetas() == ["6.º Semestre", "Cursos IA"]

    # Archivar toda la carpeta "6.º Semestre"
    assert materias.archivar_carpeta("6.º Semestre", archivada=True) == 1
    assert materias.listar_materias() == ["Python"]
    assert list(materias.listar_cronogramas().keys()) == ["python"]

    # Telemetría solo cuenta activas
    stats = telemetria.obtener_estadisticas()
    assert list(stats["materias"].keys()) == ["Python"]

    # Repaso general pausa las tarjetas archivadas; filtrar explícitamente por la archivada sí funciona
    hoy = date(2026, 11, 23)
    assert repaso.resumen(hoy=hoy)["pendientes_hoy"] == 1
    assert [t.materia for t in repaso.pendientes(hoy=hoy)] == ["Python"]
    assert repaso.resumen(hoy=hoy, materia="Redes")["pendientes_hoy"] == 1

    # Renombrar conserva carpeta y estado archivado
    renombrada = materias.renombrar_materia("redes", "Redes I")
    assert renombrada.carpeta == "6.º Semestre"
    assert renombrada.archivada is True

    # Restaurar vuelve a incluirla
    materias.actualizar_materia("redes", archivada=False)
    assert set(materias.listar_materias()) == {"Redes I", "Python"}
    assert repaso.resumen(hoy=hoy)["pendientes_hoy"] == 2
