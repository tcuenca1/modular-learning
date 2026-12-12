"""Puente JS ↔ Python expuesto en `window.pywebview.api` para funciones nativas de escritorio."""

from __future__ import annotations

import base64
import os
import re
import sys
import webbrowser
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

_CARACTERES_ARCHIVO_INVALIDOS = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')


def carpeta_descargas_usuario() -> Path:
    """Devuelve la carpeta de Descargas por defecto del sistema operativo."""
    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders",
            ) as clave:
                valor, _ = winreg.QueryValueEx(clave, "{374DE290-123F-4565-9164-39C4925E467B}")
                if valor and isinstance(valor, str):
                    ruta = Path(os.path.expandvars(valor))
                    if ruta.parent.exists():
                        return ruta
        except OSError:
            pass
    return Path.home() / "Downloads"


def _nombre_archivo_seguro(nombre: str) -> str:
    base = os.path.basename((nombre or "").strip())
    limpio = _CARACTERES_ARCHIVO_INVALIDOS.sub("_", base).strip(". ")
    return limpio or "archivo"


def _ruta_sin_colision(carpeta: Path, nombre: str) -> Path:
    candidato = carpeta / nombre
    if not candidato.exists():
        return candidato
    raiz, ext = os.path.splitext(nombre)
    contador = 1
    while True:
        siguiente = carpeta / f"{raiz} ({contador}){ext}"
        if not siguiente.exists():
            return siguiente
        contador += 1


class PuenteEscritorio:
    """API nativa expuesta al frontend React cuando corre dentro de pywebview."""

    def __init__(self, carpeta_descargas: Path | None = None) -> None:
        self._ventana: Any = None
        self._carpeta_descargas = carpeta_descargas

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

    def guardar_en_descargas(self, nombre_sugerido: str, contenido_base64: str) -> str | None:
        """
        Guarda un archivo directamente en la carpeta de Descargas por defecto del usuario,
        evitando sobrescribir archivos existentes. Devuelve la ruta final guardada o None si falla.
        """
        try:
            datos = base64.b64decode(contenido_base64, validate=True)
            carpeta = self._carpeta_descargas or carpeta_descargas_usuario()
            carpeta.mkdir(parents=True, exist_ok=True)
            nombre = _nombre_archivo_seguro(nombre_sugerido)
            destino = _ruta_sin_colision(carpeta, nombre)
            destino.write_bytes(datos)
            return str(destino)
        except Exception:
            return None

    def abrir_archivo(self, ruta: str) -> bool:
        """Abre un archivo guardado dentro de Descargas (solo extensiones de documento/imagen)."""
        extensiones_seguras = frozenset(
            {".pdf", ".md", ".zip", ".txt", ".json", ".png", ".jpg", ".jpeg", ".webp"}
        )
        try:
            carpeta = (self._carpeta_descargas or carpeta_descargas_usuario()).resolve()
            objetivo = Path(ruta).resolve()
            if not objetivo.is_file():
                return False
            if objetivo.suffix.lower() not in extensiones_seguras:
                return False
            if not objetivo.is_relative_to(carpeta):
                return False
            if sys.platform == "win32":
                os.startfile(str(objetivo))  # type: ignore[attr-defined]
                return True
            return bool(webbrowser.open(objetivo.as_uri()))
        except Exception:
            return False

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


__all__ = ["PuenteEscritorio", "carpeta_descargas_usuario"]
