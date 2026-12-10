"""Puente JS ↔ Python expuesto en `window.pywebview.api` para funciones nativas de escritorio."""

from __future__ import annotations

import webbrowser
from typing import Any
from urllib.parse import urlparse


class PuenteEscritorio:
    """API nativa expuesta al frontend React cuando corre dentro de pywebview."""

    def __init__(self) -> None:
        self._ventana: Any = None

    def asociar_ventana(self, ventana: Any) -> None:
        self._ventana = ventana

    def elegir_carpeta(self, titulo: str = "Seleccionar carpeta") -> str | None:
        """Abre el selector nativo de carpetas del SO y devuelve la ruta elegida o None."""
        if self._ventana is None:
            return None
        try:
            import webview

            tipo_dialogo = (
                webview.FileDialog.FOLDER
                if hasattr(webview, "FileDialog")
                else webview.FOLDER_DIALOG
            )
            resultado = self._ventana.create_file_dialog(tipo_dialogo)
            if not resultado:
                return None
            if isinstance(resultado, (list, tuple)):
                return str(resultado[0]) if resultado else None
            return str(resultado)
        except Exception:
            return None

    def abrir_externo(self, url: str) -> bool:
        """Abre un enlace http(s) en el navegador por defecto del sistema operativo."""
        limpia = (url or "").strip()
        esquema = urlparse(limpia).scheme.lower()
        if esquema not in ("http", "https"):
            return False
        return bool(webbrowser.open(limpia))

    def cerrar_app(self) -> bool:
        """Cierra la ventana de escritorio limpiamente (p. ej. tras lanzar el instalador)."""
        if self._ventana is None:
            return False
        try:
            self._ventana.destroy()
            return True
        except Exception:
            return False


__all__ = ["PuenteEscritorio"]
