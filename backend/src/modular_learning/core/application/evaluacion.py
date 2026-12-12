"""Servicio de aplicación para el motor de recuerdo activo y evaluación adaptativa."""

from __future__ import annotations

import json
import random
import re
from typing import Any

from modular_learning.core.application.repaso import RepasoService
from modular_learning.core.domain.materias import (
    MateriaNoEncontrada,
    filtro_materia,
    resolver_materia,
    slug_de_filtro,
)
from modular_learning.core.domain.tipos import Pregunta
from modular_learning.core.ports.llm import LLMPort
from modular_learning.core.ports.repositorios import CronogramaRepo, MateriaRepo

PREGUNTAS_POR_DEFECTO = 3
MAX_PREGUNTAS = 10

LETRAS = "ABCD"
_PREFIJO_OPCION = re.compile(r"^\s*[A-Da-d][\)\.\-:]\s*")


def _limpiar_opcion(texto: str) -> str:
    """Quita el prefijo de letra ('A) ', 'b.', etc.) de una opción."""
    return _PREFIJO_OPCION.sub("", str(texto)).strip()


def mezclar_opciones(pregunta: dict, rng: random.Random | None = None) -> dict:
    """
    Elimina sesgos del LLM: quita las letras, baraja las opciones, y vuelve a etiquetarlas A-D
    de modo que la respuesta correcta quede en una posición aleatoria.
    """
    rng = rng or random.Random()
    opciones = [_limpiar_opcion(o) for o in pregunta.get("opciones", [])]
    if not opciones or len(opciones) > len(LETRAS):
        raise ValueError(f"La pregunta debe tener entre 1 y {len(LETRAS)} opciones.")
    correcta_bruta = str(pregunta.get("respuesta_correcta", ""))
    correcta = _limpiar_opcion(correcta_bruta)

    if correcta not in opciones:
        m = re.match(r"^\s*([A-Da-d])\b", correcta_bruta)
        if m and "ABCD".index(m.group(1).upper()) < len(pregunta.get("opciones", [])):
            correcta = opciones[LETRAS.index(m.group(1).upper())]
        else:
            raise ValueError("La respuesta correcta no coincide con ninguna opción.")

    rng.shuffle(opciones)
    etiquetadas = [f"{LETRAS[i]}) {o}" for i, o in enumerate(opciones)]
    return {
        "enunciado": pregunta.get("enunciado", ""),
        "opciones": etiquetadas,
        "respuesta_correcta": etiquetadas[opciones.index(correcta)],
    }


