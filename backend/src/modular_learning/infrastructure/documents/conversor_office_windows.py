"""Adaptador de ConversorPdfPort para Windows usando Microsoft Office (PowerPoint y Word)."""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from modular_learning.core.ports.conversor_pdf import ConversorPdfPort

logger = logging.getLogger(__name__)

EXTENSIONES_POWERPOINT = (".pptx", ".ppt")
EXTENSIONES_WORD = (".docx", ".doc")

_SCRIPT_POWERPOINT = r"""
$ErrorActionPreference = 'Stop'
$entrada = $env:ML_OFFICE_ENTRADA
$salida = $env:ML_OFFICE_SALIDA
$yaAbierto = @(Get-Process -Name POWERPNT -ErrorAction SilentlyContinue).Count -gt 0
$app = $null
$pres = $null
try {
    $app = New-Object -ComObject PowerPoint.Application
    # ReadOnly = msoTrue (-1), Untitled = msoFalse (0), WithWindow = msoFalse (0)
    $pres = $app.Presentations.Open($entrada, -1, 0, 0)
    # ppSaveAsPDF = 32
    $pres.SaveAs($salida, 32)
} finally {
    if ($pres -ne $null) {
        try { $pres.Close() } catch {}
        [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($pres)
    }
    if ($app -ne $null) {
        $quedan = 0
        try { $quedan = $app.Presentations.Count } catch {}
        if (-not $yaAbierto -and $quedan -eq 0) {
            try { $app.Quit() } catch {}
        }
        [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($app)
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
""".strip()

_SCRIPT_WORD = r"""
$ErrorActionPreference = 'Stop'
$entrada = $env:ML_OFFICE_ENTRADA
$salida = $env:ML_OFFICE_SALIDA
$yaAbierto = @(Get-Process -Name WINWORD -ErrorAction SilentlyContinue).Count -gt 0
$app = $null
$doc = $null
try {
    $app = New-Object -ComObject Word.Application
    $app.Visible = $false
    $app.DisplayAlerts = 0
    # ConfirmConversions = false, ReadOnly = true
    $doc = $app.Documents.Open($entrada, $false, $true)
    # wdExportFormatPDF = 17
    $doc.ExportAsFixedFormat($salida, 17)
} finally {
    if ($doc -ne $null) {
        try { $doc.Close(0) } catch {}
        [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($doc)
    }
    if ($app -ne $null) {
        $quedan = 0
        try { $quedan = $app.Documents.Count } catch {}
        if (-not $yaAbierto -and $quedan -eq 0) {
            try { $app.Quit(0) } catch {}
        }
        [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($app)
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
""".strip()


def _prog_id_registrado(prog_id: str) -> bool:
    """Comprueba en el Registro de Windows si un ProgID COM de Office está instalado."""
    if sys.platform != "win32":
        return False
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, prog_id):
            return True
    except OSError:
        return False


def buscar_powershell() -> str | None:
    """Busca powershell.exe en Windows."""
    if sys.platform != "win32":
        return None
    en_path = shutil.which("powershell") or shutil.which("powershell.exe")
    if en_path:
        return en_path
    system_root = os.getenv("SystemRoot", r"C:\Windows")
    candidato = os.path.join(system_root, "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
    return candidato if os.path.isfile(candidato) else None


def office_disponible_para(extension: str) -> bool:
    """Indica si Microsoft PowerPoint o Word está disponible en Windows para la extensión dada."""
    if sys.platform != "win32":
        return False
    ext = extension.lower()
    if ext in EXTENSIONES_POWERPOINT:
        return _prog_id_registrado("PowerPoint.Application")
    if ext in EXTENSIONES_WORD:
        return _prog_id_registrado("Word.Application")
    return False


class ConversorOfficeWindows(ConversorPdfPort):
    """Convierte .pptx/.ppt y .docx/.doc a PDF en Windows mediante Microsoft Office COM."""

    def __init__(self, ruta_powershell: str | None = None, timeout: int = 90) -> None:
        self.ruta_powershell = ruta_powershell or buscar_powershell()
        self.timeout = timeout

    def convertir_a_pdf(self, ruta_archivo: str) -> str | None:
        if sys.platform != "win32" or not self.ruta_powershell or not os.path.isfile(ruta_archivo):
            return None

        ext = os.path.splitext(ruta_archivo)[1].lower()
        if ext in EXTENSIONES_POWERPOINT:
            if not office_disponible_para(ext):
                return None
            script = _SCRIPT_POWERPOINT
        elif ext in EXTENSIONES_WORD:
            if not office_disponible_para(ext):
                return None
            script = _SCRIPT_WORD
        else:
            return None

        tmp_dir = tempfile.mkdtemp(prefix="ml_office_")
        ruta_entrada = str(Path(ruta_archivo).resolve())
        ruta_pdf = os.path.join(tmp_dir, Path(ruta_archivo).stem + ".pdf")
        env = {
            **os.environ,
            "ML_OFFICE_ENTRADA": ruta_entrada,
            "ML_OFFICE_SALIDA": ruta_pdf,
        }
        cmd = [
            self.ruta_powershell,
            "-NoProfile",
            "-NonInteractive",
            "-WindowStyle",
            "Hidden",
            "-Command",
            script,
        ]
        try:
            resultado = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False,
                env=env,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if resultado.returncode != 0:
                logger.warning(
                    "Fallo al convertir con Microsoft Office (%s): %s",
                    resultado.returncode,
                    resultado.stderr.strip(),
                )
                shutil.rmtree(tmp_dir, ignore_errors=True)
                return None

            if os.path.isfile(ruta_pdf) and os.path.getsize(ruta_pdf) > 0:
                return ruta_pdf

            shutil.rmtree(tmp_dir, ignore_errors=True)
            return None
        except Exception as e:
            logger.warning("Error durante la conversión con Microsoft Office: %s", e)
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return None

    def borrar_temporal(self, ruta_pdf: str) -> None:
        if not ruta_pdf:
            return
        if os.path.isfile(ruta_pdf):
            try:
                os.remove(ruta_pdf)
            except Exception as e:
                logger.warning("No se pudo eliminar archivo PDF temporal %s: %s", ruta_pdf, e)
        dir_tmp = os.path.dirname(ruta_pdf)
        if os.path.basename(dir_tmp).startswith("ml_office_") and os.path.isdir(dir_tmp):
            shutil.rmtree(dir_tmp, ignore_errors=True)


__all__ = [
    "EXTENSIONES_POWERPOINT",
    "EXTENSIONES_WORD",
    "ConversorOfficeWindows",
    "buscar_powershell",
    "office_disponible_para",
]
