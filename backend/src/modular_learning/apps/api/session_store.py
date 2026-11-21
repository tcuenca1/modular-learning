"""Sesiones de tutoría activas y quizzes generados.

Los quizzes viven solo en memoria. Las sesiones de tutoría también se guardan en el almacén de
la cuenta (`tutoria/sesiones/<id>.json`): si el servidor se reinicia (Render lo duerme tras un
rato sin uso) la tutoría en curso se retoma donde estaba. La memoria sigue siendo la vía rápida.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from typing import Any

from modular_learning.apps.api.generacion import RegistroGeneraciones
from modular_learning.core.application.tutoria import SesionTutoria
from modular_learning.infrastructure.persistence.almacen import DocumentoJson, cuenta_actual

logger = logging.getLogger("modular_learning.api")

PREFIJO_SESIONES = "tutoria/sesiones/"
# Una tutoría sin actividad en una semana ya no se retoma (y su documento se borra)
CADUCIDAD_SESION_SEGUNDOS = 7 * 24 * 3600


def _clave(identificador: str) -> str:
    """Con login, las sesiones y quizzes son de la cuenta que los creó: otra no puede usarlos."""
    return f"{cuenta_actual() or ''}:{identificador}"


def _documento(sesion_id: str) -> DocumentoJson | None:
    """Documento de la sesión en el almacén de la cuenta actual; None si el id no es válido."""
    if not sesion_id or len(sesion_id) > 64 or not sesion_id.isalnum():
        return None
    return DocumentoJson(f"{PREFIJO_SESIONES}{sesion_id}.json")


def _serializar(sesion: SesionTutoria, intentos: int = 3) -> dict[str, Any]:
    """
    `a_dict()` reintentando si otro hilo cambia la sesión justo mientras se copia (el hilo que
    genera un paso añade al historial y a las explicaciones).
    """
    for intento in range(intentos):
        try:
            return sesion.a_dict()
        except RuntimeError:  # «dictionary changed size during iteration»
            if intento == intentos - 1:
                raise
    raise AssertionError("inalcanzable")


class SessionStore:
    """Adaptador de estado de la capa API: memoria y, para las tutorías, el almacén."""

    def __init__(self, persistir: bool = True, ahora: Callable[[], float] = time.time) -> None:
        self._sesiones: dict[str, SesionTutoria] = {}
        self._quizzes: dict[str, list[dict[str, Any]]] = {}
        self._persistir = persistir
        self._ahora = ahora
        # Un candado por sesión: serializar y escribir van juntos, así una escritura con el
        # estado viejo no puede terminar después de otra con el nuevo (paso y duda a la vez)
        self._candados: dict[str, threading.Lock] = {}
        self._guarda_candados = threading.Lock()
        # Explicaciones de pasos que siguen generándose aunque el navegador se vaya
        self.generaciones = RegistroGeneraciones()

    # ------------------------------------------------------------------ tutorías
    def guardar_sesion(self, sesion_id: str, sesion: SesionTutoria) -> None:
        nueva = _clave(sesion_id) not in self._sesiones
        self._sesiones[_clave(sesion_id)] = sesion
        self.persistir_sesion(sesion_id)
        if nueva and self._persistir:
            self._barrer_caducadas()

    def _barrer_caducadas(self) -> None:
        """
        Borra del almacén de la cuenta las tutorías sin actividad en CADUCIDAD_SESION_SEGUNDOS.
        Se hace al iniciar una tutoría nueva (algo poco frecuente), no en cada petición.
        """
        try:
            almacen = DocumentoJson(PREFIJO_SESIONES + "x.json").almacen
            for clave in almacen.listar(PREFIJO_SESIONES):
                documento = DocumentoJson(clave, almacen=almacen)
                datos = documento.leer(None)
                actualizada = float(datos.get("actualizada", 0)) if isinstance(datos, dict) else 0
                if self._ahora() - actualizada > CADUCIDAD_SESION_SEGUNDOS:
                    almacen.eliminar(clave)
                    self._sesiones.pop(
                        _clave(clave[len(PREFIJO_SESIONES) :].removesuffix(".json")), None
                    )
        except Exception as e:  # limpiar es secundario: nunca debe impedir empezar una tutoría
            logger.warning("No se pudieron borrar las tutorías caducadas: %s", e)

    def persistir_sesion(self, sesion_id: str) -> None:
        """Guarda en el almacén el estado actual de la sesión (tras cada cambio)."""
        sesion = self._sesiones.get(_clave(sesion_id))
        documento = _documento(sesion_id) if self._persistir else None
        if sesion is None or documento is None:
            return
        with self._guarda_candados:
            candado = self._candados.setdefault(_clave(sesion_id), threading.Lock())
        with candado:
            try:
                datos = _serializar(sesion)
                documento.escribir({"actualizada": self._ahora(), "sesion": datos})
            except Exception as e:  # la tutoría sigue en memoria aunque no se pueda guardar
                logger.warning("No se pudo guardar la tutoría %s: %s", sesion_id, e)

    def obtener_sesion(self, sesion_id: str) -> SesionTutoria | None:
        sesion = self._sesiones.get(_clave(sesion_id))
        if sesion is not None or not self._persistir:
            return sesion
        sesion = self._cargar(sesion_id)
        if sesion is not None:
            self._sesiones[_clave(sesion_id)] = sesion
        return sesion

    def _cargar(self, sesion_id: str) -> SesionTutoria | None:
        documento = _documento(sesion_id)
        if documento is None:
            return None
        try:
            datos = documento.leer(None)
            if not isinstance(datos, dict) or not isinstance(datos.get("sesion"), dict):
                return None
            if self._ahora() - float(datos.get("actualizada", 0)) > CADUCIDAD_SESION_SEGUNDOS:
                documento.almacen.eliminar(documento.clave)
                return None
            return SesionTutoria.desde_dict(datos["sesion"])
        except Exception as e:
            logger.warning("No se pudo recuperar la tutoría %s: %s", sesion_id, e)
            return None

    def eliminar_sesion(self, sesion_id: str) -> SesionTutoria | None:
        self.generaciones.descartar_sesion(_clave(sesion_id))
        sesion = self._sesiones.pop(_clave(sesion_id), None)
        with self._guarda_candados:
            self._candados.pop(_clave(sesion_id), None)
        documento = _documento(sesion_id) if self._persistir else None
        if documento is not None:
            try:
                documento.almacen.eliminar(documento.clave)
            except Exception as e:
                logger.warning("No se pudo borrar la tutoría guardada %s: %s", sesion_id, e)
        return sesion

    def clave_sesion(self, sesion_id: str) -> str:
        """La clave interna de la sesión (incluye la cuenta: otra no puede usarla)."""
        return _clave(sesion_id)

    # ------------------------------------------------------------------ quizzes
    def guardar_quiz(self, quiz_id: str, preguntas: list[dict[str, Any]]) -> None:
        self._quizzes[_clave(quiz_id)] = preguntas

    def obtener_quiz(self, quiz_id: str) -> list[dict[str, Any]] | None:
        return self._quizzes.get(_clave(quiz_id))

    def eliminar_quiz(self, quiz_id: str) -> list[dict[str, Any]] | None:
        return self._quizzes.pop(_clave(quiz_id), None)


__all__ = ["CADUCIDAD_SESION_SEGUNDOS", "PREFIJO_SESIONES", "SessionStore"]
