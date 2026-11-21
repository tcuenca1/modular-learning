"""Adaptador para cualquier API de chat compatible con OpenAI (`/chat/completions`).

Sirve para OpenAI, Groq, OpenRouter, DeepSeek, Ollama o LM Studio cambiando solo la URL base, la
clave y el modelo (ver `docs/DESPLIEGUE.md`). Usa la biblioteca estándar (`urllib`): no añade
dependencias. Mantiene el comportamiento del adaptador de Gemini: reintenta los fallos pasajeros
con espera creciente, pasa al modelo de respaldo si el principal sigue saturado y avisa con
`LLMNoDisponible` (mensaje apto para el estudiante) cuando no hay forma de responder.
"""

from __future__ import annotations

import base64
import io
import json
import math
import os
import socket
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from typing import Any, TypeVar

from modular_learning.core.domain.json_llm import parsear_json_tolerante
from modular_learning.core.ports.llm import LLMAdapterBase, LLMNoDisponible, MensajeHistorial

T = TypeVar("T")

URL_BASE_POR_DEFECTO = "https://api.openai.com/v1"
MODELO_POR_DEFECTO = "gpt-4o-mini"
ESPERAS_REINTENTO = (1.5, 3.0, 6.0)
ESPERAS_LIMITE = (20.0, 40.0, 60.0)
TIEMPO_MAXIMO_SEGUNDOS = 120.0
# Tope de una respuesta del proveedor (también la suma de un streaming): no se lee sin límite
TAMANO_MAXIMO_RESPUESTA = 20 * 1024 * 1024
ESPERA_MAXIMA_REINTENTO = 60.0
MENSAJE_SIN_CONEXION = (
    "No se puede conectar con el servidor de IA configurado. Comprueba que está encendido y "
    "accesible desde el servidor de Modular Learning."
)
_ESTADOS_TRANSITORIOS = {500, 502, 503, 504, 529}

MENSAJE_SIN_CONFIGURAR = (
    "La IA no está configurada: con ML_PROVEEDOR_IA=openai define OPENAI_API_KEY (o, para un "
    "servidor local como Ollama, OPENAI_BASE_URL) y reinicia la aplicación."
)


class _SinRedirecciones(urllib.request.HTTPRedirectHandler):
    """
    No sigue redirecciones: urllib reenviaría la cabecera `Authorization` (la clave) al host de
    destino. Una 3xx llega como error y se informa.
    """

    def redirect_request(self, *_args: Any, **_kwargs: Any) -> None:
        return None


_ABRIR_SIN_REDIRECCIONES = urllib.request.build_opener(_SinRedirecciones()).open


class _ErrorHTTP(Exception):
    """Respuesta de error del proveedor, con su código y la espera que pida (Retry-After)."""

    def __init__(self, estado: int, mensaje: str, espera: float | None = None):
        super().__init__(f"HTTP {estado}: {mensaje}")
        self.estado = estado
        self.espera = espera


def configuracion() -> dict[str, str]:
    """URL base, clave, modelo y respaldo leídos del entorno en este momento."""
    return {
        "url_base": (os.getenv("OPENAI_BASE_URL") or URL_BASE_POR_DEFECTO).strip().rstrip("/"),
        "clave": (os.getenv("OPENAI_API_KEY") or "").strip(),
        "modelo": (os.getenv("OPENAI_MODEL") or MODELO_POR_DEFECTO).strip(),
        "respaldo": (os.getenv("OPENAI_MODELO_RESPALDO") or "").strip(),
    }


def configurado() -> bool:
    """Hay clave, o la URL base no es la de OpenAI (un servidor local puede no pedirla)."""
    conf = configuracion()
    return bool(conf["clave"]) or conf["url_base"] != URL_BASE_POR_DEFECTO


