"""Anota en el registro de actividad las acciones de cada cuenta y las visitas a la web."""

from __future__ import annotations

import re

from anyio import to_thread
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from modular_learning.apps.api.autenticacion import token_de_cookie
from modular_learning.core.application.autenticacion import AutenticacionService
from modular_learning.infrastructure.persistence.actividad import RegistroActividad

# (método, ruta) → nombre de la acción en el resumen del administrador
ACCIONES: list[tuple[str, re.Pattern[str], str]] = [
    ("POST", re.compile(r"^/api/tutoria/iniciar$"), "Tutorías iniciadas"),
    ("POST", re.compile(r"^/api/tutoria/[^/]+/finalizar$"), "Tutorías terminadas"),
    ("POST", re.compile(r"^/api/tutoria/[^/]+/duda$"), "Dudas al tutor"),
    ("POST", re.compile(r"^/api/guias$"), "Guías creadas"),
    ("GET", re.compile(r"^/api/quiz/generar$"), "Cuestionarios"),
    ("POST", re.compile(r"^/api/silabo/extraer$"), "Sílabos leídos"),
    ("POST", re.compile(r"^/api/silabo/generar$"), "Cronogramas generados"),
    ("POST", re.compile(r"^/api/material/ingestar$"), "Materiales procesados"),
    ("POST", re.compile(r"^/api/materias$"), "Asignaturas creadas"),
]
PAGINAS_VISITA = ("/", "/entrar")


def accion_de(metodo: str, ruta: str) -> str | None:
    for m, patron, nombre in ACCIONES:
        if m == metodo and patron.match(ruta):
            return nombre
    return None


def resumir_agente(agente: str) -> str:
    """«Chrome en Windows» a partir de la cabecera User-Agent (sin guardarla entera)."""
    a = agente or ""
    navegador = next(
        (
            nombre
            for clave, nombre in (
                ("Edg/", "Edge"),
                ("OPR/", "Opera"),
                ("Firefox/", "Firefox"),
                ("Chrome/", "Chrome"),
                ("Safari/", "Safari"),
            )
            if clave in a
        ),
        "",
    )
    sistema = next(
        (
            nombre
            for clave, nombre in (
                ("Android", "Android"),
                ("iPhone", "iPhone"),
                ("iPad", "iPad"),
                ("Windows", "Windows"),
                ("Mac OS X", "macOS"),
                ("Linux", "Linux"),
            )
            if clave in a
        ),
        "",
    )
    if navegador and sistema:
        return f"{navegador} en {sistema}"
    return navegador or sistema or "Navegador desconocido"


class RegistroUso:
    """
    Middleware que va DENTRO del de autenticación (necesita saber la cuenta). Anota una acción
    cuando la petición termina bien, y una visita cuando se carga la web sin sesión.
    """

    def __init__(
        self,
        app: ASGIApp,
        registro: RegistroActividad,
        servicio: AutenticacionService | None,
    ):
        self.app = app
        self.registro = registro
        self.servicio = servicio

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        estado = {"codigo": 0}

        async def enviar(mensaje: Message) -> None:
            if mensaje["type"] == "http.response.start":
                estado["codigo"] = mensaje["status"]
            await send(mensaje)

        await self.app(scope, receive, enviar)

        if not 200 <= estado["codigo"] < 300:
            return
        ruta, metodo = scope.get("path", ""), scope.get("method", "")
        if ruta.startswith("/api/"):
            usuario = scope.get("state", {}).get("usuario")
            nombre = accion_de(metodo, ruta)
            if usuario is not None and nombre:
                # Escribir en el almacén bloquea: se hace fuera del bucle de eventos
                await to_thread.run_sync(self.registro.accion, usuario.id, nombre)
        elif (
            metodo == "GET"
            and ruta in PAGINAS_VISITA
            and not await to_thread.run_sync(self._con_sesion, scope)
        ):
            await to_thread.run_sync(self.registro.visita)

    def _con_sesion(self, scope: Scope) -> bool:
        if self.servicio is None:
            return False
        cabeceras = {k.decode().lower(): v.decode() for k, v in scope.get("headers", [])}
        token = token_de_cookie(cabeceras.get("cookie", ""))
        return bool(token) and self.servicio.usuario_de_token(token) is not None


__all__ = ["ACCIONES", "RegistroUso", "accion_de", "resumir_agente"]
