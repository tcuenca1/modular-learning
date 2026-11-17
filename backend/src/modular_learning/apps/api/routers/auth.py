"""Router de cuentas: sesión, contraseña propia y administración de usuarios."""

from __future__ import annotations

import hmac
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from modular_learning.apps.api.actividad import resumir_agente
from modular_learning.apps.api.autenticacion import NOMBRE_COOKIE, token_de_cookie
from modular_learning.apps.api.dependencies import get_container
from modular_learning.apps.api.errores import error_cliente
from modular_learning.apps.api.seguridad import (
    codigo_registro,
    en_nube,
    es_https,
    ip_cliente,
    max_cuentas,
    registro_abierto,
)
from modular_learning.bootstrap import Container
from modular_learning.core.application.autenticacion import AutenticacionService
from modular_learning.core.domain.usuarios import (
    CredencialesInvalidas,
    DemasiadosIntentos,
    RegistroNoDisponible,
    Usuario,
    UsuarioDuplicado,
    UsuarioInvalido,
    UsuarioNoEncontrado,
)
from modular_learning.infrastructure.persistence.actividad import RegistroActividad
from modular_learning.infrastructure.persistence.almacen import cuentas_activas

router = APIRouter(prefix="/api/auth", tags=["auth"])


class Login(BaseModel):
    correo: str = Field(min_length=1, max_length=200)
    contrasena: str = Field(min_length=1, max_length=500)


class CambioContrasena(BaseModel):
    actual: str = Field(max_length=500)
    nueva: str = Field(max_length=500)


class NuevoUsuario(BaseModel):
    correo: str = Field(max_length=200)
    nombre: str = Field(max_length=200)
    contrasena: str = Field(max_length=500)


class Registro(NuevoUsuario):
    codigo: str = Field(default="", max_length=200)


class CambiosUsuario(BaseModel):
    activo: bool | None = None
    contrasena: str | None = Field(default=None, max_length=500)


def _servicio(contenedor: Annotated[Container, Depends(get_container)]) -> AutenticacionService:
    if contenedor.autenticacion_service is None:
        raise HTTPException(status_code=404, detail="El acceso con cuentas no está activo.")
    return contenedor.autenticacion_service


def _usuario(request: Request) -> Usuario:
    usuario = getattr(request.state, "usuario", None)
    if usuario is None:
        raise HTTPException(status_code=401, detail="Inicia sesión para continuar.")
    return usuario


def _admin(usuario: Annotated[Usuario, Depends(_usuario)]) -> Usuario:
    if not usuario.es_admin:
        raise HTTPException(status_code=403, detail="Solo el administrador puede hacer esto.")
    return usuario


def _origen(request: Request) -> str:
    """IP del visitante, contando los proxies de confianza (ver `ML_PROXIES_CONFIABLES`)."""
    directa = request.client.host if request.client else ""
    return ip_cliente(request.headers.get("x-forwarded-for", ""), directa)


def _agente(request: Request) -> str:
    return resumir_agente(request.headers.get("user-agent", ""))


def _actividad(
    contenedor: Annotated[Container, Depends(get_container)],
) -> RegistroActividad | None:
    return getattr(contenedor, "registro_actividad", None)


Actividad = Annotated[RegistroActividad | None, Depends(_actividad)]


def _anotar(actividad: RegistroActividad | None, tipo: str, **datos: str) -> None:
    if actividad is not None:
        actividad.evento(tipo, **datos)


def _token(request: Request) -> str:
    return token_de_cookie(request.headers.get("cookie", ""))


def _poner_cookie(request: Request, respuesta: Response, token: str, segundos: int) -> None:
    respuesta.set_cookie(
        NOMBRE_COOKIE,
        token,
        max_age=segundos,
        httponly=True,
        # Solo por HTTPS en la nube o si la petición llegó cifrada (directa o tras un proxy)
        secure=en_nube() or es_https(request.scope),
        samesite="lax",
        path="/",
    )


@router.get("/yo")
def yo(request: Request) -> dict[str, Any]:
    usuario = getattr(request.state, "usuario", None)
    return {
        "autenticacion": cuentas_activas(),
        "usuario": usuario.publico() if usuario else None,
        "registro": cuentas_activas() and registro_abierto(),
        "registro_con_codigo": bool(codigo_registro()),
    }


