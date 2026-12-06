"""Cabeceras de seguridad, cabeceras de caché y validación del encabezado Host.

Variables de entorno (ver docs/DESPLIEGUE.md):
- `ML_HOSTS_PERMITIDOS`: hosts aceptados, separados por comas (`*` desactiva la comprobación).
  Por defecto `localhost,127.0.0.1`; en Render se añade `RENDER_EXTERNAL_HOSTNAME`.
- `ML_EN_NUBE=1`: añade HSTS; `/docs`, `/redoc` y `/openapi.json` se desactivan en la nube
  y siempre que haya login.
- `ML_MODO_LOCAL=1`: activa funciones de disco local (carpetas de material, bóveda de Obsidian,
  proyectos y plugins). Por defecto está desactivado en `ml-web` y se ignora con nube o login.
- `ML_MAX_SUBIDA_MB`: tamaño máximo de un archivo subido (por defecto 25 MB).
- `ML_ACEPTO_SIN_LOGIN=1`: permite escuchar fuera de este equipo sin login (no recomendado).
"""

from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlsplit

from starlette.datastructures import MutableHeaders
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from modular_learning.infrastructure.persistence.almacen import cuentas_activas

RUTAS_LIBRES = ("/api/salud",)
HOSTS_POR_DEFECTO = ("localhost", "127.0.0.1")

# Compatible con el build de Vite: scripts y estilos propios; las fuentes vienen de Google Fonts
# y los estilos en línea los emite React (atributo style).
POLITICA_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "font-src 'self' data:; "
    "img-src 'self' data: blob:; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)

CABECERAS_SEGURIDAD = {
    "Content-Security-Policy": POLITICA_CSP,
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}
CACHE_ASSETS = "public, max-age=31536000, immutable"

MAX_SUBIDA_MB_POR_DEFECTO = 25
# Tope de un cuerpo que no es una subida de archivo (JSON de la API)
MAX_CUERPO_JSON_BYTES = 2 * 1024 * 1024
HOSTS_LOCALES = ("127.0.0.1", "localhost", "::1")
MAX_CUENTAS_POR_DEFECTO = 50


VALORES_SI = ("1", "true", "si", "sí")  # los mismos que ML_REQUIERE_ACCESO


def en_nube() -> bool:
    """
    True en el despliegue en la nube (`ML_EN_NUBE`). Es el único sitio que lee la variable:
    HSTS, cookies `Secure` y ocultar `/docs` dependen de él.
    Acepta 1/true/si como `ML_REQUIERE_ACCESO`.
    """
    return os.getenv("ML_EN_NUBE", "").strip().lower() in VALORES_SI


def modo_local() -> bool:
    """
    True solo si se habilita explícitamente la integración con el disco local (`ML_MODO_LOCAL`)
    y la instancia no corre en la nube ni con cuentas activas.
    Por defecto es False en la web (modo web autocontenido).
    """
    if en_nube() or cuentas_activas():
        return False
    return os.getenv("ML_MODO_LOCAL", "").strip().lower() in VALORES_SI


def hosts_permitidos() -> list[str]:
    """Hosts aceptados según `ML_HOSTS_PERMITIDOS` (o los de por defecto)."""
    configurados = [h.strip() for h in os.getenv("ML_HOSTS_PERMITIDOS", "").split(",") if h.strip()]
    hosts = configurados or list(HOSTS_POR_DEFECTO)
    render = os.getenv("RENDER_EXTERNAL_HOSTNAME", "").strip()
    if render and render not in hosts:
        hosts.append(render)
    return hosts


def max_subida_bytes() -> int:
    """Tamaño máximo de una subida según `ML_MAX_SUBIDA_MB` (valores inválidos: el de por defecto)."""
    try:
        megas = float(os.getenv("ML_MAX_SUBIDA_MB", "") or MAX_SUBIDA_MB_POR_DEFECTO)
    except ValueError:
        megas = MAX_SUBIDA_MB_POR_DEFECTO
    if megas <= 0:
        megas = MAX_SUBIDA_MB_POR_DEFECTO
    return int(megas * 1024 * 1024)


# Campos de las respuestas que llevan rutas del disco del servidor
CAMPOS_RUTA = ("carpeta", "ruta_origen", "ruta_nota_obsidian", "ruta")