def _texto_de_partes(partes: Any) -> str:
    if isinstance(partes, str):
        return partes
    textos = []
    for p in partes or []:
        if isinstance(p, str):
            textos.append(p)
        elif isinstance(p, dict) and "text" in p:
            textos.append(str(p["text"]))
        else:
            textos.append(str(getattr(p, "text", p)))
    return "\n".join(textos)


def mensajes_chat(prompt: Any, contexto_previo: list[Any] | None = None) -> list[dict[str, Any]]:
    """
    Historial del núcleo ({"role": "user"|"model", "parts": [...]}) en el formato de OpenAI
    ({"role": "user"|"assistant", "content": "..."}), seguido del mensaje nuevo.
    """
    mensajes: list[dict[str, Any]] = []
    for item in contexto_previo or []:
        if not isinstance(item, dict):
            continue
        rol = str(item.get("role", "user"))
        rol = (
            "assistant"
            if rol in ("model", "assistant")
            else "system"
            if rol == "system"
            else "user"
        )
        contenido = item.get("content", item.get("parts", ""))
        mensajes.append({"role": rol, "content": _texto_de_partes(contenido)})
    mensajes.append({"role": "user", "content": prompt})
    return mensajes


class LLMOpenAICompatible(LLMAdapterBase):
    """Implementa LLMPort contra `POST {url_base}/chat/completions`."""

    def __init__(self, abrir: Callable[..., Any] | None = None):
        conf = configuracion()
        self.url_base = conf["url_base"]
        self._clave = conf["clave"]
        self.modelo_nombre = conf["modelo"]
        self.modelo_respaldo = conf["respaldo"]
        self._esperas = ESPERAS_REINTENTO
        self._esperas_limite = ESPERAS_LIMITE
        self._dormir: Callable[[float], None] = time.sleep
        self._abrir = abrir or _ABRIR_SIN_REDIRECCIONES

    # ------------------------------------------------------------------ HTTP
    def _peticion(self, cuerpo: dict[str, Any]) -> urllib.request.Request:
        if not (self._clave or self.url_base != URL_BASE_POR_DEFECTO):
            raise LLMNoDisponible(MENSAJE_SIN_CONFIGURAR)
        cabeceras = {"Content-Type": "application/json", "Accept": "application/json"}
        if self._clave:
            cabeceras["Authorization"] = f"Bearer {self._clave}"
        return urllib.request.Request(
            f"{self.url_base}/chat/completions",
            data=json.dumps(cuerpo).encode("utf-8"),
            headers=cabeceras,
            method="POST",
        )

    def _enviar(self, cuerpo: dict[str, Any]) -> Any:
        """Abre la petición; traduce los errores HTTP a _ErrorHTTP (sin la clave en el texto)."""
        try:
            return self._abrir(self._peticion(cuerpo), timeout=TIEMPO_MAXIMO_SEGUNDOS)
        except urllib.error.HTTPError as e:
            try:
                detalle = json.loads(e.read().decode("utf-8", "replace"))
                mensaje = str((detalle.get("error") or {}).get("message") or detalle)[:300]
            except Exception:
                mensaje = str(e.reason)[:300]
            valor = e.headers.get("Retry-After") if e.headers else None
            raise _ErrorHTTP(e.code, self._sin_clave(mensaje), _segundos(valor)) from e

    def _sin_clave(self, texto: str) -> str:
        """Quita la clave de un texto (por si el proveedor la repite en su mensaje de error)."""
        return texto.replace(self._clave, "***") if self._clave else texto

    @staticmethod
    def _es_limite(e: Exception) -> bool:
        return isinstance(e, _ErrorHTTP) and e.estado == 429

    @staticmethod
    def _es_transitorio(e: Exception) -> bool:
        if isinstance(e, _ErrorHTTP):
            return e.estado in _ESTADOS_TRANSITORIOS
        return isinstance(e, (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError))

    def _modelos(self) -> list[str]:
        modelos = [self.modelo_nombre]
        if self.modelo_respaldo and self.modelo_respaldo != self.modelo_nombre:
            modelos.append(self.modelo_respaldo)
        return modelos

    def _esperar_reintento(self, e: Exception, limites: int, transitorios: int) -> tuple[int, int]:
        """Duerme antes del siguiente intento y devuelve los contadores; -1 si ya no toca."""
        if self._es_limite(e) and limites < len(self._esperas_limite):
            espera = getattr(e, "espera", None) or self._esperas_limite[limites]
            self._dormir(min(espera, ESPERA_MAXIMA_REINTENTO))
            return limites + 1, transitorios
        if self._es_transitorio(e) and transitorios < len(self._esperas):
            self._dormir(self._esperas[transitorios])
            return limites, transitorios + 1
        return -1, -1

    def _llamar(self, operacion: Callable[[str], T]) -> T:
        ultimo: Exception | None = None
        for modelo in self._modelos():
            limites = transitorios = 0
            while True:
                try:
                    return operacion(modelo)
                except (LLMNoDisponible, json.JSONDecodeError):
                    raise
                except Exception as e:
                    if not (self._es_limite(e) or self._es_transitorio(e)):
                        raise RuntimeError(
                            f"El proveedor de IA rechazó la petición: {self._sin_clave(str(e))}"
                        ) from e
                    limites, transitorios = self._esperar_reintento(e, limites, transitorios)
                    if limites < 0:
                        ultimo = e
                        break  # siguiente modelo (respaldo), si hay
        raise _no_disponible(ultimo) from ultimo

    def _completar(self, modelo: str, mensajes: list[dict[str, Any]], json_objeto: bool) -> str:
        cuerpo: dict[str, Any] = {"model": modelo, "messages": mensajes}
        if json_objeto:
            cuerpo["response_format"] = {"type": "json_object"}
        with self._enviar(cuerpo) as respuesta:
            crudo = respuesta.read(TAMANO_MAXIMO_RESPUESTA + 1)
        if len(crudo) > TAMANO_MAXIMO_RESPUESTA:
            raise RuntimeError("La respuesta del proveedor de IA es demasiado grande.")
        datos = json.loads(crudo.decode("utf-8"))
        try:
            return str(datos["choices"][0]["message"]["content"] or "")
        except (KeyError, IndexError, TypeError) as e:
            raise RuntimeError("El proveedor de IA devolvió una respuesta sin texto.") from e

    # ------------------------------------------------------------------ LLMPort
    def generar_texto(
        self,
        prompt: str,
        contexto_previo: list[MensajeHistorial] | None = None,
        formato_json: bool = False,
    ) -> str:
        mensajes = mensajes_chat(prompt, contexto_previo)
        return self._llamar(lambda modelo: self._completar(modelo, mensajes, formato_json))

    def generar_json_estructurado(self, prompt: str) -> dict[str, Any]:
        mensajes = mensajes_chat(prompt)
        texto = self._llamar(lambda modelo: self._completar(modelo, mensajes, True))
        try:
            return parsear_json_tolerante(texto)
        except json.JSONDecodeError as e:
            raise RuntimeError("El proveedor de IA no devolvió JSON válido.") from e

    def generar_texto_con_archivo(self, archivo_inline: dict, prompt: str) -> str:
        """
        Imágenes: se envían como `image_url` (el modelo debe admitir visión). PDF: se envía su
        texto, porque no todos los proveedores compatibles aceptan archivos. Otros tipos: error.
        """
        mime = str(archivo_inline.get("mime_type") or "application/pdf")
        datos = archivo_inline.get("data")
        ruta = archivo_inline.get("path")
        if datos is None and ruta:
            with open(ruta, "rb") as f:
                datos = f.read()
        datos = datos or b""
        if mime.startswith("image/"):
            url = f"data:{mime};base64,{base64.b64encode(datos).decode('ascii')}"
            contenido: Any = [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": url}},
            ]
        elif mime == "application/pdf":
            contenido = f"{prompt}\n\n--- Texto del documento ---\n{_texto_pdf(datos)}"
        else:
            raise RuntimeError(f"El proveedor de IA configurado no admite archivos {mime}.")
        mensajes = [{"role": "user", "content": contenido}]
        return self._llamar(lambda modelo: self._completar(modelo, mensajes, False))

    def generar_respuesta_stream(
        self, prompt: str, contexto_previo: list[MensajeHistorial] | None = None
    ) -> Iterator[str]:
        """
        Texto en streaming (SSE). Como en Gemini: si falla antes de emitir nada se reintenta (y
        se prueba el respaldo); si falla a mitad, LLMNoDisponible para que la web ofrezca
        reintentar el paso sin repetir texto.
        """
        mensajes = mensajes_chat(prompt, contexto_previo)
        ultimo: Exception | None = None
        for modelo in self._modelos():
            limites = transitorios = 0
            while True:
                emitido = False
                try:
                    cuerpo = {"model": modelo, "messages": mensajes, "stream": True}
                    with self._enviar(cuerpo) as respuesta:
                        for trozo in _leer_sse(respuesta):
                            emitido = True
                            yield trozo
                    return
                except LLMNoDisponible:
                    raise
                except Exception as e:
                    recuperable = self._es_limite(e) or self._es_transitorio(e)
                    if not recuperable:
                        raise RuntimeError(
                            f"El proveedor de IA rechazó la petición: {self._sin_clave(str(e))}"
                        ) from e
                    if emitido:
                        raise LLMNoDisponible(
                            "La explicación se interrumpió porque el servicio de IA falló. "
                            "Pulsa «Reintentar» para generarla de nuevo."
                        ) from e
                    limites, transitorios = self._esperar_reintento(e, limites, transitorios)
                    if limites < 0:
                        ultimo = e
                        break
        raise _no_disponible(ultimo) from ultimo


