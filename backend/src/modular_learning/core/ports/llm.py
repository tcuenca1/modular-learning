from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from typing import Any, Literal, TypedDict


class MensajeHistorial(TypedDict):
    """
    Un mensaje de la conversación que se reenvía al modelo como contexto (`contexto_previo`).

    `role` es quién habla: «user» (el estudiante o la aplicación) o «model» (la IA). `parts` son
    los trozos de texto del mensaje, en orden; hoy siempre es uno. Es el formato de Gemini: los
    adaptadores de otros proveedores lo traducen (el de OpenAI, «model» → «assistant»).
    """

    role: Literal["user", "model"]
    parts: list[str]


class LLMNoDisponible(RuntimeError):
    """
    El modelo no pudo responder por un problema pasajero (saturación, caída, límite de uso) aun
    después de reintentar. El mensaje es apto para mostrarlo al estudiante.
    """

    def __init__(
        self,
        mensaje: str = (
            "El servicio de IA está saturado en este momento. "
            "Espera unos segundos e inténtalo de nuevo."
        ),
    ):
        super().__init__(mensaje)


class CuotaIAAgotada(LLMNoDisponible):
    """La cuenta ya gastó sus consultas de IA del día. El mensaje dice cuándo vuelven."""


class LLMAdapterBase(ABC):
    """
    Puerto base (Abstract Base Class) para la abstracción de Modelos de Lenguaje (LLM).
    Permite desacoplar la lógica de negocio de proveedores específicos (Gemini, OpenAI, Anthropic, etc.).
    """

    @abstractmethod
    def generar_texto(
        self,
        prompt: str,
        contexto_previo: list[MensajeHistorial] | None = None,
        formato_json: bool = False,
    ) -> str:
        """
        Envía un prompt de texto y retorna la respuesta, con historial opcional. `formato_json`
        pide al modelo que responda solo JSON (texto sin interpretar).
        """

    @abstractmethod
    def generar_texto_con_archivo(self, archivo_inline: dict, prompt: str) -> str:
        """Envía un archivo multimedia (PDF/imagen) junto con un prompt y retorna la respuesta generada.

        `archivo_inline` acepta {"mime_type", "path"} y opcionalmente "data" (bytes); si no se
        proveen bytes, el adaptador lee el archivo desde "path".
        """

    @abstractmethod
    def generar_json_estructurado(self, prompt: str) -> dict[str, Any]:
        """Envía un prompt exigiendo un Structured Output en formato JSON y retorna el diccionario parseado."""

    @abstractmethod
    def generar_respuesta_stream(
        self, prompt: str, contexto_previo: list[MensajeHistorial] | None = None
    ) -> Iterator[str]:
        """Envía un prompt y retorna un generador que produce chunks de texto en tiempo real (streaming)."""


LLMPort = LLMAdapterBase

__all__ = [
    "CuotaIAAgotada",
    "LLMAdapterBase",
    "LLMNoDisponible",
    "LLMPort",
    "MensajeHistorial",
]
