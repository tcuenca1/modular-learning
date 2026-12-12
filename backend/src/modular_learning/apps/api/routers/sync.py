"""Router de sincronización opcional entre App Desktop (local-first) e instancia web."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from modular_learning.apps.api.seguridad import modo_local
from modular_learning.core.domain.sincronizacion import (
    ModoSincronizacion,
    es_clave_sincronizable,
    fusionar_materias_json,
)
from modular_learning.infrastructure.persistence.almacen import ClaveInvalida, almacen_por_defecto
from modular_learning.infrastructure.sync.cliente_nube import ClienteSyncNube, ErrorSyncNube

router = APIRouter(prefix="/api/sync", tags=["sync"])

MAX_DOCUMENTOS_IMPORTAR = 500


class ImportarSyncBody(BaseModel):
    documentos: dict[str, str]
    modo: Literal["fusionar", "reemplazar"] = "fusionar"


class ConectarSyncBody(BaseModel):
    url_servidor: str = Field(min_length=1, max_length=500)
    correo: str = Field(min_length=1, max_length=200)
    contrasena: str = Field(min_length=1, max_length=500)


class EjecutarSyncBody(BaseModel):
    modo: ModoSincronizacion = "fusionar"


def _exigir_modo_local() -> None:
    if not modo_local():
        raise HTTPException(
            status_code=403,
            detail="El enlace de cuenta hacia un servidor remoto solo está disponible en modo local o Desktop.",
        )


# ------------------------------------------------------------------ Lado servidor (Web)
@router.get("/exportar")
def exportar_instantanea() -> dict[str, Any]:
    """Exporta todos los documentos académicos sincronizables de la cuenta activa."""
    almacen = almacen_por_defecto()
    documentos: dict[str, str] = {}
    for clave in almacen.listar():
        if not es_clave_sincronizable(clave):
            continue
        contenido = almacen.leer(clave)
        if contenido is not None:
            documentos[clave] = contenido
    return {
        "generado_en": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "total": len(documentos),
        "documentos": documentos,
    }


@router.post("/importar")
def importar_instantanea(body: ImportarSyncBody) -> dict[str, Any]:
    """Importa documentos académicos validados en la cuenta activa (fusión o reemplazo)."""
    if len(body.documentos) > MAX_DOCUMENTOS_IMPORTAR:
        raise HTTPException(
            status_code=422,
            detail=f"Demasiados documentos en una sola sincronización (máximo {MAX_DOCUMENTOS_IMPORTAR}).",
        )

    for clave, contenido in body.documentos.items():
        if not es_clave_sincronizable(clave):
            raise HTTPException(
                status_code=422,
                detail=f"Clave no permitida para sincronización: «{clave[:80]}».",
            )
        if clave == "config/materias.json":
            try:
                parsed = json.loads(contenido)
            except ValueError as exc:
                raise HTTPException(
                    status_code=422, detail="El catálogo config/materias.json no es JSON válido."
                ) from exc
            if not isinstance(parsed, list):
                raise HTTPException(
                    status_code=422, detail="El catálogo config/materias.json debe ser una lista."
                )

    almacen = almacen_por_defecto()
    escritos = 0
    for clave, contenido in body.documentos.items():
        try:
            with almacen.bloquear(clave):
                a_escribir = contenido
                if body.modo == "fusionar" and clave == "config/materias.json":
                    actual = almacen.leer(clave)
                    if actual is not None:
                        a_escribir = fusionar_materias_json(actual, contenido)
                almacen.escribir(clave, a_escribir)
        except (ClaveInvalida, OSError, ValueError) as exc:
            raise HTTPException(
                status_code=422,
                detail=f"No se pudo guardar la clave «{clave[:80]}».",
            ) from exc
        escritos += 1

    return {"ok": True, "escritos": escritos, "modo": body.modo}


# ------------------------------------------------------------------ Lado cliente (Desktop / Local)
@router.get("/estado")
def estado_sync_local() -> dict[str, Any]:
    """Devuelve si esta instancia local/Desktop está vinculada a una cuenta web."""
    if not modo_local():
        return {
            "disponible": False,
            "conectado": False,
            "url_servidor": "",
            "correo": "",
            "ultima_sync": None,
            "ultimo_resumen": None,
            "ultimo_error": None,
        }
    cliente = ClienteSyncNube(almacen_por_defecto())
    return {"disponible": True, **cliente.estado()}


@router.post("/conectar")
def conectar_cuenta_web(body: ConectarSyncBody) -> dict[str, Any]:
    """Conecta esta instancia local/Desktop a una cuenta web (guarda solo la cookie de sesión)."""
    _exigir_modo_local()
    cliente = ClienteSyncNube(almacen_por_defecto())
    try:
        estado = cliente.conectar(body.url_servidor, body.correo, body.contrasena)
    except ErrorSyncNube as exc:
        raise HTTPException(status_code=exc.codigo, detail=str(exc)) from exc
    return {"disponible": True, **estado}


@router.post("/desconectar")
def desconectar_cuenta_web() -> dict[str, Any]:
    """Desvincula la cuenta web de esta instancia local/Desktop sin borrar los datos locales."""
    _exigir_modo_local()
    cliente = ClienteSyncNube(almacen_por_defecto())
    estado = cliente.desconectar()
    return {"disponible": True, **estado}


@router.post("/ejecutar")
def ejecutar_sincronizacion(body: EjecutarSyncBody) -> dict[str, Any]:
    """Ejecuta una sincronización manual (`fusionar`, `subir` o `descargar`) contra la nube."""
    _exigir_modo_local()
    cliente = ClienteSyncNube(almacen_por_defecto())
    try:
        return cliente.sincronizar(modo=body.modo)
    except ErrorSyncNube as exc:
        raise HTTPException(status_code=exc.codigo, detail=str(exc)) from exc
