"""Reglas puras de sincronización académica entre instancia web y App Desktop.

No realiza I/O ni importa adaptadores de infraestructura. Define qué claves de
`AlmacenDocumentos` son sincronizables (excluyendo siempre secretos, rutas locales y
sesiones) y cómo planificar la fusión a 3 bandas, subida o descarga de instantáneas.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Literal

ModoSincronizacion = Literal["fusionar", "subir", "descargar"]

MAX_LONGITUD_CLAVE = 240
_CARACTERES_PROHIBIDOS = frozenset('<>:"|?*')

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


def hash_documento(contenido: str) -> str:
    """Devuelve el SHA-256 hexadecimal del contenido de un documento de texto."""
    return hashlib.sha256(contenido.encode("utf-8")).hexdigest()


def es_clave_sincronizable(clave: str) -> bool:
    """Devuelve True solo si la clave es una ruta relativa limpia de datos académicos."""
    if (
        not clave
        or len(clave) > MAX_LONGITUD_CLAVE
        or clave.startswith("/")
        or "\\" in clave
        or any(ord(c) < 32 or c in _CARACTERES_PROHIBIDOS for c in clave)
    ):
        return False
    if len(clave) >= 2 and clave[1] == ":":
        return False
    segmentos = clave.split("/")
    if any(not s or s in (".", "..") for s in segmentos):
        return False
    if clave in CLAVES_EXACTAS_PERMITIDAS:
        return True
    return any(clave.startswith(prefijo) for prefijo in PREFIJOS_PERMITIDOS)


def filtrar_documentos_sincronizables(documentos: dict[str, str]) -> dict[str, str]:
    """Conserva únicamente documentos con clave válida dentro de la lista blanca académica."""
    return {k: v for k, v in documentos.items() if es_clave_sincronizable(k)}


def _parsear_lista_json(raw: str) -> list[Any] | None:
    try:
        datos = json.loads(raw)
    except (ValueError, TypeError):
        return None
    return datos if isinstance(datos, list) else None


def fusionar_materias_json(local_raw: str, remoto_raw: str) -> str:
    """Fusiona dos versiones de `config/materias.json` por `slug` sin perder asignaturas.

    Conserva el lado válido si el otro estuviera corrupto, permite limpiar `carpeta` a `""`
    y serializa con `indent=4` alineado con `JsonMateriaRepo`.
    """
    local_data = _parsear_lista_json(local_raw)
    remoto_data = _parsear_lista_json(remoto_raw)

    if local_data is None and remoto_data is None:
        return local_raw
    if local_data is None:
        return json.dumps(remoto_data, ensure_ascii=False, indent=4)
    if remoto_data is None:
        return json.dumps(local_data, ensure_ascii=False, indent=4)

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
                combinado = dict(por_slug[slug])
                for k, v in item.items():
                    if k == "carpeta" and v is not None or v not in (None, ""):
                        combinado[k] = v
                por_slug[slug] = combinado

    fusionadas = [por_slug[s] for s in orden]
    return json.dumps(fusionadas, ensure_ascii=False, indent=4)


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
    hashes_base: dict[str, str] | None = None,
) -> PlanSincronizacion:
    """Calcula qué documentos escribir en local y cuáles subir al servidor remoto.

    En modo `fusionar` utiliza `hashes_base` (hashes de la última sincronización exitosa)
    para fusión a 3 bandas:
    - Si solo cambió el lado local respecto a la base, sube el cambio local a remoto.
    - Si solo cambió el lado remoto respecto a la base, descarga el cambio remoto a local.
    - Si cambiaron ambos (o no hay base), fusiona `config/materias.json` por slug y en otros
      documentos aplica el remoto (el cliente crea respaldo local previo).
    """
    loc = filtrar_documentos_sincronizables(local)
    rem = filtrar_documentos_sincronizables(remoto)
    base = hashes_base or {}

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

    todas = sorted(set(loc) | set(rem))
    for clave in todas:
        en_local = clave in loc
        en_remoto = clave in rem
        if en_local and not en_remoto:
            subir_remoto[clave] = loc[clave]
            continue
        if en_remoto and not en_local:
            escribir_local[clave] = rem[clave]
            continue
        if loc[clave] == rem[clave]:
            sin_cambios += 1
            continue

        h_base = base.get(clave)
        h_local = hash_documento(loc[clave])
        h_remoto = hash_documento(rem[clave])

        if h_base and h_local != h_base and h_remoto == h_base:
            # Solo cambió local: subir cambio local sin sobrescribirlo con el remoto viejo
            subir_remoto[clave] = loc[clave]
        elif h_base and h_remoto != h_base and h_local == h_base:
            # Solo cambió remoto: descargar cambio remoto a local
            escribir_local[clave] = rem[clave]
        elif clave == "config/materias.json":
            fusionado = fusionar_materias_json(loc[clave], rem[clave])
            if fusionado != loc[clave]:
                escribir_local[clave] = fusionado
            if fusionado != rem[clave]:
                subir_remoto[clave] = fusionado
            if fusionado == loc[clave] and fusionado == rem[clave]:
                sin_cambios += 1
        else:
            escribir_local[clave] = rem[clave]

    return PlanSincronizacion(
        escribir_local=escribir_local,
        subir_remoto=subir_remoto,
        sin_cambios=sin_cambios,
    )


__all__ = [
    "CLAVES_EXACTAS_PERMITIDAS",
    "MAX_LONGITUD_CLAVE",
    "PREFIJOS_PERMITIDOS",
    "ModoSincronizacion",
    "PlanSincronizacion",
    "es_clave_sincronizable",
    "filtrar_documentos_sincronizables",
    "fusionar_materias_json",
    "hash_documento",
    "planificar_sincronizacion",
]
