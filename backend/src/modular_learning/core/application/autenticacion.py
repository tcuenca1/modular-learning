"""Caso de uso de cuentas: inicio de sesión, alta de usuarios y cambio de contraseña."""

from __future__ import annotations

import hashlib
import hmac
import math
import threading
import time
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

from modular_learning.core.domain.usuarios import (
    CredencialesInvalidas,
    DemasiadosIntentos,
    LimitadorIntentos,
    RegistroNoDisponible,
    Usuario,
    UsuarioDuplicado,
    UsuarioInvalido,
    UsuarioNoEncontrado,
    firmar_sesion,
    leer_sesion,
    normalizar_identificador,
    validar_contrasena,
    validar_correo,
    validar_nombre,
)
from modular_learning.core.ports.usuarios import HasheadorContrasenaPort, UsuariosRepo

DURACION_SESION_SEGUNDOS = 14 * 24 * 3600
# Fallos por cuenta, sin importar el origen, a partir de los cuales se considera atacada. No se
# bloquea la cuenta entera para todos (un tercero que conozca el correo la dejaría inutilizable):
# - los orígenes desde los que la cuenta ya entró con éxito siguen entrando sin esperar;
# - los demás comparten un hueco: un intento cada ESPACIO_CUENTA_ATACADA segundos para toda la
#   cuenta (unos 80 por hora, el mismo ritmo máximo que el antiguo bloqueo de 20 cada 15 min,
#   por muchos orígenes que tenga el atacante);
# - y cada origen que ya falló espera además 2**n segundos (n = sus fallos).
FALLOS_MAXIMOS_POR_CUENTA = 20
ESPERA_MAXIMA_CUENTA_ATACADA = 900
ESPACIO_CUENTA_ATACADA = 45
# Orígenes recordados por cuenta (los últimos) y cuentas recordadas: tope de memoria
ORIGENES_CONOCIDOS_POR_CUENTA = 10
CUENTAS_RECORDADAS = 10_000
# Tope de fallos por origen sin importar el usuario (frena probar muchas cuentas)
FALLOS_MAXIMOS_POR_ORIGEN = 20
# Intentos de inicio de sesión por minuto en todo el servidor. Se cuenta ANTES de calcular
# el hash (scrypt, caro a propósito): una avalancha de intentos no agota la CPU
INTENTOS_GLOBALES_POR_MINUTO = 60
# Intentos por minuto desde un mismo origen, mirados ANTES del freno global: así un solo origen
# no puede gastar todo el cupo global y dejar sin acceso a los demás
INTENTOS_POR_ORIGEN_Y_MINUTO = 15
# Registro abierto: intentos de alta que se aceptan desde un mismo origen en una hora
REGISTROS_POR_ORIGEN = 5
VENTANA_REGISTRO_SEGUNDOS = 3600


def _fecha(instante: float) -> str:
    return datetime.fromtimestamp(instante, timezone.utc).isoformat(timespec="seconds")


