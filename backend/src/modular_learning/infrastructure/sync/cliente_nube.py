"""Cliente HTTP para sincronizar un almacén local/Desktop con una instancia web."""

from __future__ import annotations

import http.cookiejar
import json
import threading
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

from modular_learning.core.domain.sincronizacion import (
    ModoSincronizacion,
    es_clave_sincronizable,
    hash_documento,
    planificar_sincronizacion,
)
from modular_learning.infrastructure.persistence.almacen import AlmacenDocumentos

CLAVE_CONFIG_SYNC = "config/sync_cuenta.json"
NOMBRE_COOKIE_SESION = "ml_sesion"
_MAX_BYTES_RESPUESTA = 4 * 1024 * 1024  # 4 MB máx. por respuesta HTTP remota
_HOSTS_HTTP_LOCALES = frozenset({"localhost", "127.0.0.1", "::1"})

# Serializa conectar / desconectar / sincronizar entre hilos (inicio, cierre, API manual)
_LOCK_SYNC = threading.Lock()


class ErrorSyncNube(RuntimeError):
    """Error controlado al conectar o sincronizar con la instancia web remota."""

    def __init__(self, mensaje: str, codigo: int = 502) -> None:
        super().__init__(mensaje)
        self.codigo = codigo


class _SinRedirecciones(urllib.request.HTTPRedirectHandler):
    """Bloquea cualquier redirección 3xx para evitar fuga de cookies/credenciales o SSRF."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        raise ErrorSyncNube(
            "El servidor remoto respondió con una redirección inesperada; usa la URL final exacta.",
            codigo=502,
        )


def _normalizar_url_servidor(url: str) -> str:
    limpia = (url or "").strip().rstrip("/")
    parsed = urllib.parse.urlparse(limpia)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ErrorSyncNube(
            "La URL del servidor debe empezar por https:// (ej. https://tu-app.onrender.com).",
            codigo=422,
        )
    host = (parsed.hostname or "").lower()
    if parsed.scheme == "http" and host not in _HOSTS_HTTP_LOCALES:
        raise ErrorSyncNube(
            "Por seguridad, las instancias remotas deben usar HTTPS (http:// solo se permite en localhost).",
            codigo=422,
        )
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}".rstrip("/")


def _origen_de_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}"


def _ahora_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _leer_respuesta_acotada(resp: Any, limite: int = _MAX_BYTES_RESPUESTA) -> bytes:
    datos = resp.read(limite + 1)
    if len(datos) > limite:
        raise ErrorSyncNube(
            "La respuesta del servidor remoto supera el límite permitido.", codigo=502
        )
    return bytes(datos)


class ClienteSyncNube:
    """Gestiona el enlace opcional con una cuenta web y ejecuta sincronizaciones seguras."""

    def __init__(self, almacen_local: AlmacenDocumentos) -> None:
        self._almacen = almacen_local

    def _leer_config(self) -> dict[str, Any] | None:
        bruto = self._almacen.leer(CLAVE_CONFIG_SYNC)
        if not bruto:
            return None
        try:
            datos = json.loads(bruto)
            return datos if isinstance(datos, dict) else None
        except ValueError:
            return None

    def _guardar_config(self, datos: dict[str, Any]) -> None:
        with self._almacen.bloquear(CLAVE_CONFIG_SYNC):
            self._almacen.escribir(
                CLAVE_CONFIG_SYNC, json.dumps(datos, ensure_ascii=False, indent=2)
            )

    def estado(self) -> dict[str, Any]:
        """Devuelve el estado de conexión sin exponer la cookie de sesión."""
        cfg = self._leer_config()
        if not cfg or not cfg.get("cookie_sesion") or not cfg.get("url_servidor"):
            return {
                "conectado": False,
                "url_servidor": "",
                "correo": "",
                "ultima_sync": None,
                "ultimo_resumen": None,
                "ultimo_error": None,
            }
        return {
            "conectado": True,
            "url_servidor": str(cfg.get("url_servidor") or ""),
            "correo": str(cfg.get("correo") or ""),
            "ultima_sync": cfg.get("ultima_sync"),
            "ultimo_resumen": cfg.get("ultimo_resumen"),
            "ultimo_error": cfg.get("ultimo_error"),
        }

    def conectar(
        self,
        url_servidor: str,
        correo: str,
        contrasena: str,
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """Inicia sesión en la instancia web remota y guarda únicamente la cookie firmada."""
        base = _normalizar_url_servidor(url_servidor)
        correo_limpio = (correo or "").strip()
        if not correo_limpio or not contrasena:
            raise ErrorSyncNube("Introduce tu correo y contraseña.", codigo=422)

        with _LOCK_SYNC:
            jar = http.cookiejar.CookieJar()
            opener = urllib.request.build_opener(
                _SinRedirecciones(),
                urllib.request.HTTPCookieProcessor(jar),
            )
            payload = json.dumps({"correo": correo_limpio, "contrasena": contrasena}).encode(
                "utf-8"
            )
            req = urllib.request.Request(
                f"{base}/api/auth/login",
                data=payload,
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "Origin": _origen_de_url(base),
                    "User-Agent": "ModularLearning-Desktop-Sync",
                },
            )
            try:
                with opener.open(req, timeout=timeout) as resp:
                    cuerpo = json.loads(_leer_respuesta_acotada(resp).decode("utf-8") or "{}")
            except ErrorSyncNube:
                raise
            except urllib.error.HTTPError as exc:
                detalle = _extraer_detalle_http(exc)
                if exc.code == 404:
                    raise ErrorSyncNube(
                        "Esa instancia web no tiene el acceso por cuentas habilitado.",
                        codigo=400,
                    ) from exc
                raise ErrorSyncNube(
                    detalle or f"Error de acceso ({exc.code}).", codigo=exc.code
                ) from exc
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                raise ErrorSyncNube(
                    f"No pude conectar con {base}. Comprueba la URL y tu conexión a internet.",
                    codigo=502,
                ) from exc

            cookie_val = ""
            for c in jar:
                if c.name == NOMBRE_COOKIE_SESION and c.value:
                    cookie_val = c.value
                    break
            if not cookie_val:
                raise ErrorSyncNube(
                    "El servidor respondió pero no devolvió una sesión válida.",
                    codigo=502,
                )

            usuario = cuerpo.get("usuario") if isinstance(cuerpo, dict) else {}
            correo_final = (
                str(usuario.get("correo") or correo_limpio)
                if isinstance(usuario, dict)
                else correo_limpio
            )
            self._guardar_config(
                {
                    "url_servidor": base,
                    "correo": correo_final,
                    "cookie_sesion": cookie_val,
                    "conectada_en": _ahora_iso(),
                    "ultima_sync": None,
                    "ultimo_resumen": None,
                    "ultimo_error": None,
                    "hashes_base": {},
                }
            )
            return self.estado()

    def desconectar(self, timeout: float = 5.0) -> dict[str, Any]:
        """Cierra la sesión remota si es posible y elimina el enlace local."""
        with _LOCK_SYNC:
            cfg = self._leer_config()
            if cfg and cfg.get("url_servidor") and cfg.get("cookie_sesion"):
                base = str(cfg["url_servidor"])
                opener = urllib.request.build_opener(_SinRedirecciones())
                req = urllib.request.Request(
                    f"{base}/api/auth/logout",
                    data=b"{}",
                    method="POST",
                    headers={
                        "Content-Type": "application/json",
                        "Origin": _origen_de_url(base),
                        "Cookie": f"{NOMBRE_COOKIE_SESION}={cfg['cookie_sesion']}",
                    },
                )
                try:
                    opener.open(req, timeout=timeout).close()
                except Exception:
                    pass
            with self._almacen.bloquear(CLAVE_CONFIG_SYNC):
                self._almacen.eliminar(CLAVE_CONFIG_SYNC)
            return self.estado()

    def _peticion_json(
        self,
        base: str,
        cookie: str,
        ruta: str,
        metodo: str = "GET",
        cuerpo: dict[str, Any] | None = None,
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        datos = (
            json.dumps(cuerpo, ensure_ascii=False).encode("utf-8") if cuerpo is not None else None
        )
        headers = {
            "Origin": _origen_de_url(base),
            "Cookie": f"{NOMBRE_COOKIE_SESION}={cookie}",
            "User-Agent": "ModularLearning-Desktop-Sync",
        }
        if datos is not None:
            headers["Content-Type"] = "application/json"
        opener = urllib.request.build_opener(_SinRedirecciones())
        req = urllib.request.Request(f"{base}{ruta}", data=datos, method=metodo, headers=headers)
        try:
            with opener.open(req, timeout=timeout) as resp:
                return json.loads(_leer_respuesta_acotada(resp).decode("utf-8") or "{}")
        except ErrorSyncNube:
            raise
        except urllib.error.HTTPError as exc:
            if exc.code == 401:
                raise ErrorSyncNube(
                    "Tu sesión en la instancia web caducó. Vuelve a conectar tu cuenta.",
                    codigo=401,
                ) from exc
            raise ErrorSyncNube(
                _extraer_detalle_http(exc) or f"Error del servidor remoto ({exc.code}).",
                codigo=exc.code,
            ) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ErrorSyncNube(
                "Sin conexión con la instancia web. Tus datos locales siguen disponibles.",
                codigo=503,
            ) from exc

    def leer_instantanea_local(self) -> dict[str, str]:
        """Lee todos los documentos académicos sincronizables del almacén local."""
        docs: dict[str, str] = {}
        for clave in self._almacen.listar():
            if not es_clave_sincronizable(clave):
                continue
            contenido = self._almacen.leer(clave)
            if contenido is not None:
                docs[clave] = contenido
        return docs

    def _respaldar_claves_locales(self, claves: list[str]) -> str | None:
        if not claves:
            return None
        marca = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        prefijo = f"respaldos/sync_{marca}/"
        guardados = 0
        for clave in claves:
            previo = self._almacen.leer(clave)
            if previo is not None:
                self._almacen.escribir(f"{prefijo}{clave}", previo)
                guardados += 1
        return prefijo if guardados else None

    def _sincronizar_bloqueado(
        self,
        modo: ModoSincronizacion,
        timeout: float,
    ) -> dict[str, Any]:
        cfg = self._leer_config()
        if not cfg or not cfg.get("url_servidor") or not cfg.get("cookie_sesion"):
            raise ErrorSyncNube("No hay ninguna cuenta web conectada.", codigo=400)

        base = str(cfg["url_servidor"])
        cookie = str(cfg["cookie_sesion"])
        hashes_base = cfg.get("hashes_base")
        if not isinstance(hashes_base, dict):
            hashes_base = {}

        try:
            remoto_resp = self._peticion_json(
                base, cookie, "/api/sync/exportar", metodo="GET", timeout=timeout
            )
            remoto_docs = remoto_resp.get("documentos")
            if not isinstance(remoto_docs, dict) or not all(
                isinstance(k, str) and isinstance(v, str) for k, v in remoto_docs.items()
            ):
                raise ErrorSyncNube("Respuesta inválida del servidor al exportar.", codigo=502)

            local_docs = self.leer_instantanea_local()
            plan = planificar_sincronizacion(
                local_docs, remoto_docs, modo=modo, hashes_base=hashes_base
            )

            claves_a_sobrescribir = [k for k in plan.escribir_local if k in local_docs]
            respaldo = self._respaldar_claves_locales(claves_a_sobrescribir)

            for clave, contenido in plan.escribir_local.items():
                with self._almacen.bloquear(clave):
                    self._almacen.escribir(clave, contenido)

            if plan.subir_remoto:
                self._peticion_json(
                    base,
                    cookie,
                    "/api/sync/importar",
                    metodo="POST",
                    cuerpo={
                        "documentos": plan.subir_remoto,
                        "modo": "reemplazar" if modo == "subir" else "fusionar",
                    },
                    timeout=timeout,
                )

            # Actualiza hashes base con el estado final sincronizado para fusión a 3 bandas
            final_docs = self.leer_instantanea_local()
            nuevos_hashes = {k: hash_documento(v) for k, v in final_docs.items()}

            resumen = {
                "modo": modo,
                "subidos": len(plan.subir_remoto),
                "descargados": len(plan.escribir_local),
                "sin_cambios": plan.sin_cambios,
                "respaldo_local": respaldo,
            }
            if self._leer_config() is not None:
                cfg["ultima_sync"] = _ahora_iso()
                cfg["ultimo_resumen"] = resumen
                cfg["ultimo_error"] = None
                cfg["hashes_base"] = nuevos_hashes
                self._guardar_config(cfg)
            return {"ok": True, **resumen, "estado": self.estado()}
        except ErrorSyncNube as exc:
            if self._leer_config() is not None:
                cfg["ultimo_error"] = str(exc)
                self._guardar_config(cfg)
            raise

    def sincronizar(
        self,
        modo: ModoSincronizacion = "fusionar",
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """Ejecuta sincronización bidireccional (fusionar), subida o descarga."""
        with _LOCK_SYNC:
            return self._sincronizar_bloqueado(modo=modo, timeout=timeout)

    def sincronizar_silencioso(self, timeout: float = 5.0) -> bool:
        """Sincroniza en modo fusión sin lanzar excepciones ni solaparse (abrir/cerrar Desktop)."""
        if not _LOCK_SYNC.acquire(blocking=False):
            return False
        try:
            cfg = self._leer_config()
            if not cfg or not cfg.get("cookie_sesion") or not cfg.get("url_servidor"):
                return False
            self._sincronizar_bloqueado(modo="fusionar", timeout=timeout)
            return True
        except Exception:
            return False
        finally:
            _LOCK_SYNC.release()


def _extraer_detalle_http(exc: urllib.error.HTTPError) -> str:
    try:
        datos = json.loads(_leer_respuesta_acotada(exc, limite=16384).decode("utf-8") or "{}")
        if isinstance(datos, dict) and datos.get("detail"):
            return str(datos["detail"])
    except Exception:
        pass
    return ""


__all__ = ["CLAVE_CONFIG_SYNC", "ClienteSyncNube", "ErrorSyncNube"]