class EvaluacionService:
    """Caso de uso para la generación y calificación de quizzes académicos."""

    def __init__(
        self,
        llm: LLMPort,
        cronograma_repo: CronogramaRepo,
        materia_repo: MateriaRepo | None = None,
        repaso: RepasoService | None = None,
        proyectos_service: Any | None = None,
    ):
        self.llm = llm
        self.cronograma_repo = cronograma_repo
        self.materia_repo = materia_repo
        self.repaso = repaso
        self.proyectos_service = proyectos_service

    def _nombre_materia(self, nombre_cronograma: str) -> str:
        """Usa el nombre del catálogo (con su escritura real) si la asignatura está registrada."""
        if self.materia_repo:
            m_obj = resolver_materia(self.materia_repo.listar(), nombre_cronograma)
            if m_obj:
                return m_obj.nombre
        return nombre_cronograma

    def obtener_temas_completados(self, materia: str | None = None) -> list[dict[str, str]]:
        """
        Obtiene las clases completadas como [{materia, tema}] a través de los cronogramas.
        Con `materia` solo devuelve las de esa asignatura (se compara por slug).
        """
        # Valida antes de tocar nada («!!!» no es «todas») y reconoce nombres antiguos
        catalogo = self.materia_repo.listar() if self.materia_repo and materia else None
        es_de = filtro_materia(materia, catalogo)
        buscada = slug_de_filtro(materia)
        cronogramas = self.cronograma_repo.listar_cronogramas()
        if not cronogramas:
            raise FileNotFoundError(
                "No se encontraron cronogramas en data/schedules/. Ejecuta 'ml es' para extraer sílabos."
            )

        temas_completados: list[dict[str, str]] = []
        con_cronograma = False
        for clave_cronograma, clases in cronogramas.items():
            nombre = self._nombre_materia(clave_cronograma)
            if not es_de(nombre, clave_cronograma):
                continue
            con_cronograma = True
            for clase in clases:
                if str(clase.get("estado", "")).lower() == "completado":
                    tema = clase.get("tema")
                    item = {"materia": nombre, "tema": str(tema)}
                    if tema and item not in temas_completados:
                        temas_completados.append(item)
        if buscada and not con_cronograma and not self._en_catalogo(buscada):
            raise MateriaNoEncontrada(
                f"No encuentro la asignatura «{(materia or '').strip()[:80]}»."
            )
        return temas_completados

    def _en_catalogo(self, slug: str) -> bool:
        """La asignatura existe aunque todavía no tenga cronograma."""
        if self.materia_repo is None:
            return False
        return resolver_materia(self.materia_repo.listar(), slug) is not None

    def generar_quiz(
        self, materia: str | None = None, cantidad: int = PREGUNTAS_POR_DEFECTO
    ) -> list[Pregunta]:
        """
        Genera un quiz de opción múltiple usando temas completados, de todas las asignaturas
        o solo de `materia`. `cantidad` se limita a MAX_PREGUNTAS.
        """
        cantidad = max(1, min(int(cantidad), MAX_PREGUNTAS))
        temas_completados = self.obtener_temas_completados(materia)
        if not temas_completados:
            if materia and materia.strip():
                raise ValueError(
                    f"«{materia.strip()[:80]}» aún no tiene clases completadas. Estudia una clase "
                    "de esa asignatura para desbloquear su repaso."
                )
            raise ValueError(
                "No hay temas marcados con estado 'completado' en los cronogramas. "
                "Completa sesiones de estudio con 'ml init' para desbloquear el quiz de repaso activo."
            )

        bloque_proyectos = ""
        if self.proyectos_service:
            materias_en_quiz = list(dict.fromkeys(t["materia"] for t in temas_completados))
            if materia and materia.strip():
                ctx = self.proyectos_service.obtener_contexto_practico_materia(
                    materias_en_quiz[0], max_caracteres=1200
                )
                if ctx:
                    bloque_proyectos = (
                        "\n\nCONTEXTO PRÁCTICO DEL ESTUDIANTE (Proyectos vinculados):\n"
                        f"{ctx}\n"
                        "Si aplica al tema, incluye al menos una pregunta práctica aplicada a "
                        "escenarios o componentes de sus proyectos reales."
                    )

        prompt = f"""
Actúa como un profesor experto y evaluador académico riguroso. Basándote exclusivamente en las siguientes clases que el estudiante ya ha completado (materia y tema):
{json.dumps(temas_completados, ensure_ascii=False)}{bloque_proyectos}

Genera exactamente {cantidad} preguntas de opción múltiple de nivel técnico avanzado basadas en dichas clases.

REGLAS ANTI-PATRÓN (obligatorias, el quiz no debe ser adivinable por su forma):
- Las 4 opciones de cada pregunta deben tener una LONGITUD y nivel de detalle similares (diferencia máxima de ~20% en caracteres). La opción correcta NO debe ser la más larga ni la más detallada.
- Los distractores deben ser plausibles, técnicamente creíbles y basarse en errores conceptuales comunes; nada de opciones absurdas ni evidentemente falsas.
- Evita palabras absolutas como "siempre" o "nunca" solo en los distractores, y evita frases como "todas las anteriores" o "ninguna de las anteriores".
- Varía la posición de la respuesta correcta entre las preguntas.

REGLAS DE TRAZABILIDAD:
- En "materia" y "tema" copia EXACTAMENTE la materia y el tema de la clase de la lista en la que se basa la pregunta.
- En "explicacion" justifica en una o dos oraciones por qué la respuesta correcta lo es.
- Si la pregunta incluye fórmulas, escríbelas en LaTeX entre signos de dólar.

Devuelve la respuesta en formato JSON estricto con la siguiente estructura exacta:
{{
  "preguntas": [
    {{
      "materia": "Materia de la clase",
      "tema": "Tema de la clase",
      "enunciado": "Texto de la pregunta...",
      "opciones": ["A) Opción 1", "B) Opción 2", "C) Opción 3", "D) Opción 4"],
      "respuesta_correcta": "A) Opción 1",
      "explicacion": "Por qué es la correcta."
    }}
  ]
}}
Devuelve ÚNICAMENTE el JSON válido, sin bloques markdown de código adicionales ni texto introductorio.
"""
        respuesta_json = self.llm.generar_json_estructurado(prompt)
        if isinstance(respuesta_json, list):
            preguntas_brutas = respuesta_json
        else:
            preguntas_brutas = respuesta_json.get("preguntas", [])

        preguntas: list[Pregunta] = []
        for p in preguntas_brutas:
            try:
                mezclada = mezclar_opciones(p)
            except (ValueError, AttributeError, TypeError):
                continue
            # Sin «materia» la pregunta no crearía tarjeta de repaso: se deduce de las clases
            materia_p = str(p.get("materia") or "").strip() or _materia_probable(
                temas_completados, str(p.get("tema") or "")
            )
            preguntas.append(
                {
                    **mezclada,
                    "materia": self._nombre_materia(materia_p),
                    "tema": str(p.get("tema") or ""),
                    "explicacion": str(p.get("explicacion") or ""),
                }
            )

        if not preguntas:
            raise RuntimeError("El LLM no generó preguntas válidas para el quiz.")
        return preguntas[:cantidad]  # el modelo a veces devuelve más de las pedidas

    def comprobar_pregunta(self, pregunta: Pregunta, respuesta: str) -> dict[str, Any]:
        """Comprueba una sola pregunta al instante sin alterar el repaso espaciado."""
        correcta = str(pregunta.get("respuesta_correcta", ""))
        correcta_norm = correcta.strip().lower()
        ok = bool(correcta_norm) and respuesta.strip().lower() == correcta_norm
        return {
            "correcto": ok,
            "respuesta_correcta": correcta,
            "explicacion": str(pregunta.get("explicacion", "")),
        }

    def evaluar_respuestas(
        self, preguntas: list[Pregunta], respuestas: list[str]
    ) -> dict[str, Any]:
        """Evalúa las respuestas y, si hay repaso espaciado, reprograma cada pregunta."""
        detalle = []
        aciertos = 0
        for idx, p in enumerate(preguntas):
            elegida = respuestas[idx] if idx < len(respuestas) else ""
            correcta = p.get("respuesta_correcta", "")
            correcta_norm = str(correcta).strip().lower()
            ok = bool(correcta_norm) and elegida.strip().lower() == correcta_norm
            aciertos += int(ok)
            detalle.append(
                {
                    "correcto": ok,
                    "respuesta_correcta": correcta,
                    "elegida": elegida,
                    "materia": p.get("materia", ""),
                    "tema": p.get("tema", ""),
                    "explicacion": p.get("explicacion", ""),
                }
            )

        if self.repaso:
            self.repaso.registrar_resultados(preguntas, detalle)

        total = len(preguntas)
        return {
            "aciertos": aciertos,
            "total": total,
            "porcentaje": round(aciertos / total * 100) if total else 0,
            "detalle": detalle,
        }


def _materia_probable(temas_completados: list[dict[str, str]], tema: str) -> str:
    """
    La asignatura de una pregunta que no la trae: la de su tema, o la única asignatura de las
    clases usadas. Vacío si no se puede saber.
    """
    clave = " ".join(tema.lower().split())
    for item in temas_completados:
        if clave and " ".join(item["tema"].lower().split()) == clave:
            return item["materia"]
    materias = {item["materia"] for item in temas_completados}
    return materias.pop() if len(materias) == 1 else ""


__all__ = [
    "MAX_PREGUNTAS",
    "PREGUNTAS_POR_DEFECTO",
    "EvaluacionService",
    "mezclar_opciones",
]
