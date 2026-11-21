"""Avisos de datos dañados para la web, a partir de las copias guardadas en `respaldos/`.

Cada copia `respaldos/<clave>.<fecha>-<huella>.bak` es un documento que no se pudo leer como JSON
(ver `almacen.respaldar_corrupto`). La web lista las que el usuario aún no ha visto y las marca
como vistas; las copias se conservan para poder restaurarlas a mano.
"""

from __future__ import annotations

import re
from typing import Any

from modular_learning.infrastructure.persistence.almacen import (
    PREFIJO_RESPALDOS,
    AlmacenDocumentos,
    DocumentoJson,
)

CLAVE_VISTOS = "avisos/datos_vistos.json"
_COPIA = re.compile(r"^(?P<clave>.+)\.(?P<fecha>\d{8}-\d{6})(?:-[0-9a-f]{6,})?\.bak$")

# Nombre legible de los documentos más comunes (la clave tal cual para el resto)
_NOMBRES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^schedules/(?P<x>.+?)(?:_cronograma)?\.json$"), "Cronograma de {x}"),
    (re.compile(r"^config/materias\.json$"), "Lista de asignaturas"),
    (re.compile(r"^config/ajustes\.json$"), "Ajustes"),
    (re.compile(r"^config/registro_materiales\.json$"), "Registro de materiales"),
    (re.compile(r"^config/proyectos\.json$"), "Proyectos"),
    (re.compile(r"^config/plugins_config\.json$"), "Configuración de plugins"),
    (re.compile(r"^repaso/tarjetas\.json$"), "Tarjetas de repaso"),
    (re.compile(r"^repaso/historial\.json$"), "Historial de repaso"),
    (re.compile(r"^guias/.+\.json$"), "Guías offline"),
    (re.compile(r"^plugins/(?P<x>.+)_memoria\.json$"), "Memoria del plugin {x}"),
    (re.compile(r"^tutoria/sesiones/.+\.json$"), "Tutoría en curso"),
]


def nombre_legible(clave: str) -> str:
    for patron, plantilla in _NOMBRES:
        m = patron.match(clave)
        if m:
            x = m.groupdict().get("x") or ""
            return plantilla.format(x=x.replace("_", " ").replace("-", " ").strip().title())
    return clave


def _fecha_iso(marca: str) -> str:
    return f"{marca[:4]}-{marca[4:6]}-{marca[6:8]}T{marca[9:11]}:{marca[11:13]}:{marca[13:15]}"


def avisos_de_datos(almacen: AlmacenDocumentos) -> list[dict[str, Any]]:
    """Copias de documentos dañados que el usuario aún no ha visto, la más reciente primero."""
    vistos = set(DocumentoJson(CLAVE_VISTOS, almacen=almacen).leer([]) or [])
    avisos = []
    for respaldo in almacen.listar(PREFIJO_RESPALDOS):
        if respaldo in vistos:
            continue
        m = _COPIA.match(respaldo[len(PREFIJO_RESPALDOS) :])
        if not m:
            continue
        clave = m.group("clave")
        avisos.append(
            {
                "respaldo": respaldo,
                "documento": clave,
                "nombre": nombre_legible(clave),
                "fecha": _fecha_iso(m.group("fecha")),
            }
        )
    return sorted(avisos, key=lambda a: a["fecha"], reverse=True)


def marcar_avisos_vistos(almacen: AlmacenDocumentos, respaldos: list[str]) -> int:
    """Marca esas copias como vistas (no las borra). Retorna cuántas se marcaron."""
    existentes = set(almacen.listar(PREFIJO_RESPALDOS))
    nuevas = [r for r in respaldos if r in existentes]
    documento = DocumentoJson(CLAVE_VISTOS, almacen=almacen)
    with documento.bloqueo():
        vistos = list(documento.leer([]) or [])
        vistos += [r for r in nuevas if r not in vistos]
        # Solo se recuerdan las copias que siguen existiendo
        documento.escribir([r for r in vistos if r in existentes])
    return len(nuevas)


__all__ = ["CLAVE_VISTOS", "avisos_de_datos", "marcar_avisos_vistos", "nombre_legible"]
