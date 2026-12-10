"""Lógica de dominio para alinear un material ingestado con una, varias o todas las clases del cronograma."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from modular_learning.core.domain.json_llm import parsear_json_llm
from modular_learning.core.ports.llm import LLMPort

logger = logging.getLogger(__name__)

UMBRAL_AFINIDAD = 60
ALCANCES_VALIDOS = ("clase", "varias_clases", "toda_la_asignatura")
_RE_ENCABEZADO = re.compile(r"^\s*#{1,3}\s+(.+)$", re.MULTILINE)


def _resultado_por_defecto(clase: int, peso: int, justificacion: str) -> dict[str, Any]:
    return {
        "alcance": "clase",
        "clase_asignada": clase,
        "peso_afinidad": peso,
        "clases_asignadas": [],
        "justificacion": justificacion,
        "subtemas_a_incorporar": [],
        "asignado": None,  # No evaluado: no se modifica ni se registra nada
    }


def muestrear_contenido(contenido_md: str, limite: int = 4500) -> str:
    """
    Construye un extracto representativo del documento para que la IA vea tanto el índice
    de secciones como el principio, la parte media y el final en materiales extensos.
    """
    texto = (contenido_md or "").strip()
    if len(texto) <= limite:
        return texto

    encabezados: list[str] = []
    largo_encabezados = 0
    for match in _RE_ENCABEZADO.finditer(texto):
        linea = match.group(0).strip()
        if largo_encabezados + len(linea) + 1 > 1800:
            break
        encabezados.append(linea)
        largo_encabezados += len(linea) + 1

    inicio = texto[:1500].strip()
    centro_inicio = max(0, (len(texto) // 2) - 600)
    medio = texto[centro_inicio : centro_inicio + 1200].strip()
    final = texto[-1200:].strip()

    partes: list[str] = []
    if encabezados:
        partes.append("ÍNDICE DE SECCIONES / DIAPOSITIVAS:\n" + "\n".join(encabezados))
    partes.append(f"INICIO DEL MATERIAL:\n{inicio}")
    partes.append(f"PARTE MEDIA DEL MATERIAL:\n{medio}")
    partes.append(f"FINAL DEL MATERIAL:\n{final}")
    return "\n\n---\n\n".join(partes)


def _construir_prompt(clases: list[dict[str, Any]], contenido_md: str, nombre_archivo: str) -> str:
    resumen_clases = "\n".join(
        f"Clase {idx} (Fecha: {c.get('fecha', 'S/F')}): {c.get('tema', 'Sin tema')} - "
        f"Contenido: {c.get('contenido', '')}"
        for idx, c in enumerate(clases, 1)
    )
    extracto = muestrear_contenido(contenido_md)
    return (
        "Eres un Arquitecto de Software y Evaluador Curricular experto. "
        "A continuación tienes la lista completa de clases oficiales del cronograma de la materia "
        "y un muestreo estructurado de un material recién ingestado.\n\n"
        f"CRONOGRAMA OFICIAL:\n{resumen_clases}\n\n"
        f"MUESTREO DEL NUEVO MATERIAL ({nombre_archivo}):\n{extracto}\n\n"
        "TAREA:\n"
        "1. Determina el alcance del material respecto al cronograma:\n"
        '   - "clase": corresponde específicamente a una sola clase.\n'
        '   - "varias_clases": cubre temas de 2 o más clases concretas del cronograma (por ejemplo, '
        "una unidad completa o un parcial).\n"
        '   - "toda_la_asignatura": es un material general o diapositivas integrales que abarcan '
        "prácticamente toda la asignatura de inicio a fin.\n"
        "2. Asigna un peso de afinidad (0 a 100) a cada clase pertinente e identifica los subtemas "
        "técnicos o herramientas que aporta el material.\n"
        "Devuelve ÚNICAMENTE un objeto JSON estructurado con este formato estricto:\n"
        "{\n"
        '  "alcance": "clase" | "varias_clases" | "toda_la_asignatura",\n'
        '  "clase_asignada": número_de_clase_principal (entero, ej: 3),\n'
        '  "peso_afinidad": afinidad_principal_de_0_a_100 (entero, ej: 85),\n'
        '  "clases_asignadas": [\n'
        '    {"clase": 3, "peso_afinidad": 85, "subtemas": ["subtema1"]}\n'
        "  ],\n"
        '  "justificacion": "Breve explicación de por qué este material tiene ese alcance.",\n'
        '  "subtemas_a_incorporar": ["subtema1", "subtema2"]\n'
        "}"
    )


def _limpiar_subtemas(valor: Any) -> list[str]:
    if not isinstance(valor, list):
        return []
    limpios: list[str] = []
    for item in valor:
        texto = str(item).strip()
        if texto and texto not in limpios:
            limpios.append(texto)
    return limpios


def asignar_a_toda_la_asignatura(
    clases: list[dict[str, Any]],
    nombre_archivo: str,
    justificacion: str = "Marcado manualmente para toda la asignatura.",
    subtemas: list[str] | None = None,
) -> dict[str, Any]:
    """Construye una alineación para todas las clases sin invocar al LLM."""
    if not clases:
        return _resultado_por_defecto(0, 0, "Cronograma vacío o inexistente")

    subtemas_limpios = _limpiar_subtemas(subtemas or [])
    clases_asignadas = [
        {
            "clase": idx,
            "clase_id": c.get("id"),
            "peso_afinidad": 100,
            "subtemas": list(subtemas_limpios),
        }
        for idx, c in enumerate(clases, 1)
    ]
    resultado: dict[str, Any] = {
        "alcance": "toda_la_asignatura",
        "clase_asignada": 1,
        "clase_id": clases[0].get("id"),
        "peso_afinidad": 100,
        "clases_asignadas": clases_asignadas,
        "justificacion": justificacion,
        "subtemas_a_incorporar": subtemas_limpios,
        "asignado": True,
    }
    aplicar_asignacion(clases, resultado, nombre_archivo)
    return resultado


def _normalizar_clases_asignadas(
    clases: list[dict[str, Any]],
    crudo: Any,
) -> list[dict[str, Any]]:
    if not isinstance(crudo, list):
        return []
    vistas: set[int] = set()
    normalizadas: list[dict[str, Any]] = []
    for item in crudo:
        if not isinstance(item, dict):
            continue
        try:
            num = int(item.get("clase", 0))
            peso = int(item.get("peso_afinidad", 0))
        except (ValueError, TypeError):
            continue
        if not (1 <= num <= len(clases)) or num in vistas:
            continue
        vistas.add(num)
        normalizadas.append(
            {
                "clase": num,
                "clase_id": clases[num - 1].get("id"),
                "peso_afinidad": max(0, min(100, peso)),
                "subtemas": _limpiar_subtemas(item.get("subtemas", [])),
            }
        )
    return normalizadas


def asignar_material_a_clase(
    clases: list[dict[str, Any]],
    contenido_md: str,
    nombre_archivo: str,
    llm: LLMPort,
) -> dict[str, Any]:
    """
    Evalúa con el LLM la afinidad del material contra las clases del cronograma.

    Soporta tres alcances: una clase, varias clases o toda la asignatura.
    Si la afinidad alcanza el umbral, modifica `clases` in situ añadiendo el material y los
    subtemas y retorna `asignado=True`. Con afinidad baja retorna `asignado=False` para que
    el caso de uso lo registre como material transversal, y `asignado=None` si no pudo evaluarse.
    La persistencia del cronograma es responsabilidad del llamador.
    """
    if not clases:
        return _resultado_por_defecto(0, 0, "Cronograma vacío o inexistente")

    prompt = _construir_prompt(clases, contenido_md, nombre_archivo)
    try:
        texto_respuesta = llm.generar_texto(prompt)
    except Exception:
        try:
            texto_respuesta = json.dumps(llm.generar_json_estructurado(prompt))
        except Exception as err:
            logger.warning("Error al consultar la IA para alinear '%s': %s", nombre_archivo, err)
            return _resultado_por_defecto(1, 50, "Error de comunicación con IA")

    try:
        resultado = parsear_json_llm(texto_respuesta)
        if not isinstance(resultado, dict):
            raise ValueError("El JSON parseado no es un diccionario.")
        peso = int(resultado.get("peso_afinidad", 0))
        clase_num = int(resultado.get("clase_asignada", 1))
    except (ValueError, TypeError) as parse_err:
        logger.error("Respuesta de alineación no válida: %s\n%s", parse_err, texto_respuesta)
        return _resultado_por_defecto(1, 50, f"Error de parseo JSON: {parse_err}")

    subtemas = _limpiar_subtemas(resultado.get("subtemas_a_incorporar", []))
    alcance_raw = str(resultado.get("alcance") or "").strip().lower()
    clases_asignadas = _normalizar_clases_asignadas(clases, resultado.get("clases_asignadas"))
    clases_afines = [c for c in clases_asignadas if c["peso_afinidad"] >= UMBRAL_AFINIDAD]

    if alcance_raw in ALCANCES_VALIDOS:
        alcance = alcance_raw
    elif len(clases_afines) >= len(clases) and len(clases) > 1:
        alcance = "toda_la_asignatura"
    elif len(clases_afines) > 1:
        alcance = "varias_clases"
    else:
        alcance = "clase"

    if alcance == "toda_la_asignatura":
        peso_final = max(peso, UMBRAL_AFINIDAD) if peso > 0 else 100
        por_num = {c["clase"]: c for c in clases_asignadas}
        clases_finales: list[dict[str, Any]] = []
        for idx, c in enumerate(clases, 1):
            existente = por_num.get(idx)
            clases_finales.append(
                {
                    "clase": idx,
                    "clase_id": c.get("id"),
                    "peso_afinidad": existente["peso_afinidad"] if existente else peso_final,
                    "subtemas": existente["subtemas"] if existente else [],
                }
            )
        resultado.update(
            alcance="toda_la_asignatura",
            peso_afinidad=peso_final,
            clase_asignada=1,
            clase_id=clases[0].get("id"),
            clases_asignadas=clases_finales,
            subtemas_a_incorporar=subtemas,
            asignado=True,
        )
        aplicar_asignacion(clases, resultado, nombre_archivo)
        return resultado

    if alcance == "varias_clases" and clases_afines:
        principal = max(clases_afines, key=lambda item: item["peso_afinidad"])
        subtemas_unidos = list(subtemas)
        for item in clases_afines:
            for sub in item["subtemas"]:
                if sub not in subtemas_unidos:
                    subtemas_unidos.append(sub)
        resultado.update(
            alcance="varias_clases",
            peso_afinidad=principal["peso_afinidad"],
            clase_asignada=principal["clase"],
            clase_id=principal["clase_id"],
            clases_asignadas=clases_afines,
            subtemas_a_incorporar=subtemas_unidos,
            asignado=True,
        )
        aplicar_asignacion(clases, resultado, nombre_archivo)
        return resultado

    # Caso de una sola clase (incluye compatibilidad con respuestas sin `alcance`/`clases_asignadas`)
    asignado = peso >= UMBRAL_AFINIDAD
    resultado.update(
        alcance="clase",
        peso_afinidad=peso,
        clase_asignada=clase_num,
        subtemas_a_incorporar=subtemas,
        asignado=asignado,
    )
    logger.debug("IA evaluó Clase %s con afinidad %s%%", clase_num, peso)

    if asignado:
        indice = clase_num - 1
        clase_target = clases[indice] if 0 <= indice < len(clases) else clases[0]
        num_real = (indice + 1) if 0 <= indice < len(clases) else 1
        # El id identifica la clase aunque el cronograma cambie mientras responde la IA
        resultado["clase_id"] = clase_target.get("id")
        resultado["clases_asignadas"] = [
            {
                "clase": num_real,
                "clase_id": clase_target.get("id"),
                "peso_afinidad": peso,
                "subtemas": list(subtemas),
            }
        ]
        aplicar_asignacion(clases, resultado, nombre_archivo)
    else:
        resultado["clases_asignadas"] = []

    return resultado


def _adjuntar_a_clase(destino: dict[str, Any], nombre_archivo: str, subtemas: list[str]) -> None:
    materiales = destino.setdefault("materiales_asociados", [])
    if nombre_archivo not in materiales:
        materiales.append(nombre_archivo)
    existentes = destino.setdefault("subtemas_adicionales", [])
    for sub in subtemas:
        sub_str = str(sub).strip()
        if sub_str and sub_str not in existentes:
            existentes.append(sub_str)


def aplicar_asignacion(
    clases: list[dict[str, Any]], resultado: dict[str, Any], nombre_archivo: str
) -> bool:
    """
    Añade el material y sus subtemas a la(s) clase(s) determinadas por la alineación,
    buscándolas por su id (o por su número si no tienen). Retorna False si no se modificó ninguna.
    """
    if not clases:
        return False

    alcance = str(resultado.get("alcance") or "clase").strip().lower()
    subtemas_globales = _limpiar_subtemas(resultado.get("subtemas_a_incorporar", []))

    if alcance == "toda_la_asignatura":
        subtemas_por_id: dict[Any, list[str]] = {}
        subtemas_por_num: dict[int, list[str]] = {}
        for item in resultado.get("clases_asignadas") or []:
            if not isinstance(item, dict):
                continue
            subs = _limpiar_subtemas(item.get("subtemas", []))
            if item.get("clase_id"):
                subtemas_por_id[item["clase_id"]] = subs
            try:
                subtemas_por_num[int(item.get("clase", 0))] = subs
            except (ValueError, TypeError):
                pass
        for idx, destino in enumerate(clases, 1):
            subs = subtemas_por_id.get(destino.get("id")) or subtemas_por_num.get(idx) or []
            combinados = list(subs)
            for s in subtemas_globales:
                if s not in combinados:
                    combinados.append(s)
            _adjuntar_a_clase(destino, nombre_archivo, combinados)
        return True

    clases_asignadas = resultado.get("clases_asignadas")
    if isinstance(clases_asignadas, list) and clases_asignadas:
        aplicadas = 0
        for item in clases_asignadas:
            if not isinstance(item, dict):
                continue
            peso_item = item.get("peso_afinidad", UMBRAL_AFINIDAD)
            try:
                if int(peso_item) < UMBRAL_AFINIDAD:
                    continue
            except (ValueError, TypeError):
                pass
            cid = item.get("clase_id")
            if cid:
                destino = next((c for c in clases if c.get("id") == cid), None)
            else:
                try:
                    indice = int(item.get("clase", 1)) - 1
                except (ValueError, TypeError):
                    indice = 0
                destino = clases[indice] if 0 <= indice < len(clases) else None
            if destino is None:
                continue
            subs_item = _limpiar_subtemas(item.get("subtemas", []))
            if not subs_item and len(clases_asignadas) == 1:
                subs_item = subtemas_globales
            _adjuntar_a_clase(destino, nombre_archivo, subs_item)
            aplicadas += 1
        return aplicadas > 0

    clase_id = resultado.get("clase_id")
    if clase_id:
        destino = next((c for c in clases if c.get("id") == clase_id), None)
    else:
        indice = int(resultado.get("clase_asignada", 1)) - 1
        destino = clases[indice] if 0 <= indice < len(clases) else clases[0]
    if destino is None:
        return False
    _adjuntar_a_clase(destino, nombre_archivo, subtemas_globales)
    return True


def item_material_transversal(nombre_archivo: str, resultado: dict[str, Any]) -> dict[str, Any]:
    """Construye la entrada de material transversal para un material sin clase afín."""
    return {
        "archivo": nombre_archivo,
        "justificacion": resultado.get("justificacion", ""),
        "subtemas": resultado.get("subtemas_a_incorporar", []),
        "peso_afinidad": resultado.get("peso_afinidad", 0),
    }


__all__ = [
    "ALCANCES_VALIDOS",
    "UMBRAL_AFINIDAD",
    "aplicar_asignacion",
    "asignar_a_toda_la_asignatura",
    "asignar_material_a_clase",
    "item_material_transversal",
    "muestrear_contenido",
]
