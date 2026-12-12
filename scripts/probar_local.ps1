<#
.SYNOPSIS
    Arranca Modular Learning en local con una copia temporal de data/examples
    (sin tocar los datos reales ni usar GEMINI_API_KEY).

.EXAMPLE
    .\scripts\probar_local.ps1
    .\scripts\probar_local.ps1 -Modo web-local
    .\scripts\probar_local.ps1 -Modo desktop
#>

param(
    [ValidateSet("web-publico", "web-local", "desktop")]
    [string]$Modo = "web-publico",
    [int]$Puerto = 8015,
    [switch]$SinLimpiar
)

$ErrorActionPreference = "Stop"
$Raiz = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Raiz "venv\Scripts\python.exe"
$OrigenEjemplos = Join-Path $Raiz "data\examples"
$DirTemp = Join-Path $env:TEMP "ml-prueba-local"

if (-not (Test-Path $Python)) {
    throw "No se encontró el entorno virtual en $Python"
}

if (-not $SinLimpiar -or -not (Test-Path $DirTemp)) {
    Remove-Item $DirTemp -Recurse -Force -ErrorAction SilentlyContinue
    Copy-Item -Path $OrigenEjemplos -Destination $DirTemp -Recurse
}

$env:ML_DATA_DIR = $DirTemp
$env:WEB_PORT = "$Puerto"
$env:GEMINI_API_KEY = ""

Write-Host ""
Write-Host "=== Modular Learning · Prueba en vivo ($Modo) ===" -ForegroundColor Green
Write-Host "Datos temporales : $DirTemp"
Write-Host "Cuota IA         : Desactivada (GEMINI_API_KEY vacia)"

if ($Modo -eq "web-publico") {
    $env:ML_REQUIERE_ACCESO = "1"
    $env:ML_USUARIO = "demo@ejemplo.local"
    $env:ML_CONTRASENA = "DemoSegura2026!"
    $env:ML_REGISTRO_ABIERTO = "1"
    Write-Host "URL              : http://127.0.0.1:$Puerto" -ForegroundColor Cyan
    Write-Host "Usuario prueba   : demo@ejemplo.local"
    Write-Host "Contrasena       : DemoSegura2026!"
    Write-Host "Pulsa Ctrl+C para detener." -ForegroundColor DarkGray
    Write-Host ""
    & $Python -c "from modular_learning.apps.api.main import run; run()"
}
elseif ($Modo -eq "web-local") {
    $env:ML_REQUIERE_ACCESO = "0"
    Remove-Item Env:ML_USUARIO -ErrorAction SilentlyContinue
    Remove-Item Env:ML_CONTRASENA -ErrorAction SilentlyContinue
    Remove-Item Env:ML_REGISTRO_ABIERTO -ErrorAction SilentlyContinue
    Write-Host "URL              : http://127.0.0.1:$Puerto" -ForegroundColor Cyan
    Write-Host "Pulsa Ctrl+C para detener." -ForegroundColor DarkGray
    Write-Host ""
    & $Python -c "from modular_learning.apps.api.main import run; run()"
}
else {
    $env:ML_REQUIERE_ACCESO = "0"
    Write-Host "Abriendo App Desktop con datos temporales..." -ForegroundColor Cyan
    Write-Host ""
    & $Python -c "from modular_learning.apps.desktop.main import main; main()"
}
