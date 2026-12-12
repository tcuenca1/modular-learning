"""Reglas puras de sincronización académica entre instancia web y App Desktop.

No realiza I/O ni importa adaptadores de infraestructura. Define qué claves de
`AlmacenDocumentos` son sincronizables (excluyendo siempre secretos, rutas locales y
sesiones) y cómo planificar la fusión, subida o descarga de instantáneas.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Literal

ModoSincronizacion = Literal["fusionar", "subir", "descargar"]

CLAVES_EXACTAS_PERMITIDAS: frozenset[str] = frozenset(
    {
        "config/materias.json",
    }
)

PREFIJOS_PERMITIDOS: tuple[str, ...] = (
    "schedules/",
    "repaso/",
    "guias/",
    "materiales/",
    "notas/",
)


def es_clave_sincronizable(clave: str) -> bool:
    """Devuelve True solo si la clave es una ruta relativa limpia de datos académicos."""
    if not clave or clave.startswith("/") or "\\" in clave or "\x00" in clave:
        return False
    if len(clave) >= 2 and clave[1] == ":":
        return False
    segmentos = clave.split("/")
    if any(not s or s in (".", "..") or ":" in s for s in segmentos):
        return False
    if clave in CLAVES_EXACTAS_PERMITIDAS:
        return True
    return any(clave.startswith(prefijo) for prefijo in PREFIJOS_PERMITIDOS)


def filtrar_documentos_sincronizables(documentos: dict[str, str]) -> dict[str, str]:
    """Conserva únicamente documentos con clave válida dentro de la lista blanca académica."""
    return {k: v for k, v in documentos.items() if es_clave_sincronizable(k)}


def fusionar_materias_json(local_raw: str, remoto_raw: str) -> str:
    """Fusiona dos versiones de `config/materias.json` por `slug` sin perder asignaturas."""
    try:
        local_data = json.loads(local_raw)
        remoto_data = json.loads(remoto_raw)
    except (ValueError, TypeError):
        return remoto_raw

    if not isinstance(local_data, list) or not isinstance(remoto_data, list):
        return remoto_raw

    por_slug: dict[str, dict[str, object]] = {}
    orden: list[str] = []

    for lista in (local_data, remoto_data):
        for item in lista:
            if not isinstance(item, dict):
                continue
            slug = str(item.get("slug") or "").strip()
            if not slug:
                continue
            if slug not in por_slug:
                orden.append(slug)
                por_slug[slug] = dict(item)
            else:
                # Conserva campos no vacíos de ambos lados dando preferencia al remoto en colisión
                combinado = dict(por_slug[slug])
                for k, v in item.items():
                    if v not in (None, ""):
                        combinado[k] = v
                por_slug[slug] = combinado

    fusionadas = [por_slug[s] for s in orden]
    return json.dumps(fusionadas, ensure_ascii=False, indent=2)


@dataclass(frozen=True)
class PlanSincronizacion:
    """Cambios exactos a aplicar en local y en remoto tras comparar ambas instantáneas."""

    escribir_local: dict[str, str]
    subir_remoto: dict[str, str]
    sin_cambios: int


def planificar_sincronizacion(
    local: dict[str, str],
    remoto: dict[str, str],
    modo: ModoSincronizacion = "fusionar",
) -> PlanSincronizacion:
    """Calcula qué documentos escribir en local y cuáles subir al servidor remoto."""
    loc = filtrar_documentos_sincronizables(local)
    rem = filtrar_documentos_sincronizables(remoto)

    escribir_local: dict[str, str] = {}
    subir_remoto: dict[str, str] = {}
    sin_cambios = 0

    if modo == "subir":
        for clave, contenido in loc.items():
            if rem.get(clave) == contenido:
                sin_cambios += 1
            else:
                subir_remoto[clave] = contenido
        return PlanSincronizacion(
            escribir_local={},
            subir_remoto=subir_remoto,
            sin_cambios=sin_cambios,
        )

    if modo == "descargar":
        for clave, contenido in rem.items():
            if loc.get(clave) == contenido:
                sin_cambios += 1
            else:
                escribir_local[clave] = contenido
        return PlanSincronizacion(
            escribir_local=escribir_local,
            subir_remoto={},
            sin_cambios=sin_cambios,
        )

    # Modo "fusionar": conserva documentos únicos de ambos lados y fusiona catálogo de materias
    todas = sorted(set(loc) | set(rem))
    for clave in todas:
        en_local = clave in loc
        en_remoto = clave in rem
        if en_local and not en_remoto:
            subir_remoto[clave] = loc[clave]
        elif en_remoto and not en_local:
            escribir_local[clave] = rem[clave]
        elif loc[clave] == rem[clave]:
            sin_cambios += 1
        elif clave == "config/materias.json":
            fusionado = fusionar_materias_json(loc[clave], rem[clave])
            if fusionado != loc[clave]:
                escribir_local[clave] = fusionado
            if fusionado != rem[clave]:
                subir_remoto[clave] = fusionado
            if fusionado == loc[clave] and fusionado == rem[clave]:
                sin_cambios += 1
        else:
            # En colisión de otro documento, se preserva el remoto (con respaldo local previo)
            escribir_local[clave] = rem[clave]

    return PlanSincronizacion(
        escribir_local=escribir_local,
        subir_remoto=subir_remoto,
        sin_cambios=sin_cambios,
    )


__all__ = [
    "CLAVES_EXACTAS_PERMITIDAS",
    "PREFIJOS_PERMITIDOS",
    "ModoSincronizacion",
    "PlanSincronizacion",
    "es_clave_sincronizable",
    "filtrar_documentos_sincronizables",
    "fusionar_materias_json",
    "planificar_sincronizacion",
]