@router.post("/login")
def iniciar_sesion(
    body: Login,
    request: Request,
    respuesta: Response,
    servicio: Annotated[AutenticacionService, Depends(_servicio)],
    actividad: Actividad,
) -> dict[str, Any]:
    if not servicio.listar_usuarios():
        # Ninguna cuenta existe: el arranque no pudo crear la del administrador (p. ej. porque
        # ML_CONTRASENA es demasiado corta). Decirlo evita que parezca "credenciales incorrectas".
        raise HTTPException(
            status_code=503,
            detail=(
                "El servidor aún no tiene la cuenta de administrador. Revisa que ML_USUARIO y "
                "ML_CONTRASENA estén definidas en el servidor y que la contraseña tenga al "
                "menos 10 caracteres; después reinicia el servicio."
            ),
        )
    try:
        usuario, token = servicio.iniciar_sesion(
            body.correo, body.contrasena, _origen(request), _agente(request)
        )
    except CredencialesInvalidas as e:
        _anotar(actividad, "acceso_fallido", correo=body.correo, origen=_origen(request))
        raise HTTPException(status_code=401, detail=str(e)) from e
    except DemasiadosIntentos as e:
        _anotar(actividad, "acceso_bloqueado", correo=body.correo, origen=_origen(request))
        raise HTTPException(
            status_code=429, detail=str(e), headers={"Retry-After": str(e.espera_segundos)}
        ) from e
    _anotar(
        actividad,
        "acceso",
        cuenta_id=usuario.id,
        correo=usuario.correo,
        origen=_origen(request),
        detalle=_agente(request),
    )
    _poner_cookie(request, respuesta, token, servicio.duracion)
    return {"usuario": usuario.publico()}


@router.post("/registro", status_code=201)
def registrarse(
    body: Registro,
    request: Request,
    respuesta: Response,
    servicio: Annotated[AutenticacionService, Depends(_servicio)],
) -> dict[str, Any]:
    """Alta por la propia persona; solo con `ML_REGISTRO_ABIERTO` o `ML_CODIGO_REGISTRO`."""
    actividad = _actividad_de(request)
    if not registro_abierto():
        raise HTTPException(
            status_code=403,
            detail="El registro no está abierto. Pide tu cuenta a quien administra el servidor.",
        )
    try:
        # Cada intento cuenta: frena las altas en masa y adivinar el código de invitación
        servicio.contar_intento_registro(_origen(request))
        esperado = codigo_registro()
        if esperado and not hmac.compare_digest(body.codigo.strip().encode(), esperado.encode()):
            raise HTTPException(status_code=403, detail="El código de invitación no es correcto.")
        usuario, token = servicio.registrar(
            body.correo, body.nombre, body.contrasena, max_cuentas(), _agente(request)
        )
    except DemasiadosIntentos as e:
        raise HTTPException(
            status_code=429, detail=str(e), headers={"Retry-After": str(e.espera_segundos)}
        ) from e
    except RegistroNoDisponible as e:
        raise HTTPException(status_code=403, detail=str(e)) from e
    except UsuarioDuplicado as e:
        raise error_cliente(e, 409) from e
    except UsuarioInvalido as e:
        raise error_cliente(e, 422) from e
    _anotar(
        actividad,
        "registro",
        cuenta_id=usuario.id,
        correo=usuario.correo,
        origen=_origen(request),
        detalle=_agente(request),
    )
    _poner_cookie(request, respuesta, token, servicio.duracion)
    return {"usuario": usuario.publico()}


def _actividad_de(request: Request) -> RegistroActividad | None:
    contenedor = getattr(request.app.state, "container", None)
    return getattr(contenedor, "registro_actividad", None)


@router.post("/logout")
def cerrar_sesion(request: Request, respuesta: Response) -> dict[str, bool]:
    """Cierra la sesión también en el servidor: la cookie deja de valer aunque se copie."""
    contenedor = getattr(request.app.state, "container", None)
    servicio = getattr(contenedor, "autenticacion_service", None)
    usuario = getattr(request.state, "usuario", None)
    token = _token(request)
    if servicio is not None and token:
        servicio.cerrar_sesion(token)
    if usuario is not None:
        _anotar(_actividad_de(request), "salida", cuenta_id=usuario.id, correo=usuario.correo)
    respuesta.delete_cookie(NOMBRE_COOKIE, path="/")
    return {"ok": True}


@router.get("/sesiones")
def listar_sesiones(
    request: Request,
    usuario: Annotated[Usuario, Depends(_usuario)],
    servicio: Annotated[AutenticacionService, Depends(_servicio)],
) -> dict[str, Any]:
    actual = servicio.sesion_de_token(_token(request))
    return {
        "sesiones": [
            {**s, "actual": s["id"] == actual} for s in servicio.listar_sesiones(usuario.id)
        ]
    }