class AutenticacionService:
    """Cuentas con contraseña y sesiones firmadas; no sabe nada de HTTP ni de cookies."""

    def __init__(
        self,
        repo: UsuariosRepo,
        hasheador: HasheadorContrasenaPort,
        secreto: str,
        limitador: LimitadorIntentos | None = None,
        ahora: Callable[[], float] = time.time,
        duracion: int = DURACION_SESION_SEGUNDOS,
    ):
        if len(secreto) < 16:
            raise ValueError("El secreto de sesión debe tener al menos 16 caracteres.")
        self.repo = repo
        self.hasheador = hasheador
        self._secreto = secreto
        self.limitador = limitador or LimitadorIntentos()
        self.limitador_cuenta = LimitadorIntentos(maximo=FALLOS_MAXIMOS_POR_CUENTA)
        self.limitador_origen = LimitadorIntentos(maximo=FALLOS_MAXIMOS_POR_ORIGEN)
        self.limitador_global = LimitadorIntentos(maximo=INTENTOS_GLOBALES_POR_MINUTO, ventana=60)
        self.limitador_ritmo_origen = LimitadorIntentos(
            maximo=INTENTOS_POR_ORIGEN_Y_MINUTO, ventana=60
        )
        # Las sesiones se guardan dentro de la cuenta: un candado evita perder una al abrir
        # dos a la vez
        self._candado_sesiones = threading.Lock()
        self.limitador_registro = LimitadorIntentos(
            maximo=REGISTROS_POR_ORIGEN, ventana=VENTANA_REGISTRO_SEGUNDOS
        )
        self._ahora = ahora
        self.duracion = duracion
        # Cuenta atacada: orígenes con un acceso correcto y último intento de un origen nuevo
        self._origenes_conocidos: dict[str, list[str]] = {}
        self._hueco_cuenta: dict[str, float] = {}
        self._candado_frenos = threading.Lock()

    # ----------------------------------------------------------------------- sesión
    def iniciar_sesion(
        self, identificador: str, contrasena: str, origen: str = "", agente: str = ""
    ) -> tuple[Usuario, str]:
        """Valida las credenciales y retorna (usuario, token de sesión)."""
        correo = normalizar_identificador(identificador)
        clave = f"{origen}|{correo}"
        ahora = self._ahora()
        # Primero los frenos baratos; el hash solo se calcula si ninguno salta. El ritmo por
        # origen va antes que el global: lo que rechaza no consume cupo global
        self.limitador_ritmo_origen.comprobar(origen, ahora)
        self.limitador_ritmo_origen.registrar_fallo(origen, ahora)
        self.limitador_global.comprobar("*", ahora)
        self.limitador_global.registrar_fallo("*", ahora)
        self.limitador.comprobar(clave, ahora)
        if self.limitador_cuenta.excedida(correo, ahora):
            self._frenar_cuenta_atacada(correo, origen, clave, ahora)
        self.limitador_origen.comprobar(origen, ahora)
        usuario = self.repo.obtener_por_correo(correo)
        # Se verifica siempre (aunque no exista la cuenta) para no revelar cuáles existen por el tiempo
        hash_guardado = usuario.hash_contrasena if usuario else self._hash_falso()
        correcta = self.hasheador.verificar(contrasena or "", hash_guardado)
        if not (usuario and usuario.activo and correcta):
            self.limitador.registrar_fallo(clave, self._ahora())
            self.limitador_cuenta.registrar_fallo(correo, self._ahora())
            self.limitador_origen.registrar_fallo(origen, self._ahora())
            raise CredencialesInvalidas("Correo o contraseña incorrectos.")
        self.limitador.limpiar(clave)
        self.limitador_cuenta.limpiar(correo)
        self._recordar_origen(correo, origen)
        return usuario, self._abrir_sesion(usuario.id, agente)

    def _frenar_cuenta_atacada(self, correo: str, origen: str, clave: str, ahora: float) -> None:
        """Frenos de una cuenta con demasiados fallos (ver ESPACIO_CUENTA_ATACADA)."""
        self.limitador.exigir_espera_progresiva(clave, ahora, ESPERA_MAXIMA_CUENTA_ATACADA)
        with self._candado_frenos:
            if origen in self._origenes_conocidos.get(correo, []):
                return
            ultimo = self._hueco_cuenta.get(correo)
            if ultimo is not None and ahora - ultimo < ESPACIO_CUENTA_ATACADA:
                raise DemasiadosIntentos(math.ceil(ESPACIO_CUENTA_ATACADA - (ahora - ultimo)))
            if len(self._hueco_cuenta) >= CUENTAS_RECORDADAS:
                self._hueco_cuenta.clear()
            self._hueco_cuenta[correo] = ahora

    def _recordar_origen(self, correo: str, origen: str) -> None:
        with self._candado_frenos:
            if correo not in self._origenes_conocidos and (
                len(self._origenes_conocidos) >= CUENTAS_RECORDADAS
            ):
                self._origenes_conocidos.pop(next(iter(self._origenes_conocidos)))
            conocidos = [o for o in self._origenes_conocidos.get(correo, []) if o != origen]
            self._origenes_conocidos[correo] = [*conocidos, origen][-ORIGENES_CONOCIDOS_POR_CUENTA:]

    # ----------------------------------------------------------------------- sesiones
    def _abrir_sesion(self, usuario_id: str, agente: str = "", solo_esta: bool = False) -> str:
        """Registra una sesión en la cuenta y retorna su token. `solo_esta` cierra las demás."""
        with self._candado_sesiones:
            usuario = self._exigir(usuario_id)
            if solo_esta:
                usuario.sesiones = []
            expira = self._ahora() + self.duracion
            sesion_id = usuario.abrir_sesion(self._ahora(), expira, _fecha(self._ahora()), agente)
            self.repo.guardar(usuario)
            return firmar_sesion(self._secreto, usuario, expira, sesion_id)

    def sesion_de_token(self, token: str) -> str:
        """El id de la sesión de un token (sin comprobar si sigue abierta)."""
        leido = leer_sesion(self._secreto, token, self._ahora())
        return leido[2] if leido else ""

    def cerrar_sesion(self, token: str) -> None:
        """Anula en el servidor la sesión del token: aunque alguien copie la cookie, ya no vale."""
        leido = leer_sesion(self._secreto, token, self._ahora())
        if leido:
            self.revocar_sesion(leido[0], leido[2])

    def listar_sesiones(self, usuario_id: str) -> list[dict[str, Any]]:
        """Sesiones abiertas de la cuenta, de la más reciente a la más antigua."""
        usuario = self._exigir(usuario_id)
        ahora = self._ahora()
        vigentes = [s for s in usuario.sesiones if float(s.get("expira", 0)) > ahora]
        return [
            {"id": s["id"], "creada": s.get("creada", ""), "agente": s.get("agente", "")}
            for s in reversed(vigentes)
        ]

    def revocar_sesion(self, usuario_id: str, sesion_id: str) -> bool:
        with self._candado_sesiones:
            usuario = self.repo.obtener(usuario_id)
            if usuario is None:
                return False
            antes = len(usuario.sesiones)
            usuario.sesiones = [s for s in usuario.sesiones if s.get("id") != sesion_id]
            if len(usuario.sesiones) == antes:
                return False
            self.repo.guardar(usuario)
            return True

    def cerrar_otras_sesiones(self, usuario_id: str, sesion_actual: str) -> int:
        """Cierra todas las sesiones de la cuenta salvo la actual; retorna cuántas cerró."""
        with self._candado_sesiones:
            usuario = self._exigir(usuario_id)
            antes = len(usuario.sesiones)
            usuario.sesiones = [s for s in usuario.sesiones if s.get("id") == sesion_actual]
            self.repo.guardar(usuario)
            return antes - len(usuario.sesiones)

    def usuario_de_token(self, token: str) -> Usuario | None:
        """La cuenta a la que pertenece un token vigente; None si es inválido, caducó o cambió."""
        leido = leer_sesion(self._secreto, token, self._ahora())
        if leido is None:
            return None
        usuario_id, huella, sesion_id = leido
        usuario = self.repo.obtener(usuario_id)
        if usuario is None or not usuario.activo or usuario.huella_sesion() != huella:
            return None
        # La sesión debe seguir abierta en el servidor (se cierra al salir o desde otra)
        if not usuario.sesion_abierta(sesion_id, self._ahora()):
            return None
        return usuario

    def _hash_falso(self) -> str:
        if not hasattr(self, "_falso"):
            self._falso = self.hasheador.hashear("contraseña-que-nadie-usa")
        return self._falso

    # ----------------------------------------------------------------------- administración
    def crear_usuario(
        self, correo: str, nombre: str, contrasena: str, es_admin: bool = False
    ) -> Usuario:
        correo_ok = validar_correo(correo)
        usuario = Usuario(
            id=Usuario.nuevo_id(),
            correo=correo_ok,
            nombre=validar_nombre(nombre),
            hash_contrasena=self.hasheador.hashear(validar_contrasena(contrasena)),
            es_admin=es_admin,
            creado=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        if self.repo.obtener_por_correo(correo_ok):
            raise UsuarioDuplicado(f"Ya existe una cuenta con el correo {correo_ok}.")
        self.repo.guardar(usuario)
        return usuario

    def contar_intento_registro(self, origen: str = "") -> None:
        """Anota un intento de alta desde `origen`; lanza DemasiadosIntentos si ya agotó los suyos."""
        clave = f"registro|{origen}"
        self.limitador_registro.comprobar(clave, self._ahora())
        self.limitador_registro.registrar_fallo(clave, self._ahora())

    def registrar(
        self,
        correo: str,
        nombre: str,
        contrasena: str,
        maximo_cuentas: int = 0,
        agente: str = "",
    ) -> tuple[Usuario, str]:
        """
        Alta que hace la propia persona (registro abierto): crea una cuenta sin permisos de
        administrador y retorna (usuario, token de sesión). `maximo_cuentas` (0: sin tope)
        acota el total de cuentas del servidor.
        """
        if maximo_cuentas and len(self.repo.listar()) >= maximo_cuentas:
            raise RegistroNoDisponible(
                "Este servidor ya no admite cuentas nuevas. Escribe a quien lo administra."
            )
        usuario = self.crear_usuario(correo, nombre, contrasena)
        token = self._abrir_sesion(usuario.id, agente)
        return self._exigir(usuario.id), token

    def listar_usuarios(self) -> list[Usuario]:
        return self.repo.listar()

    def actualizar_usuario(
        self, usuario_id: str, activo: bool | None = None, contrasena: str | None = None
    ) -> Usuario:
        usuario = self._exigir(usuario_id)
        if activo is not None:
            if usuario.es_admin and not activo:
                otros = [
                    u for u in self.repo.listar() if u.es_admin and u.activo and u.id != usuario.id
                ]
                if not otros:
                    raise UsuarioInvalido("No se puede desactivar al único administrador activo.")
            usuario.activo = activo
            if not activo:
                usuario.sesiones = []
        if contrasena is not None:
            usuario.hash_contrasena = self.hasheador.hashear(validar_contrasena(contrasena))
            usuario.sesiones = []  # quien tuviera la contraseña anterior queda fuera
        self.repo.guardar(usuario)
        return usuario

    def cambiar_contrasena(self, usuario_id: str, actual: str, nueva: str, agente: str = "") -> str:
        """Cambia la contraseña propia y retorna un token nuevo (el anterior queda invalidado)."""
        usuario = self._exigir(usuario_id)
        if not self.hasheador.verificar(actual or "", usuario.hash_contrasena):
            raise CredencialesInvalidas("La contraseña actual no es correcta.")
        usuario.hash_contrasena = self.hasheador.hashear(validar_contrasena(nueva))
        self.repo.guardar(usuario)
        # Una sesión nueva para quien la cambió; las demás quedan cerradas
        return self._abrir_sesion(usuario.id, agente, solo_esta=True)

    def _huella_entorno(self, contrasena: str) -> str:
        """
        Marca para detectar que ML_CONTRASENA cambió. Va firmada con el secreto de sesión:
        quien obtenga una copia de los datos no puede usarla para probar contraseñas.
        """
        firma = hmac.new(self._secreto.encode(), contrasena.encode(), hashlib.sha256)
        return "v2:" + firma.hexdigest()[:32]

    @staticmethod
    def _huella_antigua(contrasena: str) -> str:
        """Formato anterior (sin secreto); solo se usa para migrar las cuentas existentes."""
        return hashlib.sha256(contrasena.encode()).hexdigest()[:16]

    def asegurar_admin(self, identificador: str, nombre: str, contrasena: str) -> Usuario:
        """
        Crea la cuenta de administrador del entorno. En arranques posteriores NO pisa la
        contraseña que el administrador haya cambiado en la web: solo la restablece cuando
        ML_CONTRASENA cambió respecto de la última vez (es la vía de recuperación).
        """
        correo = normalizar_identificador(identificador)
        validar_contrasena(contrasena)
        huella = self._huella_entorno(contrasena)
        existente = self.repo.obtener_por_correo(correo)
        if existente is None:
            usuario = Usuario(
                id=Usuario.nuevo_id(),
                correo=correo,
                nombre=validar_nombre(nombre),
                hash_contrasena=self.hasheador.hashear(contrasena),
                es_admin=True,
                creado=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                huella_entorno=huella,
            )
            self.repo.guardar(usuario)
            return usuario
        cambios = False
        if existente.huella_entorno == self._huella_antigua(contrasena):
            existente.huella_entorno = huella  # misma contraseña: solo se migra la marca
            cambios = True
        if existente.huella_entorno != huella:
            existente.hash_contrasena = self.hasheador.hashear(contrasena)
            existente.huella_entorno = huella
            existente.sesiones = []
            cambios = True
        if not (existente.es_admin and existente.activo):
            existente.es_admin, existente.activo = True, True
            cambios = True
        if cambios:
            self.repo.guardar(existente)
        return existente

    def _exigir(self, usuario_id: str) -> Usuario:
        usuario = self.repo.obtener(usuario_id)
        if usuario is None:
            raise UsuarioNoEncontrado("Cuenta no encontrada.")
        return usuario


__all__ = ["DURACION_SESION_SEGUNDOS", "AutenticacionService"]
