"""Router para la ingesta multimodal de material y sincronización con Obsidian."""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import tempfile
import zipfile
from collections.abc import Iterator
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response, StreamingResponse

from modular_learning.apps.api.dependencies import (
    get_ingesta_service,
    get_materias_service,
)
from modular_learning.apps.api.errores import (
    error_cliente,
    error_interno,
    mensaje_evento_error,
    sin_rutas,
)
from modular_learning.apps.api.schemas import SincronizarMaterial, VaciarMaterialesRequest
from modular_learning.apps.api.seguridad import modo_local
from modular_learning.core.application.ingesta import EXTENSIONES_MATERIAL, IngestaService
from modular_learning.core.application.materias import MateriasService
from modular_learning.core.domain.errores import Conflicto
from modular_learning.core.domain.materias import slug_materia

_CARACTERES_ZIP_INVALIDOS = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')


def _segmento_zip(texto: str, respaldo: str) -> str:
    limpio = _CARACTERES_ZIP_INVALIDOS.sub("_", texto.strip()).strip(". ")
    return limpio or respaldo


router = APIRouter(prefix="/api/material", tags=["material"])


def _materias_del_catalogo(materia: str | None, materias_srv: MateriasService) -> list[str]:
    """Nombres de asignaturas del catálogo; `materia` se resuelve siempre contra el catálogo."""
    if not materia or materia == "__todas__":
        return materias_srv.listar_materias()
    encontrada = materias_srv.obtener_materia(materia)
    if encontrada is None:
        raise HTTPException(status_code=404, detail="Asignatura no encontrada.")
    return [encontrada.nombre]


@router.get("/registrados")
def listar_materiales_registrados(
    servicio: Annotated[IngestaService, Depends(get_ingesta_service)],
) -> dict[str, list[dict[str, Any]]]:
    return {"materiales": servicio.listar_materiales_ingestados()}


