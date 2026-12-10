"""Pruebas unitarias para el actualizador de la aplicación de escritorio."""

from __future__ import annotations

import hashlib
import io
import json
import urllib.error
from pathlib import Path
from typing import Any

import pytest

from modular_learning.apps.desktop import actualizador


class _FakeResponse:
    def __init__(self, payload: bytes) -> None:
        self._buf = io.BytesIO(payload)

    def read(self, size: int = -1) -> bytes:
        return self._buf.read(size)

    def __enter__(self) -> Any:
        return self

    def __exit__(self, *args: object) -> None:
        return None


def test_comparacion_versiones_semanticas() -> None:
    assert actualizador.parsear_version("v2.2.0") == (2, 2, 0)
    assert actualizador.es_version_mayor("2.2.0", "2.1.0") is True
    assert actualizador.es_version_mayor("v2.10.0", "2.2.0") is True
    assert actualizador.es_version_mayor("2.1.0", "2.1.0") is False
    assert actualizador.es_version_mayor("2.0.9", "2.1.0") is False


def test_extraer_sha256_de_sumas() -> None:
    digest = "a" * 64
    contenido = f"# comentario\n{digest}  ModularLearning-Setup.exe\n"
    assert actualizador.extraer_sha256_de_sumas(contenido, "ModularLearning-Setup.exe") == digest
    assert actualizador.extraer_sha256_de_sumas(contenido, "otro.exe") is None


def test_comprobar_actualizacion_detecta_nueva_version(monkeypatch: pytest.MonkeyPatch) -> None:
    actualizador.limpiar_cache_actualizaciones()
    payload = json.dumps(
        {
            "tag_name": "v2.2.0",
            "html_url": "https://github.com/tcuenca1/modular-learning/releases/tag/v2.2.0",
            "body": "Mejoras importantes",
            "published_at": "2026-12-10T00:00:00Z",
            "assets": [
                {
                    "name": "ModularLearning-Setup.exe",
                    "browser_download_url": "https://github.com/tcuenca1/modular-learning/releases/download/v2.2.0/ModularLearning-Setup.exe",
                },
                {
                    "name": "SHA256SUMS.txt",
                    "browser_download_url": "https://github.com/tcuenca1/modular-learning/releases/download/v2.2.0/SHA256SUMS.txt",
                },
            ],
        }
    ).encode("utf-8")

    monkeypatch.setattr(
        actualizador.urllib.request, "urlopen", lambda req, timeout=5.0: _FakeResponse(payload)
    )

    res = actualizador.comprobar_actualizacion("2.1.0", forzar=True)
    assert res["disponible"] is True
    assert res["version_nueva"] == "2.2.0"
    assert res["nombre_instalador"] == "ModularLearning-Setup.exe"
    assert res["sha256_url"] is not None


def test_comprobar_actualizacion_sin_conexion_no_rompe(monkeypatch: pytest.MonkeyPatch) -> None:
    actualizador.limpiar_cache_actualizaciones()

    def _fallar(req: Any, timeout: float = 5.0) -> Any:
        raise urllib.error.URLError("sin red")

    monkeypatch.setattr(actualizador.urllib.request, "urlopen", _fallar)

    res = actualizador.comprobar_actualizacion("2.1.0", forzar=True)
    assert res["disponible"] is False
    assert "error" in res


def test_descargar_y_verificar_instalador_sha256_valido_e_invalido(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    contenido_exe = b"MZ-instalador-falso-de-prueba"
    digest_real = hashlib.sha256(contenido_exe).hexdigest()
    sumas_ok = f"{digest_real}  ModularLearning-Setup.exe\n".encode()
    sumas_mal = f"{'0' * 64}  ModularLearning-Setup.exe\n".encode()

    url_exe = "https://github.com/tcuenca1/modular-learning/releases/download/v2.2.0/ModularLearning-Setup.exe"
    url_sumas = (
        "https://github.com/tcuenca1/modular-learning/releases/download/v2.2.0/SHA256SUMS.txt"
    )

    def _urlopen_ok(req: Any, timeout: float = 15.0) -> _FakeResponse:
        return _FakeResponse(sumas_ok if req.full_url.endswith("SHA256SUMS.txt") else contenido_exe)

    monkeypatch.setattr(actualizador.urllib.request, "urlopen", _urlopen_ok)
    ruta = actualizador.descargar_y_verificar_instalador(url_exe, url_sumas, destino_dir=tmp_path)
    assert ruta.is_file()
    assert ruta.read_bytes() == contenido_exe

    # Con hash corrupto, debe rechazar y borrar el archivo descargado
    def _urlopen_mal(req: Any, timeout: float = 15.0) -> _FakeResponse:
        return _FakeResponse(
            sumas_mal if req.full_url.endswith("SHA256SUMS.txt") else contenido_exe
        )

    monkeypatch.setattr(actualizador.urllib.request, "urlopen", _urlopen_mal)
    with pytest.raises(ValueError, match="SHA-256"):
        actualizador.descargar_y_verificar_instalador(url_exe, url_sumas, destino_dir=tmp_path)
    assert not (tmp_path / "ModularLearning-Setup.exe").exists()

    # Con URL fuera de GitHub, rechaza inmediatamente
    with pytest.raises(ValueError, match="GitHub"):
        actualizador.descargar_y_verificar_instalador(
            "https://evil.example.com/setup.exe", url_sumas, destino_dir=tmp_path
        )
