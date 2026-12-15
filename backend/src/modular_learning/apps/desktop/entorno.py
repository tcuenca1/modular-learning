"""Resolución de carpeta de datos del SO y preparación del entorno de escritorio."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

NOMBRE_APP = "ModularLearning"


def carpeta_datos_escritorio() -> Path:
    """
    Carpeta persistente de datos del usuario según el sistema operativo.
    Respeta `ML_DATA_DIR` si ya fue definida (útil para pruebas o ejecuciones portables).
    """
    explicita = os.getenv("ML_DATA_DIR", "").strip()
    if explicita:
        return Path(explicita).expanduser().resolve()

    if sys.platform == "win32":
        base = os.getenv("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / NOMBRE_APP
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / NOMBRE_APP
    xdg = os.getenv("XDG_DATA_HOME", "").strip()
    base_linux = Path(xdg) if xdg else (Path.home() / ".local" / "share")
    return base_linux / NOMBRE_APP


def preparar_entorno_escritorio() -> Path:
    """
    Crea la carpeta de datos del usuario, carga `<datos>/.env` y fija las variables del
    modo escritorio local (`ML_MODO_LOCAL=1`, sin nube ni login).
    """
    carpeta = carpeta_datos_escritorio()
    carpeta.mkdir(parents=True, exist_ok=True)

    archivo_env = carpeta / ".env"
    if archivo_env.is_file():
        load_dotenv(archivo_env, override=True)

    os.environ.pop("DATABASE_URL", None)
    os.environ["ML_DATA_DIR"] = str(carpeta)
    os.environ["ML_MODO_LOCAL"] = "1"
    os.environ["ML_EN_NUBE"] = "0"
    os.environ["ML_REQUIERE_ACCESO"] = "0"
    os.environ["WEB_HOST"] = "127.0.0.1"
    return carpeta


__all__ = ["NOMBRE_APP", "carpeta_datos_escritorio", "preparar_entorno_escritorio"]