@router.delete("/sesiones/{sesion_id}")
def cerrar_una_sesion(
    sesion_id: str,
    usuario: Annotated[Usuario, Depends(_usuario)],
    servicio: Annotated[AutenticacionService, Depends(_servicio)],
) -> dict[str, bool]:
    if not servicio.revocar_sesion(usuario.id, sesion_id):
        raise HTTPException(status_code=404, detail="Esa sesión ya no está abierta.")
    return {"ok": True}


@router.post("/sesiones/cerrar-otras")
def cerrar_otras_sesiones(
    request: Request,
    usuario: Annotated[Usuario, Depends(_usuario)],
    servicio: Annotated[AutenticacionService, Depends(_servicio)],
) -> dict[str, int]:
    actual = servicio.sesion_de_token(_token(request))
    return {"cerradas": servicio.cerrar_otras_sesiones(usuario.id, actual)}


@router.get("/actividad")
def ver_actividad(
    _: Annotated[Usuario, Depends(_admin)],
    servicio: Annotated[AutenticacionService, Depends(_servicio)],
    actividad: Actividad,
    dias: int = 7,
) -> dict[str, Any]:
    """Accesos, acciones por cuenta y visitas de los últimos días (solo administrador)."""
    cuentas = {u.id: u for u in servicio.listar_usuarios()}
    salida = []
    for dia in actividad.dias(dias) if actividad else []:
        resumen = [
            {
                "cuenta_id": cuenta_id,
                "correo": cuentas[cuenta_id].correo if cuenta_id in cuentas else "",
                "nombre": cuentas[cuenta_id].nombre if cuenta_id in cuentas else "Cuenta borrada",
                "acciones": acciones,
            }
            for cuenta_id, acciones in dia["acciones"].items()
        ]
        salida.append({**{k: v for k, v in dia.items() if k != "acciones"}, "resumen": resumen})
    return {"dias": salida}


@router.post("/contrasena")
def cambiar_contrasena(
    body: CambioContrasena,
    request: Request,
    respuesta: Response,
    usuario: Annotated[Usuario, Depends(_usuario)],
    servicio: Annotated[AutenticacionService, Depends(_servicio)],
) -> dict[str, bool]:
    try:
        token = servicio.cambiar_contrasena(usuario.id, body.actual, body.nueva, _agente(request))
    except CredencialesInvalidas as e:
        raise HTTPException(status_code=401, detail=str(e)) from e
    except UsuarioInvalido as e:
        raise error_cliente(e, 422) from e
    _anotar(_actividad_de(request), "contrasena", cuenta_id=usuario.id, correo=usuario.correo)
    # Las demás sesiones quedan cerradas; esta recibe un token nuevo
    _poner_cookie(request, respuesta, token, servicio.duracion)
    return {"ok": True}


@router.get("/usuarios")
def listar_usuarios(
    _: Annotated[Usuario, Depends(_admin)],
    servicio: Annotated[AutenticacionService, Depends(_servicio)],
) -> dict[str, Any]:
    return {"usuarios": [u.publico() for u in servicio.listar_usuarios()]}


@router.post("/usuarios", status_code=201)
def crear_usuario(
    body: NuevoUsuario,
    _: Annotated[Usuario, Depends(_admin)],
    servicio: Annotated[AutenticacionService, Depends(_servicio)],
) -> dict[str, Any]:
    try:
        return {
            "usuario": servicio.crear_usuario(body.correo, body.nombre, body.contrasena).publico()
        }
    except UsuarioDuplicado as e:
        raise error_cliente(e, 409) from e
    except UsuarioInvalido as e:
        raise error_cliente(e, 422) from e


@router.patch("/usuarios/{usuario_id}")
def actualizar_usuario(
    usuario_id: str,
    body: CambiosUsuario,
    _: Annotated[Usuario, Depends(_admin)],
    servicio: Annotated[AutenticacionService, Depends(_servicio)],
) -> dict[str, Any]:
    try:
        return {
            "usuario": servicio.actualizar_usuario(
                usuario_id, body.activo, body.contrasena
            ).publico()
        }
    except UsuarioNoEncontrado as e:
        raise error_cliente(e, 404) from e
    except UsuarioInvalido as e:
        raise error_cliente(e, 422) from e


__all__ = ["router"]
