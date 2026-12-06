"""Router para la gestión, inspección y trazabilidad de proyectos académicos."""

from __future__ import annotations

import os
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException

from modular_learning.apps.api.dependencies import (
    get_configuracion_service,
    get_materias_service,
    get_proyectos_service,
)
from modular_learning.apps.api.errores import error_cliente, error_interno
from modular_learning.apps.api.schemas import IngestarProyectoRequest
from modular_learning.apps.api.seguridad import modo_local, sin_rutas_del_servidor
from modular_learning.core.application.configuracion import ConfiguracionService
from modular_learning.core.application.materias import MateriasService
from modular_learning.core.application.proyectos import ProyectosService
from modular_learning.core.domain.rutas import unir_dentro


def _requerir_modo_local() -> None:
    if not modo_local():
        raise HTTPException(
            status_code=403,
            detail="La gestión de proyectos locales solo está disponible en modo escritorio/local.",
        )


router = APIRouter(prefix="/api/proyectos", tags=["proyectos"])


@router.get("")
def listar_proyectos(
    servicio: Annotated[ProyectosService, Depends(get_proyectos_service)],
    materia: str | None = None,
) -> dict[str, list[dict[str, Any]]]:
    if not modo_local():
        return {"proyectos": []}
    proyectos = servicio.listar_proyectos(materia)
    return {"proyectos": [sin_rutas_del_servidor(p.a_dict()) for p in proyectos]}


@router.get("/escanear")
def escanear_proyectos_disponibles(
    servicio: Annotated[ProyectosService, Depends(get_proyectos_service)],
    config_srv: Annotated[ConfiguracionService, Depends(get_configuracion_service)],
    materias_srv: Annotated[MateriasService, Depends(get_materias_service)],
    materia: str | None = None,
) -> dict[str, Any]:
    if not modo_local():
        return {"candidatos": []}
    ruta_material = config_srv.carpeta_material()
    if materia and materia != "__todas__":
        encontrada = materias_srv.obtener_materia(materia)
        if encontrada is None:
            raise HTTPException(status_code=404, detail="Asignatura no encontrada.")
        materias = [encontrada.nombre]
    else:
        materias = materias_srv.listar_materias()

    todos_detectados: list[dict[str, Any]] = []
    for m in materias:
        carpeta_m = unir_dentro(ruta_material, m)
        if carpeta_m is None:
            continue
        detectados = servicio.escanear_proyectos_en_carpeta(m, carpeta_m)
        todos_detectados.extend(detectados)

    return {"candidatos": todos_detectados}


@router.get("/{id_proyecto:path}/estado", dependencies=[Depends(_requerir_modo_local)])
def verificar_estado_proyecto(
    id_proyecto: str,
    servicio: Annotated[ProyectosService, Depends(get_proyectos_service)],
) -> dict[str, Any]:
    estado = servicio.verificar_estado_proyecto(id_proyecto)
    if not estado.get("existe") and estado.get("estado") == "no_encontrado":
        raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
    return estado


@router.get("/{id_proyecto:path}", dependencies=[Depends(_requerir_modo_local)])
def obtener_proyecto(
    id_proyecto: str,
    servicio: Annotated[ProyectosService, Depends(get_proyectos_service)],
) -> dict[str, Any]:
    proyecto = servicio.obtener_proyecto(id_proyecto)
    if not proyecto:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
    return {"proyecto": sin_rutas_del_servidor(proyecto.a_dict())}


@router.post("/vincular", dependencies=[Depends(_requerir_modo_local)])
def vincular_proyecto_local(
    body: IngestarProyectoRequest,
    servicio: Annotated[ProyectosService, Depends(get_proyectos_service)],
    materias_srv: Annotated[MateriasService, Depends(get_materias_service)],
) -> dict[str, Any]:
    """Vincula cualquier carpeta local del equipo a una asignatura (solo modo escritorio/local)."""
    encontrada = materias_srv.obtener_materia(body.materia)
    if encontrada is None:
        raise HTTPException(status_code=404, detail="Asignatura no encontrada.")
    ruta_limpia = os.path.abspath(os.path.expanduser(body.ruta.strip().strip('"')))
    nombre = body.nombre.strip() or os.path.basename(ruta_limpia.rstrip("\\/")) or "Proyecto"
    try:
        proyecto = servicio.analizar_e_ingestar_proyecto(
            carpeta_base=None,
            materia=encontrada.nombre,
            nombre_proyecto=nombre,
            parcial=body.parcial,  # type: ignore[arg-type]
            ruta_origen=ruta_limpia,
            tipo_forzado=body.tipo,  # type: ignore[arg-type]
        )
        return {"ok": True, "proyecto": sin_rutas_del_servidor(proyecto.a_dict())}
    except ValueError as e:
        raise error_cliente(e) from e
    except Exception as e:
        raise error_interno(e) from e


@router.post("/ingestar", dependencies=[Depends(_requerir_modo_local)])
def ingestar_proyecto(
    body: IngestarProyectoRequest,
    servicio: Annotated[ProyectosService, Depends(get_proyectos_service)],
    config_srv: Annotated[ConfiguracionService, Depends(get_configuracion_service)],
    materias_srv: Annotated[MateriasService, Depends(get_materias_service)],
) -> dict[str, Any]:
    encontrada = materias_srv.obtener_materia(body.materia)
    if encontrada is None:
        raise HTTPException(status_code=404, detail="Asignatura no encontrada.")
    try:
        proyecto = servicio.analizar_e_ingestar_proyecto(
            carpeta_base=config_srv.carpeta_material(),
            materia=encontrada.nombre,
            nombre_proyecto=body.nombre,
            parcial=body.parcial,  # type: ignore[arg-type]
            ruta_origen=body.ruta,
            tipo_forzado=body.tipo,  # type: ignore[arg-type]
        )
        return {"ok": True, "proyecto": sin_rutas_del_servidor(proyecto.a_dict())}
    except ValueError as e:
        raise error_cliente(e) from e
    except Exception as e:
        raise error_interno(e) from e


@router.post("/{id_proyecto:path}/actualizar", dependencies=[Depends(_requerir_modo_local)])
def actualizar_proyecto(
    id_proyecto: str,
    servicio: Annotated[ProyectosService, Depends(get_proyectos_service)],
) -> dict[str, Any]:
    try:
        proyecto = servicio.actualizar_proyecto(id_proyecto)
        return {"ok": True, "proyecto": sin_rutas_del_servidor(proyecto.a_dict())}
    except ValueError as e:  # no encontrado → 404, ruta no válida → 422 (su familia)
        raise error_cliente(e) from e
    except Exception as e:
        raise error_interno(e) from e


@router.delete("/{id_proyecto:path}", dependencies=[Depends(_requerir_modo_local)])
def eliminar_proyecto(
    id_proyecto: str,
    servicio: Annotated[ProyectosService, Depends(get_proyectos_service)],
) -> dict[str, Any]:
    ok = servicio.eliminar_proyecto(id_proyecto)
    if not ok:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
    return {"ok": True, "eliminado": id_proyecto}


__all__ = ["router"]
