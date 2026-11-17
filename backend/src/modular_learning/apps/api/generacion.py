"""Generación de un paso de tutoría que sigue en el servidor aunque el navegador se desconecte.

Antes, al cambiar de pantalla se cortaba la conexión, el servidor dejaba de leer a la IA y al
volver se pedía la explicación otra vez (una consulta más). Ahora la explicación se genera en un
hilo propio y se guarda trozo a trozo: quien se conecta (o se reconecta) recibe lo ya escrito y
sigue el resto en vivo. Una explicación terminada se vuelve a enviar sin consultar a la IA.
"""

from __future__ import annotations

import contextvars
import threading
from collections.abc import Callable, Iterator

EN_CURSO, TERMINADA, FALLIDA = "en_curso", "terminada", "fallida"
# Cada cuánto despierta quien espera trozos nuevos, aunque no lleguen (para no quedarse colgado)
ESPERA_MAXIMA_SEGUNDOS = 15.0


class GeneracionPaso:
    """Una explicación en curso o terminada. Los trozos se conservan para repetirlos."""

    def __init__(self, fuente: Callable[[], Iterator[str]]):
        self.trozos: list[str] = []
        self.estado = EN_CURSO
        self.error: BaseException | None = None
        self._condicion = threading.Condition()
        # El hilo hereda la cuenta de la petición (datos y cuota de IA de esa cuenta)
        contexto = contextvars.copy_context()
        self._hilo = threading.Thread(
            target=contexto.run, args=(self._generar, fuente), daemon=True
        )
        self._hilo.start()

    def _generar(self, fuente: Callable[[], Iterator[str]]) -> None:
        try:
            for trozo in fuente():
                with self._condicion:
                    self.trozos.append(trozo)
                    self._condicion.notify_all()
            estado, error = TERMINADA, None
        except BaseException as e:  # se entrega a quien lee, en seguir()
            estado, error = FALLIDA, e
        with self._condicion:
            self.estado, self.error = estado, error
            self._condicion.notify_all()

    @property
    def texto(self) -> str:
        with self._condicion:
            return "".join(self.trozos)

    def seguir(self) -> Iterator[str]:
        """
        Lo ya generado y, después, cada trozo nuevo hasta el final. Si la generación falló,
        relanza su error al terminar de entregar lo que alcanzó a escribirse.
        """
        leidos = 0
        while True:
            with self._condicion:
                while leidos >= len(self.trozos) and self.estado == EN_CURSO:
                    self._condicion.wait(ESPERA_MAXIMA_SEGUNDOS)
                nuevos = self.trozos[leidos:]
                leidos += len(nuevos)
                estado, error = self.estado, self.error
            if nuevos:
                yield "".join(nuevos)
            elif estado != EN_CURSO:
                if estado == FALLIDA and error is not None:
                    raise error
                return

    def esperar(self, segundos: float | None = None) -> bool:
        """Para los tests: espera a que termine; True si terminó (bien o mal)."""
        self._hilo.join(segundos)
        return not self._hilo.is_alive()


class RegistroGeneraciones:
    """Las generaciones de cada (sesión, paso). Una fallida se sustituye al pedirla de nuevo."""

    def __init__(self) -> None:
        self._generaciones: dict[tuple[str, int], GeneracionPaso] = {}
        self._candado = threading.Lock()

    def obtener_o_iniciar(
        self, clave: str, indice: int, fuente: Callable[[], Iterator[str]]
    ) -> GeneracionPaso:
        with self._candado:
            actual = self._generaciones.get((clave, indice))
            if actual is not None and actual.estado != FALLIDA:
                return actual
            nueva = GeneracionPaso(fuente)
            self._generaciones[(clave, indice)] = nueva
            return nueva

    def descartar_sesion(self, clave: str) -> None:
        with self._candado:
            for k in [k for k in self._generaciones if k[0] == clave]:
                del self._generaciones[k]


__all__ = [
    "EN_CURSO",
    "FALLIDA",
    "TERMINADA",
    "GeneracionPaso",
    "RegistroGeneraciones",
]
