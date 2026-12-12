"""Compila la App Desktop de Modular Learning en modo --onedir con PyInstaller.

Uso:
    python scripts/build_desktop.py [--sin-frontend] [--con-instalador]

Genera:
    - `dist/ModularLearning/ModularLearning.exe` (arranque rápido ~1-2 s)
    - Opcionalmente, con `--con-instalador` (si Inno Setup `ISCC.exe` está instalado),
      `dist/ModularLearning-Setup-<version>.exe` (asistente Siguiente → Siguiente → Instalar).
"""

from __future__ import annotations

import argparse
import os
import shutil
import struct
import subprocess
import sys
import tomllib
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

RAIZ = Path(__file__).resolve().parent.parent
FRONTEND_DIR = RAIZ / "frontend"
BACKEND_SRC = RAIZ / "backend" / "src"
PROMPTS_DIR = BACKEND_SRC / "modular_learning" / "core" / "prompts"
STATIC_DIR = BACKEND_SRC / "modular_learning" / "apps" / "api" / "static"
FUENTES_PDF_DIR = BACKEND_SRC / "modular_learning" / "infrastructure" / "pdf" / "fuentes"
ENTRY_POINT = BACKEND_SRC / "modular_learning" / "apps" / "desktop" / "main.py"
FAVICON_SVG = FRONTEND_DIR / "public" / "favicon.svg"
ICONO_OUT = RAIZ / "build" / "desktop" / "icono.ico"
ISS_SCRIPT = RAIZ / "deploy" / "desktop" / "installer.iss"


def _version_proyecto() -> str:
    pyproject = RAIZ / "backend" / "pyproject.toml"
    datos = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    return str(datos["project"]["version"])


def _generar_icono_ico(svg_origen: Path, destino_ico: Path) -> Path | None:
    """Genera un archivo `.ico` válido (PNG embebido 256x256) usando PyMuPDF (`fitz`)."""
    if not svg_origen.is_file():
        return None
    try:
        import fitz

        doc = fitz.open(str(svg_origen))
        rect = doc[0].rect
        escala = 256.0 / max(rect.width, rect.height, 1.0)
        pix = doc[0].get_pixmap(matrix=fitz.Matrix(escala, escala), alpha=True)
        png_bytes = pix.tobytes("png")
        doc.close()

        ancho = 0 if pix.width >= 256 else pix.width
        alto = 0 if pix.height >= 256 else pix.height
        cabecera = struct.pack("<HHH", 0, 1, 1)
        entrada = struct.pack("<BBBBHHII", ancho, alto, 0, 0, 1, 32, len(png_bytes), 22)

        destino_ico.parent.mkdir(parents=True, exist_ok=True)
        destino_ico.write_bytes(cabecera + entrada + png_bytes)
        return destino_ico
    except Exception as exc:
        print(f"[aviso] No se pudo generar el icono .ico ({exc}); se continuara sin icono.")
        return None


def _compilar_frontend() -> None:
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm:
        raise SystemExit("No se encontró `npm` en PATH.")
    print("[build] Compilando frontend React (npm run build)...")
    subprocess.run([npm, "run", "build"], cwd=str(FRONTEND_DIR), check=True)


def _compilar_pyinstaller(icono: Path | None) -> Path:
    sep = ";" if os.name == "nt" else ":"
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--windowed",
        "--name",
        "ModularLearning",
        "--distpath",
        str(RAIZ / "dist"),
        "--workpath",
        str(RAIZ / "build" / "pyinstaller"),
        "--specpath",
        str(RAIZ / "build" / "pyinstaller"),
        "--paths",
        str(BACKEND_SRC),
        "--add-data",
        f"{PROMPTS_DIR}{sep}modular_learning/core/prompts",
        "--add-data",
        f"{STATIC_DIR}{sep}modular_learning/apps/api/static",
        "--add-data",
        f"{FUENTES_PDF_DIR}{sep}modular_learning/infrastructure/pdf/fuentes",
        "--hidden-import",
        "uvicorn.logging",
        "--hidden-import",
        "uvicorn.loops.auto",
        "--hidden-import",
        "uvicorn.protocols.http.auto",
        "--hidden-import",
        "uvicorn.protocols.websockets.auto",
        "--hidden-import",
        "uvicorn.lifespan.on",
        "--hidden-import",
        "multipart",
    ]
    if icono and icono.is_file():
        cmd.extend(["--icon", str(icono)])
    cmd.append(str(ENTRY_POINT))

    print("[build] Empaquetando App Desktop con PyInstaller (--onedir)...")
    subprocess.run(cmd, cwd=str(RAIZ), check=True)
    return RAIZ / "dist" / "ModularLearning"


def _compilar_instalador_inno(version: str) -> None:
    iscc = shutil.which("ISCC.exe") or shutil.which("iscc")
    if not iscc:
        candidato = Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe")
        if candidato.is_file():
            iscc = str(candidato)
    if not iscc:
        print(
            "[info] Inno Setup (ISCC.exe) no esta instalado en este equipo.\n"
            f"   Cuando lo instales, ejecuta: ISCC.exe /DAppVersion={version} {ISS_SCRIPT}"
        )
        return
    print(f"[build] Generando instalador Windows (Inno Setup) para v{version}...")
    subprocess.run(
        [iscc, f"/DAppVersion={version}", str(ISS_SCRIPT)],
        cwd=str(RAIZ),
        check=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Construye la App Desktop de Modular Learning.")
    parser.add_argument(
        "--sin-frontend",
        action="store_true",
        help="Omite `npm run build` (asume que `apps/api/static/` ya está compilado).",
    )
    parser.add_argument(
        "--con-instalador",
        action="store_true",
        help="Intenta compilar también el instalador Inno Setup (`Setup.exe`).",
    )
    args = parser.parse_args()

    version = _version_proyecto()
    if not args.sin_frontend:
        _compilar_frontend()
    if not STATIC_DIR.is_dir():
        raise SystemExit(f"No existe el build del frontend en {STATIC_DIR}.")

    icono = _generar_icono_ico(FAVICON_SVG, ICONO_OUT)
    carpeta_salida = _compilar_pyinstaller(icono)
    print(f"\n[ok] App Desktop generada en: {carpeta_salida}")

    if args.con_instalador:
        _compilar_instalador_inno(version)


if __name__ == "__main__":
    main()