def sin_rutas_del_servidor(datos: dict[str, Any]) -> dict[str, Any]:
    """
    En modo web (o en la nube) las rutas son del disco del servidor, no del equipo de quien
    usa la app: se deja solo el último tramo (el nombre de la carpeta o del archivo).
    """
    if modo_local():
        return datos
    copia = dict(datos)
    for campo in CAMPOS_RUTA:
        valor = copia.get(campo)
        if isinstance(valor, str) and valor:
            copia[campo] = valor.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]
    return copia


def proxies_confiables() -> int:
    """
    Proxies propios delante del servidor (`ML_PROXIES_CONFIABLES`). Cada uno añade una IP
    al final de X-Forwarded-For: la del visitante es la que queda justo antes de ellos.
    Por defecto 1 en la nube (el de la plataforma) y 0 en local (sin proxy).
    """
    try:
        return max(0, int(os.environ.get("ML_PROXIES_CONFIABLES", "")))
    except ValueError:
        return 1 if en_nube() else 0


def ip_cliente(cabecera_reenvio: str, ip_directa: str) -> str:
    """La IP del visitante según cuántos proxies de confianza hay delante."""
    saltos = proxies_confiables()
    lista = [p.strip() for p in cabecera_reenvio.split(",") if p.strip()]
    if saltos == 0 or not lista:
        return ip_directa
    # La conexión directa la hace el último proxy; las anteriores las añadieron los demás
    indice = len(lista) - (saltos - 1) - 1
    return lista[indice] if indice >= 0 else lista[0]


def codigo_registro() -> str:
    """Código de invitación (`ML_CODIGO_REGISTRO`); vacío si no se exige."""
    return os.environ.get("ML_CODIGO_REGISTRO", "").strip()


def registro_abierto() -> bool:
    """True si cada persona puede crear su cuenta (`ML_REGISTRO_ABIERTO=1` o hay código)."""
    valor = os.environ.get("ML_REGISTRO_ABIERTO", "").strip().lower()
    return valor in ("1", "true", "si", "sí") or bool(codigo_registro())


def max_cuentas() -> int:
    """Tope de cuentas para el registro (`ML_MAX_CUENTAS`; inválido: el de por defecto)."""
    try:
        valor = int(os.environ.get("ML_MAX_CUENTAS", ""))
    except ValueError:
        return MAX_CUENTAS_POR_DEFECTO
    return valor if valor > 0 else MAX_CUENTAS_POR_DEFECTO


def es_host_local(host: str) -> bool:
    return host.strip().lower() in HOSTS_LOCALES


def comprobar_arranque(host: str, con_login: bool) -> None:
    """
    Impide escuchar fuera de este equipo sin login: cualquiera en la red podría leer las carpetas
    configuradas y gastar la cuota de la IA. Se puede forzar con `ML_ACEPTO_SIN_LOGIN=1`.
    """
    if con_login or es_host_local(host) or os.getenv("ML_ACEPTO_SIN_LOGIN") == "1":
        return
    raise SystemExit(
        f"No se inicia el servidor: escucharía en {host} (accesible desde la red) sin login.\n"
        "Activa las cuentas con ML_REQUIERE_ACCESO=1, ML_USUARIO y ML_CONTRASENA, o usa "
        "WEB_HOST=127.0.0.1.\nSi de verdad quieres exponerlo sin login, define "
        "ML_ACEPTO_SIN_LOGIN=1."
    )


def _cabeceras(scope: Scope) -> dict[str, str]:
    return {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}


def es_https(scope: Scope) -> bool:
    """True si la petición llegó por HTTPS, directamente o a través de un proxy inverso."""
    if scope.get("scheme") == "https":
        return True
    reenviado = _cabeceras(scope).get("x-forwarded-proto", "")
    return reenviado.split(",")[0].strip().lower() == "https"


class _CuerpoDemasiadoGrande(Exception):
    pass


