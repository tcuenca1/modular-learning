"""Punto de entrada de la App Desktop de Modular Learning (`ml-desktop`)."""

from __future__ import annotations

import sys
import threading

from modular_learning.apps.desktop.entorno import preparar_entorno_escritorio
from modular_learning.apps.desktop.puente import PuenteEscritorio
from modular_learning.apps.desktop.servidor import ServidorEscritorio
from modular_learning.infrastructure.persistence.almacen import almacen_por_defecto
from modular_learning.infrastructure.sync.cliente_nube import ClienteSyncNube


def _sincronizar_en_segundo_plano(timeout: float = 5.0) -> None:
    """Sincroniza silenciosamente con la cuenta web si está enlazada (nunca bloquea)."""
    try:
        ClienteSyncNube(almacen_por_defecto()).sincronizar_silencioso(timeout=timeout)
    except Exception:
        pass


def run() -> None:
    """Prepara el entorno local, arranca FastAPI en localhost y abre la ventana nativa."""
    try:
        import webview
    except ImportError as exc:
        print(
            "Falta `pywebview` para ejecutar la aplicación de escritorio.\n"
            'Instálalo con: pip install -e "./backend[desktop]"',
            file=sys.stderr,
        )
        raise SystemExit(1) from exc

    preparar_entorno_escritorio()
    servidor = ServidorEscritorio()
    url = servidor.iniciar()
    puente = PuenteEscritorio()

    # Al abrir Desktop: sincronización silenciosa en hilo daemon si hay cuenta web conectada
    threading.Thread(
        target=_sincronizar_en_segundo_plano,
        kwargs={"timeout": 5.0},
        name="modular-learning-sync-inicio",
        daemon=True,
    ).start()

    try:
        ventana = webview.create_window(
            "Modular Learning",
            url=url,
            js_api=puente,
            width=1280,
            height=820,
            min_size=(900, 640),
            maximized=True,
        )
        puente.asociar_ventana(ventana)
        webview.start()
    finally:
        # Primero detenemos FastAPI para evitar escrituras concurrentes y luego sincronizamos
        servidor.detener()
        _sincronizar_en_segundo_plano(timeout=4.0)


if __name__ == "__main__":
    run()