@router.get("/notas")
def listar_notas(
    servicio: Annotated[IngestaService, Depends(get_ingesta_service)],
    materia: str | None = None,
    tipo: str | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Lista las notas Markdown guardadas (materiales y cierres de tutoría)."""
    return {"notas": servicio.listar_notas(materia=materia, tipo=tipo)}


@router.get("/notas/ver")
def ver_nota(
    servicio: Annotated[IngestaService, Depends(get_ingesta_service)],
    nota_id: Annotated[str | None, Query(alias="id")] = None,
    ruta: str | None = None,
) -> dict[str, Any]:
    """Devuelve el contenido Markdown de una nota por su id o ruta registrada."""
    if not nota_id and not ruta:
        raise HTTPException(status_code=422, detail="Debes indicar el identificador de la nota.")
    return servicio.leer_nota(nota_id=nota_id, ruta=ruta)


@router.get("/notas/exportar")
def exportar_notas_zip(
    servicio: Annotated[IngestaService, Depends(get_ingesta_service)],
    materia: str | None = None,
) -> Response:
    """Exporta las notas Markdown guardadas en un archivo .zip organizado por asignatura."""
    filtro = None if not materia or materia == "__todas__" else materia
    notas = servicio.listar_notas(materia=filtro)
    if not notas:
        raise HTTPException(status_code=404, detail="No hay notas guardadas para exportar.")

    buffer = io.BytesIO()
    rutas_usadas: set[str] = set()
    agregadas = 0
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for meta in notas:
            nota_id = str(meta.get("id") or "")
            if not nota_id:
                continue
            try:
                detalle = servicio.leer_nota(nota_id=nota_id)
            except Exception:
                continue
            carpeta_mat = _segmento_zip(str(detalle.get("materia") or "General"), "General")
            subcarpeta = _segmento_zip(str(detalle.get("tipo") or "material").capitalize(), "Notas")
            nombre = _segmento_zip(str(detalle.get("archivo") or "nota.md"), "nota.md")
            if not nombre.lower().endswith(".md"):
                nombre = f"{nombre}.md"
            ruta_zip = f"{carpeta_mat}/{subcarpeta}/{nombre}"
            if ruta_zip in rutas_usadas:
                base, ext = os.path.splitext(nombre)
                contador = 2
                while f"{carpeta_mat}/{subcarpeta}/{base}_{contador}{ext}" in rutas_usadas:
                    contador += 1
                ruta_zip = f"{carpeta_mat}/{subcarpeta}/{base}_{contador}{ext}"
            rutas_usadas.add(ruta_zip)
            zf.writestr(ruta_zip, str(detalle.get("contenido") or ""))
            agregadas += 1

    if agregadas == 0:
        raise HTTPException(status_code=404, detail="No hay notas guardadas para exportar.")

    nombre_zip = (
        f"notas-{slug_materia(filtro) or 'asignatura'}.zip"
        if filtro
        else "notas-modular-learning.zip"
    )
    return Response(
        content=buffer.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{nombre_zip}"'},
    )


@router.post("/vaciar")
def vaciar_materiales(
    body: VaciarMaterialesRequest,
    servicio: Annotated[IngestaService, Depends(get_ingesta_service)],
) -> dict[str, Any]:
    resultado = servicio.vaciar_materiales(borrar_notas_obsidian=body.borrar_notas_obsidian)
    return {"ok": True, "resultado": resultado}


@router.delete("/{nombre_archivo:path}")
def eliminar_material(
    nombre_archivo: str,
    servicio: Annotated[IngestaService, Depends(get_ingesta_service)],
    borrar_nota: bool = True,
) -> dict[str, Any]:
    eliminado = servicio.eliminar_material(nombre_archivo, borrar_nota=borrar_nota)
    if not eliminado:
        raise HTTPException(status_code=404, detail="Material no encontrado en el registro.")
    return {"ok": True, "eliminado": eliminado}


@router.get("/escanear")
def escanear_material(
    servicio: Annotated[IngestaService, Depends(get_ingesta_service)],
    materias_srv: Annotated[MateriasService, Depends(get_materias_service)],
    materia: str | None = None,
) -> dict[str, list[dict[str, Any]]]:
    if not modo_local():
        return {"escaneos": []}
    return {"escaneos": servicio.escanear(_materias_del_catalogo(materia, materias_srv))}


@router.post("/sincronizar/stream")
def sincronizar_material_stream(
    body: SincronizarMaterial,
    servicio: Annotated[IngestaService, Depends(get_ingesta_service)],
    materias_srv: Annotated[MateriasService, Depends(get_materias_service)],
) -> StreamingResponse:
    if not modo_local():
        raise HTTPException(
            status_code=403,
            detail="La sincronización de carpetas locales solo está disponible en modo escritorio/local.",
        )
    materias = _materias_del_catalogo(body.materia, materias_srv)

    def eventos() -> Iterator[str]:
        try:
            for ev in servicio.ingestar_pendientes_stream(materias):
                if isinstance(ev.get("error"), str):
                    ev = {**ev, "error": sin_rutas(ev["error"])}
                yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
            yield "event: fin\ndata: {}\n\n"
        except Exception as e:
            yield f"event: error\ndata: {json.dumps({'error': mensaje_evento_error(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        eventos(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/ingestar")
def ingestar_material(
    archivo: Annotated[UploadFile, File()],
    materia: Annotated[str, Form()],
    servicio: Annotated[IngestaService, Depends(get_ingesta_service)],
    materias_srv: Annotated[MateriasService, Depends(get_materias_service)],
    tipo: Annotated[str, Form()] = "material_complementario",
    forzar: Annotated[bool, Form()] = False,
) -> dict[str, Any]:
    nombre = os.path.basename(archivo.filename or "material")
    ext = os.path.splitext(nombre)[1].lower()
    if ext not in EXTENSIONES_MATERIAL:
        raise HTTPException(
            status_code=400,
            detail=f"Formato no soportado ({ext}). Formatos válidos: {', '.join(EXTENSIONES_MATERIAL)}.",
        )
    if not materia.strip():
        raise HTTPException(status_code=400, detail="Debes indicar la asignatura.")

    materia_limpia = materia.strip()
    try:
        materias_srv.validar_materia_recibida(materia_limpia)
    except ValueError as e:
        raise error_cliente(e, 422) from e
    materias_srv.agregar_materia(materia_limpia)

    with tempfile.TemporaryDirectory() as tmp:
        ruta = os.path.join(tmp, nombre)
        hasher = hashlib.sha256()
        with open(ruta, "wb") as f:
            while bloque := archivo.file.read(65536):
                hasher.update(bloque)
                f.write(bloque)
        try:
            return servicio.ingestar_archivo(
                ruta, nombre, materia_limpia, tipo, forzar=forzar, sha256=hasher.hexdigest()
            )
        except Conflicto:
            raise
        except (ValueError, FileNotFoundError) as e:
            raise error_cliente(e) from e
        except Exception as e:
            raise error_interno(e) from e


__all__ = ["router"]
