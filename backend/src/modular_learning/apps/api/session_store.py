"""Sesiones de tutoría activas y quizzes generados.

Los quizzes viven solo en memoria. Las sesiones de tutoría también se guardan con el puerto
`SesionesTutoriaRepo` (en el almacén de la cuenta, `tutoria/sesiones/<id>.json`): si el servidor
se reinicia (Render lo duerme tras un rato sin uso) la tutoría en curso se retoma donde estaba.
La memoria sigue siendo la vía rápida.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from typing import Any

from modular_learning.apps.api.generacion import RegistroGeneraciones
from modular_learning.core.application.tutoria import SesionTutoria
from modular_learning.core.ports.tutoria import SesionesTutoriaRepo, id_de_sesion_valido
from modular_learning.infrastructure.persistence.almacen import cuenta_actual

logger = logging.getLogger("modular_learning.api")

# Una tutoría sin actividad en una semana ya no se retoma (y se borra)
CADUCIDAD_SESION_SEGUNDOS = 7 * 24 * 3600


def _clave(identificador: str) -> str:
    """Con login, las sesiones y quizzes son de la cuenta que los creó: otra no puede usarlos."""
    return f"{cuenta_actual() or ''}:{identificador}"


def _serializar(sesion: SesionTutoria, intentos: int = 3) -> dict[str, Any]:
    """
    `a_dict()` reintentando si otro hilo cambia la sesión justo mientras se copia (el hilo que
    genera un paso añade al historial y a los pasos explicados).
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

    def __init__(
        self,
        repo: SesionesTutoriaRepo | Callable[[], SesionesTutoriaRepo | None] | None = None,
        ahora: Callable[[], float] = time.time,
    ) -> None:
        """
        `repo` guarda las tutorías para sobrevivir a un reinicio; sin él solo viven en memoria.
        Puede ser una función que lo devuelva, para resolverlo cuando haga falta (la aplicación
        se crea antes que el contenedor de dependencias).
        """
        self._sesiones: dict[str, SesionTutoria] = {}
        self._quizzes: dict[str, list[dict[str, Any]]] = {}
        self._repo_o_fabrica = repo
        self._ahora = ahora
        # Un candado por sesión: serializar y escribir van juntos, así una escritura con el
        # estado viejo no puede terminar después de otra con el nuevo (paso y duda a la vez)
        self._candados: dict[str, threading.Lock] = {}
        self._guarda_candados = threading.Lock()
        # Explicaciones de pasos que siguen generándose aunque el navegador se vaya
        self.generaciones = RegistroGeneraciones()

    @property
    def _repo(self) -> SesionesTutoriaRepo | None:
        repo = self._repo_o_fabrica
        if repo is None or isinstance(repo, SesionesTutoriaRepo):
            return repo
        return repo()

    # ------------------------------------------------------------------ tutorías
    def guardar_sesion(self, sesion_id: str, sesion: SesionTutoria) -> None:
        nueva = _clave(sesion_id) not in self._sesiones
        self._sesiones[_clave(sesion_id)] = sesion
        self.persistir_sesion(sesion_id)
        if nueva and self._repo is not None:
            self._barrer_caducadas()

    def _barrer_caducadas(self) -> None:
        """
        Borra las tutorías guardadas de la cuenta sin actividad en CADUCIDAD_SESION_SEGUNDOS.
        Se hace al iniciar una tutoría nueva (algo poco frecuente), no en cada petición.
        """
        repo = self._repo
        if repo is None:
            return
        try:
            for sesion_id, actualizada in repo.listar():
                if self._ahora() - actualizada > CADUCIDAD_SESION_SEGUNDOS:
                    repo.eliminar(sesion_id)
                    self._sesiones.pop(_clave(sesion_id), None)
        except Exception as e:  # limpiar es secundario: nunca debe impedir empezar una tutoría
            logger.warning("No se pudieron borrar las tutorías caducadas: %s", e)

    def persistir_sesion(self, sesion_id: str) -> None:
        """Guarda el estado actual de la sesión (tras cada cambio)."""
        sesion = self._sesiones.get(_clave(sesion_id))
        repo = self._repo
        if sesion is None or repo is None or not id_de_sesion_valido(sesion_id):
            return
        with self._guarda_candados:
            candado = self._candados.setdefault(_clave(sesion_id), threading.Lock())
        with candado:
            try:
                repo.guardar(sesion_id, _serializar(sesion), self._ahora())
            except Exception as e:  # la tutoría sigue en memoria aunque no se pueda guardar
                logger.warning("No se pudo guardar la tutoría %s: %s", sesion_id, e)

    def obtener_sesion(self, sesion_id: str) -> SesionTutoria | None:
        sesion = self._sesiones.get(_clave(sesion_id))
        if sesion is not None or self._repo is None:
            return sesion
        sesion = self._cargar(sesion_id)
        if sesion is not None:
            self._sesiones[_clave(sesion_id)] = sesion
        return sesion

    def _cargar(self, sesion_id: str) -> SesionTutoria | None:
        repo = self._repo
        if repo is None or not id_de_sesion_valido(sesion_id):
            return None
        try:
            guardada = repo.cargar(sesion_id)
            if guardada is None:
                return None
            datos, actualizada = guardada
            if self._ahora() - actualizada > CADUCIDAD_SESION_SEGUNDOS:
                repo.eliminar(sesion_id)
                return None
            return SesionTutoria.desde_dict(datos)
        except Exception as e:
            logger.warning("No se pudo recuperar la tutoría %s: %s", sesion_id, e)
            return None

    def eliminar_sesion(self, sesion_id: str) -> SesionTutoria | None:
        self.generaciones.descartar_sesion(_clave(sesion_id))
        sesion = self._sesiones.pop(_clave(sesion_id), None)
        with self._guarda_candados:
            self._candados.pop(_clave(sesion_id), None)
        repo = self._repo
        if repo is not None and id_de_sesion_valido(sesion_id):
            try:
                repo.eliminar(sesion_id)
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


__all__ = ["CADUCIDAD_SESION_SEGUNDOS", "SessionStore"]
