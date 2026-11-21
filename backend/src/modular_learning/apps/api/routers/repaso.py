"""Router de repaso espaciado (preguntas vencidas) e historial de estudio por clase."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query

from modular_learning.apps.api.dependencies import get_repaso_service, get_session_store
from modular_learning.apps.api.errores import error_cliente
from modular_learning.apps.api.routers.quiz import publicar_quiz
from modular_learning.apps.api.session_store import SessionStore
from modular_learning.core.application.repaso import RepasoService
from modular_learning.core.domain.materias import LONGITUD_MAXIMA_NOMBRE, NombreMateriaInvalido

router = APIRouter(prefix="/api/repaso", tags=["repaso"])


MateriaFiltro = Annotated[str | None, Query(max_length=LONGITUD_MAXIMA_NOMBRE)]


@router.get("/resumen")
def resumen(
    servicio: Annotated[RepasoService, Depends(get_repaso_service)],
    materia: MateriaFiltro = None,
) -> dict[str, Any]:
    try:
        return servicio.resumen(materia=materia)
    except NombreMateriaInvalido as e:
        raise error_cliente(e, 422) from e


@router.get("/pendientes")
def repaso_pendiente(
    servicio: Annotated[RepasoService, Depends(get_repaso_service)],
    store: Annotated[SessionStore, Depends(get_session_store)],
    materia: MateriaFiltro = None,
) -> dict[str, Any]:
    """Crea un quiz con las preguntas cuya fecha de repaso ya llegó (sin llamar al LLM)."""
    try:
        preguntas = servicio.preguntas_pendientes(materia=materia)
    except NombreMateriaInvalido as e:
        raise error_cliente(e, 422) from e
    if not preguntas:
        detalle = (
            f"No tienes preguntas pendientes de repaso hoy en «{materia.strip()}»."
            if materia and materia.strip()
            else "No tienes preguntas pendientes de repaso hoy."
        )
        raise HTTPException(status_code=404, detail=detalle)
    return publicar_quiz(store, preguntas)


@router.get("/historial")
def historial(
    servicio: Annotated[RepasoService, Depends(get_repaso_service)],
    materia: str | None = None,
    tema: str | None = None,
) -> dict[str, list[dict[str, Any]]]:
    return {"eventos": servicio.historial(materia, tema)}


@router.delete("/tarjetas/{tarjeta_id}")
def eliminar_tarjeta(
    tarjeta_id: str,
    servicio: Annotated[RepasoService, Depends(get_repaso_service)],
) -> dict[str, Any]:
    ok = servicio.eliminar_tarjeta(tarjeta_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Tarjeta no encontrada.")
    return {"ok": True}


__all__ = ["router"]
