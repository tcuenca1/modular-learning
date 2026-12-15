"""Servidor FastAPI embebido en puerto libre de 127.0.0.1 con arranque y apagado limpio."""

from __future__ import annotations

import socket
import threading
import time
import urllib.error
import urllib.request

import uvicorn


def encontrar_puerto_libre(host: str = "127.0.0.1") -> int:
    """Reserva temporalmente un puerto TCP libre en localhost y devuelve su número."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, 0))
        return int(s.getsockname()[1])


class ServidorEscritorio:
    """Ejecuta la API FastAPI en un hilo daemon y permite detenerla limpiamente al cerrar."""

    def __init__(self, host: str = "127.0.0.1", puerto: int | None = None) -> None:
        self.host = host
        self.puerto = puerto or encontrar_puerto_libre(host)
        self._server: uvicorn.Server | None = None
        self._hilo: threading.Thread | None = None

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.puerto}"

    def iniciar(self, timeout_segundos: float = 15.0) -> str:
        """Arranca uvicorn en segundo plano y espera a que `/api/salud` responda 200."""
        from modular_learning.apps.api.main import create_app

        app = create_app()
        config = uvicorn.Config(
            app,
            host=self.host,
            port=self.puerto,
            log_level="warning",
            access_log=False,
        )
        self._server = uvicorn.Server(config)
        # Evita instalar manejadores de señales fuera del hilo principal
        self._server.install_signal_handlers = lambda: None  # type: ignore[method-assign]
        self._hilo = threading.Thread(
            target=self._server.run,
            name="modular-learning-desktop-api",
            daemon=True,
        )
        self._hilo.start()
        self._esperar_salud(timeout_segundos)
        return self.url

    def _esperar_salud(self, timeout_segundos: float) -> None:
        limite = time.monotonic() + timeout_segundos
        salud_url = f"{self.url}/api/salud"
        while time.monotonic() < limite:
            if self._hilo and not self._hilo.is_alive():
                raise RuntimeError("El servidor local se detuvo inesperadamente al arrancar.")
            try:
                with urllib.request.urlopen(salud_url, timeout=1.0) as resp:
                    if resp.status == 200:
                        return
            except (urllib.error.URLError, OSError):
                time.sleep(0.1)
        raise TimeoutError(
            f"El servidor local no respondió en {salud_url} tras {timeout_segundos}s."
        )

    def detener(self, timeout_segundos: float = 5.0) -> None:
        """Solicita el cierre limpio de uvicorn y espera a que el hilo termine."""
        if self._server is not None:
            self._server.should_exit = True
        if self._hilo is not None and self._hilo.is_alive():
            self._hilo.join(timeout=timeout_segundos)


__all__ = ["ServidorEscritorio", "encontrar_puerto_libre"]