def _segundos(valor: str | None) -> float | None:
    """Segundos de un `Retry-After` numérico; None si falta, no es un número finito o es ≤ 0."""
    try:
        segundos = float(valor) if valor else None
    except ValueError:
        return None
    if segundos is None or not math.isfinite(segundos) or segundos <= 0:
        return None
    return segundos


def _no_disponible(ultimo: Exception | None) -> LLMNoDisponible:
    """El aviso para el estudiante: sin conexión (servidor apagado) o saturado."""
    if ultimo is not None and not isinstance(ultimo, _ErrorHTTP):
        return LLMNoDisponible(MENSAJE_SIN_CONEXION)
    return LLMNoDisponible()


def _leer_sse(respuesta: Any) -> Iterator[str]:
    """Trozos de texto de un flujo `text/event-stream` de chat/completions."""
    leidos = 0
    for linea_bytes in respuesta:
        leidos += len(linea_bytes)
        if leidos > TAMANO_MAXIMO_RESPUESTA:
            raise RuntimeError("La respuesta del proveedor de IA es demasiado grande.")
        linea = linea_bytes.decode("utf-8", "replace").strip()
        if not linea.startswith("data:"):
            continue
        dato = linea[5:].strip()
        if dato == "[DONE]":
            return
        try:
            evento = json.loads(dato)
        except json.JSONDecodeError:
            continue
        for opcion in evento.get("choices") or []:
            texto = (opcion.get("delta") or {}).get("content")
            if texto:
                yield str(texto)


def _texto_pdf(datos: bytes) -> str:
    from pypdf import PdfReader

    lector = PdfReader(io.BytesIO(datos))
    return "\n\n".join((pagina.extract_text() or "") for pagina in lector.pages).strip()


__all__ = [
    "MENSAJE_SIN_CONFIGURAR",
    "LLMOpenAICompatible",
    "configuracion",
    "configurado",
    "mensajes_chat",
]
