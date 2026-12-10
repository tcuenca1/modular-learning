"""Comprobación y descarga verificada de actualizaciones para la app de escritorio."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

REPO_POR_DEFECTO = "tcuenca1/modular-learning"
TTL_CACHE_SEGUNDOS = 3600
_DOMINIOS_PERMITIDOS = (
    "github.com",
    "api.github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
    "github-releases.githubusercontent.com",
)
_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


def parsear_version(texto: str) -> tuple[int, ...]:
    """Convierte una cadena semántica (p. ej. 'v2.2.0') en tupla de enteros comparable."""
    limpia = (texto or "").strip().lstrip("vV")
    limpia = limpia.split("-", 1)[0].split("+", 1)[0]
    partes = [int(p) for p in re.findall(r"\d+", limpia)]
    return tuple(partes) if partes else (0,)


def es_version_mayor(nueva: str, actual: str) -> bool:
    """Devuelve True si `nueva` es estrictamente mayor que `actual`."""
    v_nueva = parsear_version(nueva)
    v_actual = parsear_version(actual)
    largo = max(len(v_nueva), len(v_actual))
    return v_nueva + (0,) * (largo - len(v_nueva)) > v_actual + (0,) * (largo - len(v_actual))


def _url_github_valida(url: str) -> bool:
    parsed = urlparse((url or "").strip())
    if parsed.scheme != "https" or not parsed.hostname:
        return False
    host = parsed.hostname.lower()
    return any(host == dom or host.endswith(f".{dom}") for dom in _DOMINIOS_PERMITIDOS)


def limpiar_cache_actualizaciones() -> None:
    """Limpia la caché en memoria de comprobaciones de actualización."""
    _CACHE.clear()


def _elegir_assets(assets: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, str | None]:
    instalador: dict[str, Any] | None = None
    sha256_url: str | None = None
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        nombre = str(asset.get("name") or "")
        url = str(asset.get("browser_download_url") or "")
        if not nombre or not url:
            continue
        nombre_low = nombre.lower()
        if nombre_low == "sha256sums.txt":
            sha256_url = url
        elif nombre_low == "modularlearning-setup.exe" or (
            instalador is None
            and nombre_low.startswith("modularlearning-setup")
            and nombre_low.endswith(".exe")
        ):
            instalador = {"nombre": nombre, "url": url}
    return instalador, sha256_url


def comprobar_actualizacion(
    version_actual: str,
    *,
    repo: str = REPO_POR_DEFECTO,
    forzar: bool = False,
    timeout: float = 5.0,
) -> dict[str, Any]:
    """
    Consulta la última versión publicada en GitHub Releases y la compara con `version_actual`.
    Si no hay conexión o la API falla, devuelve `disponible=False` sin lanzar excepción.
    """
    clave_cache = f"{repo}::{version_actual}"
    ahora = time.monotonic()
    if not forzar and clave_cache in _CACHE:
        ts, guardado = _CACHE[clave_cache]
        if ahora - ts < TTL_CACHE_SEGUNDOS:
            return dict(guardado)

    base = {
        "disponible": False,
        "version_actual": version_actual,
        "version_nueva": version_actual,
        "notas": "",
        "url_release": f"https://github.com/{repo}/releases/latest",
        "descarga_url": None,
        "nombre_instalador": None,
        "sha256_url": None,
        "publicado_en": None,
    }
    url_api = f"https://api.github.com/repos/{repo}/releases/latest"
    req = urllib.request.Request(
        url_api,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"modular-learning/{version_actual}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            datos = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as err:
        return {**base, "error": f"No se pudo comprobar actualizaciones: {err}"}

    tag = str(datos.get("tag_name") or "").strip()
    version_nueva = tag.lstrip("vV") or version_actual
    instalador, sha256_url = _elegir_assets(datos.get("assets") or [])
    notas = str(datos.get("body") or "").strip()
    if len(notas) > 1600:
        notas = notas[:1600].rstrip() + "…"

    resultado: dict[str, Any] = {
        "disponible": es_version_mayor(version_nueva, version_actual),
        "version_actual": version_actual,
        "version_nueva": version_nueva,
        "notas": notas,
        "url_release": str(datos.get("html_url") or base["url_release"]),
        "descarga_url": instalador["url"] if instalador else None,
        "nombre_instalador": instalador["nombre"] if instalador else None,
        "sha256_url": sha256_url,
        "publicado_en": datos.get("published_at"),
    }
    _CACHE[clave_cache] = (ahora, resultado)
    return dict(resultado)


def extraer_sha256_de_sumas(contenido_sumas: str, nombre_archivo: str) -> str | None:
    """Extrae el hash SHA-256 esperado para `nombre_archivo` desde un archivo SHA256SUMS.txt."""
    objetivo = os.path.basename(nombre_archivo).lower()
    for linea in (contenido_sumas or "").splitlines():
        limpia = linea.strip()
        if not limpia or limpia.startswith("#"):
            continue
        partes = limpia.split(None, 1)
        if len(partes) != 2:
            continue
        digest, archivo = partes[0].strip().lower(), partes[1].strip().lstrip("*")
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            continue
        if os.path.basename(archivo).lower() == objetivo:
            return digest
    return None


def descargar_y_verificar_instalador(
    descarga_url: str,
    sha256_url: str | None,
    *,
    nombre_archivo: str = "ModularLearning-Setup.exe",
    destino_dir: Path | None = None,
    timeout: float = 120.0,
) -> Path:
    """
    Descarga el instalador a una carpeta temporal y verifica estrictamente su SHA-256
    contra `SHA256SUMS.txt`. Si el hash no coincide o falta, elimina el archivo y lanza ValueError.
    """
    if not _url_github_valida(descarga_url):
        raise ValueError("La URL de descarga no pertenece a GitHub.")
    if not sha256_url or not _url_github_valida(sha256_url):
        raise ValueError(
            "El release no incluye un archivo SHA256SUMS.txt válido para verificar el instalador."
        )

    req_sumas = urllib.request.Request(
        sha256_url, headers={"User-Agent": "modular-learning-updater"}
    )
    with urllib.request.urlopen(req_sumas, timeout=15.0) as resp_sumas:
        contenido_sumas = resp_sumas.read().decode("utf-8", errors="replace")

    esperado = extraer_sha256_de_sumas(contenido_sumas, nombre_archivo)
    if not esperado:
        raise ValueError(
            f"No se encontró la suma SHA-256 para «{nombre_archivo}» en SHA256SUMS.txt."
        )

    carpeta = destino_dir or (Path(tempfile.gettempdir()) / "ModularLearning-Update")
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / os.path.basename(nombre_archivo)

    req_exe = urllib.request.Request(
        descarga_url, headers={"User-Agent": "modular-learning-updater"}
    )
    hasher = hashlib.sha256()
    try:
        with urllib.request.urlopen(req_exe, timeout=timeout) as resp_exe, open(destino, "wb") as f:
            while bloque := resp_exe.read(65536):
                hasher.update(bloque)
                f.write(bloque)
    except Exception:
        destino.unlink(missing_ok=True)
        raise

    calculado = hasher.hexdigest().lower()
    if calculado != esperado:
        destino.unlink(missing_ok=True)
        raise ValueError("La verificación de integridad SHA-256 del instalador falló.")

    return destino


def lanzar_instalador(ruta_exe: Path) -> None:
    """Inicia el instalador descargado de forma independiente en Windows."""
    if sys.platform != "win32":
        raise RuntimeError(
            "La instalación automática de actualizaciones solo está disponible en Windows."
        )
    if not ruta_exe.is_file():
        raise FileNotFoundError(f"No se encontró el instalador descargado: {ruta_exe}")
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
        subprocess, "CREATE_NEW_PROCESS_GROUP", 0
    )
    subprocess.Popen([str(ruta_exe)], creationflags=flags, close_fds=True)


__all__ = [
    "REPO_POR_DEFECTO",
    "TTL_CACHE_SEGUNDOS",
    "comprobar_actualizacion",
    "descargar_y_verificar_instalador",
    "es_version_mayor",
    "extraer_sha256_de_sumas",
    "lanzar_instalador",
    "limpiar_cache_actualizaciones",
    "parsear_version",
]