class LimiteCuerpo:
    """Responde 413 a los cuerpos que superan el tope (subidas: `ML_MAX_SUBIDA_MB`; resto: 2 MB)."""

    def __init__(self, app: ASGIApp, max_subida: int | None = None):
        self.app = app
        self.max_subida = max_subida

    def _limite(self, cabeceras: dict[str, str]) -> int:
        if cabeceras.get("content-type", "").lower().startswith("multipart/"):
            return self.max_subida if self.max_subida is not None else max_subida_bytes()
        return MAX_CUERPO_JSON_BYTES

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] in ("GET", "HEAD", "OPTIONS"):
            await self.app(scope, receive, send)
            return
        cabeceras = _cabeceras(scope)
        limite = self._limite(cabeceras)

        async def rechazar() -> None:
            megas = max(1, round(limite / (1024 * 1024)))
            respuesta = JSONResponse(
                {"detail": f"El envío supera el tamaño máximo permitido ({megas} MB)."},
                status_code=413,
            )
            await respuesta(scope, receive, send)

        declarado = cabeceras.get("content-length", "")
        if declarado.isdigit() and int(declarado) > limite:
            await rechazar()
            return

        recibido = 0
        iniciada = False

        async def recibir() -> Message:
            nonlocal recibido
            mensaje = await receive()
            if mensaje["type"] == "http.request":
                recibido += len(mensaje.get("body", b""))
                if recibido > limite:
                    raise _CuerpoDemasiadoGrande
            return mensaje

        async def enviar(mensaje: Message) -> None:
            nonlocal iniciada
            if mensaje["type"] == "http.response.start":
                iniciada = True
            await send(mensaje)

        try:
            await self.app(scope, recibir, enviar)
        except _CuerpoDemasiadoGrande:
            if not iniciada:
                await rechazar()


class MismoOrigen:
    """
    Rechaza las peticiones a `/api/` que vienen de otra web (CSRF): una página ajena no puede
    lanzar ingestas ni gastar cuota de IA usando el navegador del estudiante. Las peticiones sin
    cabeceras de navegador (CLI, scripts, pruebas) pasan.
    """

    def __init__(self, app: ASGIApp):
        self.app = app

    @staticmethod
    def _ajena(cabeceras: dict[str, str]) -> bool:
        sitio = cabeceras.get("sec-fetch-site", "").strip().lower()
        if sitio:
            return sitio not in ("same-origin", "none")
        origen = cabeceras.get("origin", "").strip()
        if not origen:
            return False
        return urlsplit(origen).netloc.lower() != cabeceras.get("host", "").strip().lower()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        ruta = scope.get("path", "")
        if (
            scope["type"] == "http"
            and ruta.startswith("/api/")
            and ruta not in RUTAS_LIBRES
            and self._ajena(_cabeceras(scope))
        ):
            respuesta = JSONResponse(
                {"detail": "Petición rechazada: proviene de otro sitio web."}, status_code=403
            )
            await respuesta(scope, receive, send)
            return
        await self.app(scope, receive, send)


class HostsConfiables(TrustedHostMiddleware):
    """Rechaza Host no permitidos, pero deja pasar el healthcheck de la plataforma."""

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["path"] in RUTAS_LIBRES:
            await self.app(scope, receive, send)
            return
        await super().__call__(scope, receive, send)


class CabecerasSeguridad:
    """Añade las cabeceras de seguridad a toda respuesta y la caché larga a `/assets/`."""

    def __init__(self, app: ASGIApp, hsts: bool = False):
        self.app = app
        self.hsts = hsts

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope["path"]

        async def enviar(mensaje: Message) -> None:
            if mensaje["type"] == "http.response.start":
                cabeceras = MutableHeaders(scope=mensaje)
                for nombre, valor in CABECERAS_SEGURIDAD.items():
                    cabeceras.setdefault(nombre, valor)
                if self.hsts:
                    cabeceras.setdefault("Strict-Transport-Security", "max-age=31536000")
                if path.startswith("/assets/") and mensaje["status"] == 200:
                    # Los nombres de /assets llevan hash del contenido: pueden cachearse siempre
                    cabeceras.setdefault("Cache-Control", CACHE_ASSETS)
                elif path == "/" or path == "/index.html":
                    cabeceras.setdefault("Cache-Control", "no-cache")
                elif path.startswith("/api/"):
                    # Datos de una cuenta: ni el navegador ni un proxy los guardan (el botón
                    # «atrás» tras cerrar sesión no debe mostrarlos)
                    cabeceras.setdefault("Cache-Control", "no-store")
            await send(mensaje)

        await self.app(scope, receive, enviar)


__all__ = [
    "CABECERAS_SEGURIDAD",
    "CACHE_ASSETS",
    "POLITICA_CSP",
    "CabecerasSeguridad",
    "HostsConfiables",
    "LimiteCuerpo",
    "MismoOrigen",
    "codigo_registro",
    "comprobar_arranque",
    "en_nube",
    "es_host_local",
    "es_https",
    "hosts_permitidos",
    "ip_cliente",
    "max_cuentas",
    "max_subida_bytes",
    "modo_local",
    "proxies_confiables",
    "registro_abierto",
    "sin_rutas_del_servidor",
]
