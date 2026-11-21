"""Almacén de documentos de texto donde los repositorios guardan su JSON.

Los repositorios serializan igual que siempre y solo delegan dónde vive cada documento:

- `AlmacenArchivos`: archivos bajo la carpeta de datos (ML_DATA_DIR). Es el modo local.
- `AlmacenPostgres`: una tabla `documentos` en Postgres (DATABASE_URL). Es el modo en la nube,
  donde el disco del servidor no persiste entre reinicios.

Las claves son rutas relativas con `/`, las mismas que en disco: `schedules/X_cronograma.json`,
`config/materias.txt`, `repaso/tarjetas.json`…
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
import time
import uuid
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path
from typing import Any

from modular_learning import settings

TABLA = "documentos"

# Copias de documentos JSON corruptos, guardadas antes de sobrescribirlos (por cuenta, con login)
PREFIJO_RESPALDOS = "respaldos/"

logger = logging.getLogger("modular_learning.almacen")

# Un candado reentrante por documento, compartido por todas las instancias del proceso
_CANDADOS: dict[str, threading.RLock] = {}
_GUARDA_CANDADOS = threading.Lock()
_REINTENTOS_REEMPLAZO = 8


class ClaveInvalida(ValueError):
    """La clave no es una ruta relativa limpia (`..`, segmentos vacíos, absoluta, `\\`…)."""


def _segmentos_validos(segmentos: list[str]) -> bool:
    # «:» tampoco: en Windows `a/C:x` se uniría como la unidad `C:` (fuera de la carpeta de datos)
    return all(s and s not in (".", "..") and "\x00" not in s and ":" not in s for s in segmentos)


def validar_clave(clave: str) -> str:
    """
    Devuelve la clave si es una ruta relativa limpia con `/`; si no, lanza ClaveInvalida.

    Hoy todas las claves salen de slugs validados, pero el almacén se defiende por su cuenta:
    una clave con `..` o absoluta podría leer fuera de la carpeta de datos o, con login, los
    datos de otra cuenta.
    """
    if (
        not clave
        or clave.startswith("/")
        or "\\" in clave
        or (len(clave) >= 2 and clave[1] == ":")  # unidad de Windows (C:...)
        or not _segmentos_validos(clave.split("/"))
    ):
        raise ClaveInvalida(f"Clave de documento no válida: {clave!r}")
    return clave


def validar_prefijo(prefijo: str) -> str:
    """Como `validar_clave`, pero admite el prefijo vacío y una `/` final (`schedules/`)."""
    if prefijo:
        validar_clave(prefijo.removesuffix("/"))
    return prefijo


class AlmacenDocumentos(ABC):
    """Documentos de texto identificados por una clave con forma de ruta relativa."""

    @abstractmethod
    def leer(self, clave: str) -> str | None:
        """Contenido del documento, o None si no existe."""

    @abstractmethod
    def escribir(self, clave: str, contenido: str) -> None:
        """Crea o reemplaza el documento."""

    @abstractmethod
    def listar(self, prefijo: str = "") -> list[str]:
        """Claves que empiezan por `prefijo`, ordenadas."""

    @abstractmethod
    def eliminar(self, clave: str) -> bool:
        """Borra el documento; retorna False si no existía."""

    def _identidad_candado(self, clave: str) -> str:
        """Texto que identifica el documento aunque haya varias instancias del almacén."""
        return f"{id(self)}:{clave}"

    def bloquear(self, clave: str) -> AbstractContextManager[Any]:
        """
        Candado del documento para serializar un ciclo leer-modificar-escribir dentro del
        proceso. Es reentrante: un método que ya lo tiene puede llamar a otro que lo pida.
        """
        identidad = self._identidad_candado(clave)
        with _GUARDA_CANDADOS:
            return _CANDADOS.setdefault(identidad, threading.RLock())


class AlmacenArchivos(AlmacenDocumentos):
    """Documentos como archivos bajo `raiz` (por defecto, la carpeta de datos actual)."""

    def __init__(self, raiz: str | Path | None = None):
        self._raiz = Path(raiz) if raiz is not None else None

    @property
    def raiz(self) -> Path:
        # Se resuelve en cada uso para respetar cambios de ML_DATA_DIR (tests, CLI)
        return self._raiz if self._raiz is not None else settings.ruta_data()

    def _ruta(self, clave: str) -> str:
        return os.path.join(self.raiz, *validar_clave(clave).split("/"))

    def _identidad_candado(self, clave: str) -> str:
        return os.path.normcase(os.path.abspath(self._ruta(clave)))

    def leer(self, clave: str) -> str | None:
        ruta = self._ruta(clave)
        if not os.path.exists(ruta):
            return None
        try:
            with open(ruta, encoding="utf-8") as f:
                return f.read()
        except OSError:
            return None

    def escribir(self, clave: str, contenido: str) -> None:
        ruta = self._ruta(clave)
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        # Nombre temporal único: dos escrituras a la vez no se pisan el archivo intermedio
        temporal = f"{ruta}.{uuid.uuid4().hex}.tmp"
        try:
            with open(temporal, "w", encoding="utf-8") as f:
                f.write(contenido)
            for intento in range(_REINTENTOS_REEMPLAZO):
                try:
                    os.replace(temporal, ruta)
                    return
                except PermissionError:  # Windows: otro proceso tiene el destino abierto
                    if intento == _REINTENTOS_REEMPLAZO - 1:
                        raise
                    time.sleep(0.02 * (intento + 1))
        finally:
            if os.path.exists(temporal):
                os.remove(temporal)

    def listar(self, prefijo: str = "") -> list[str]:
        """Claves que empiezan por `prefijo`, también en subcarpetas (igual que en Postgres)."""
        validar_prefijo(prefijo)
        carpeta = prefijo.rpartition("/")[0]
        base = os.path.join(self.raiz, *carpeta.split("/")) if carpeta else str(self.raiz)
        if not os.path.isdir(base):
            return []
        claves = []
        for raiz, _, nombres in os.walk(base):
            for nombre in nombres:
                if nombre.endswith(".tmp"):
                    continue
                relativa = os.path.relpath(os.path.join(raiz, nombre), self.raiz)
                clave = relativa.replace(os.sep, "/")
                if clave.startswith(prefijo):
                    claves.append(clave)
        return sorted(claves)

    def eliminar(self, clave: str) -> bool:
        ruta = self._ruta(clave)
        if not os.path.isfile(ruta):
            return False
        os.remove(ruta)
        return True


class AlmacenPostgres(AlmacenDocumentos):
    """
    Documentos en la tabla `documentos` de Postgres, con un pool de conexiones y una instantánea
    en memoria de toda la tabla.

    Cada consulta a la base remota (Neon) cuesta un viaje de red, así que se carga la tabla
    entera en una sola consulta y las lecturas y listados se sirven de memoria. Las escrituras
    actualizan la base y la instantánea. La instantánea caduca a los `segundos_cache`
    (ML_CACHE_SEGUNDOS, 30 por defecto) para ver cambios hechos por otro proceso, como el script
    `deploy/subir_datos.py`. Pensado para un único proceso del servidor y pocos datos.
    """

    def __init__(self, url: str, pool: Any | None = None, segundos_cache: float | None = None):
        if pool is None:
            from psycopg_pool import ConnectionPool

            # check_connection descarta conexiones que el servidor cerró (Neon suspende la base
            # de datos tras unos minutos sin uso)
            pool = ConnectionPool(
                url,
                min_size=1,
                max_size=4,
                check=ConnectionPool.check_connection,
                open=True,
            )
        self._pool = pool
        self._segundos_cache = (
            segundos_cache
            if segundos_cache is not None
            else float(os.getenv("ML_CACHE_SEGUNDOS", "30"))
        )
        self._instantanea: dict[str, str] | None = None
        self._cargada_en = 0.0
        self._candado_carga = threading.Lock()
        with self._pool.connection() as conn:
            conn.execute(
                f"CREATE TABLE IF NOT EXISTS {TABLA} ("
                "clave text PRIMARY KEY, "
                "contenido text NOT NULL, "
                "actualizado timestamptz NOT NULL DEFAULT now())"
            )

    def _vigente(self) -> dict[str, str]:
        """Instantánea de la tabla; se vuelve a cargar (una consulta) si no existe o caducó."""
        instantanea = self._instantanea
        if instantanea is not None and time.monotonic() - self._cargada_en < self._segundos_cache:
            return instantanea
        with self._candado_carga:
            instantanea = self._instantanea
            if instantanea is None or time.monotonic() - self._cargada_en >= self._segundos_cache:
                with self._pool.connection() as conn:
                    filas = conn.execute(f"SELECT clave, contenido FROM {TABLA}").fetchall()
                instantanea = {clave: contenido for clave, contenido in filas}
                self._instantanea = instantanea
                self._cargada_en = time.monotonic()
            return instantanea

    def _aplicar(self, cambio: Callable[[dict[str, str]], Any]) -> None:
        """
        Refleja una escritura en la instantánea sin mutar la que otro hilo puede estar leyendo:
        se copia, se cambia la copia y se reemplaza de una vez (bajo el candado de carga).
        """
        self._vigente()
        with self._candado_carga:
            actual = self._instantanea
            if actual is None:  # alguien vació la caché: la próxima lectura recarga la tabla
                return
            nueva = dict(actual)
            cambio(nueva)
            self._instantanea = nueva

    def precalentar(self) -> None:
        """Carga la instantánea (y de paso despierta la base de datos) antes de la primera petición."""
        self._vigente()

    def leer(self, clave: str) -> str | None:
        return self._vigente().get(validar_clave(clave))

    def escribir(self, clave: str, contenido: str) -> None:
        validar_clave(clave)
        with self._pool.connection() as conn:
            conn.execute(
                f"INSERT INTO {TABLA} (clave, contenido) VALUES (%s, %s) "
                "ON CONFLICT (clave) DO UPDATE "
                "SET contenido = EXCLUDED.contenido, actualizado = now()",
                (clave, contenido),
            )
        self._aplicar(lambda datos: datos.__setitem__(clave, contenido))

    def listar(self, prefijo: str = "") -> list[str]:
        validar_prefijo(prefijo)
        return sorted(c for c in self._vigente() if c.startswith(prefijo))

    def eliminar(self, clave: str) -> bool:
        validar_clave(clave)
        with self._pool.connection() as conn:
            cursor = conn.execute(f"DELETE FROM {TABLA} WHERE clave = %s", (clave,))
        self._aplicar(lambda datos: datos.pop(clave, None))
        return cursor.rowcount > 0

    def vaciar_cache(self) -> None:
        """Invalida la instantánea: la próxima lectura vuelve a consultar la base."""
        self._instantanea = None


_CANDADO_CONSTRUCCION = threading.Lock()


@lru_cache(maxsize=4)
def _construir_almacen_postgres(url: str) -> AlmacenPostgres:
    return AlmacenPostgres(url)


def _almacen_postgres(url: str) -> AlmacenPostgres:
    """Una sola instancia por URL aunque dos hilos la pidan a la vez (el arranque y el precalentado)."""
    with _CANDADO_CONSTRUCCION:
        return _construir_almacen_postgres(url)


def almacen_global() -> AlmacenDocumentos:
    """Postgres si hay DATABASE_URL (despliegue en la nube); si no, archivos en ML_DATA_DIR."""
    url = os.getenv("DATABASE_URL", "").strip()
    return _almacen_postgres(url) if url else AlmacenArchivos()


# ---------------------------------------------------------------------------- cuentas
_cuenta_activa: ContextVar[str | None] = ContextVar("cuenta_activa", default=None)


def cuentas_activas() -> bool:
    """True en el despliegue con login (ML_REQUIERE_ACCESO): cada cuenta ve solo sus datos."""
    return os.getenv("ML_REQUIERE_ACCESO", "").strip().lower() in ("1", "true", "si", "sí")


def cuenta_actual() -> str | None:
    """Id de la cuenta de la petición en curso (None fuera de una petición o sin login)."""
    return _cuenta_activa.get()


@contextmanager
def en_cuenta(cuenta_id: str | None) -> Iterator[None]:
    """Ejecuta el bloque con esa cuenta activa (la fija el middleware en cada petición)."""
    token = _cuenta_activa.set(cuenta_id)
    try:
        yield
    finally:
        _cuenta_activa.reset(token)


class AlmacenPorCuenta(AlmacenDocumentos):
    """Vista de un almacén que antepone `cuentas/<id>/` a cada clave: datos aislados por cuenta."""

    def __init__(self, base: AlmacenDocumentos, cuenta_id: str):
        if not cuenta_id or not cuenta_id.isalnum():
            raise ValueError("Identificador de cuenta no válido.")
        self._base = base
        self.prefijo = f"cuentas/{cuenta_id}/"

    def leer(self, clave: str) -> str | None:
        return self._base.leer(self.prefijo + validar_clave(clave))

    def escribir(self, clave: str, contenido: str) -> None:
        self._base.escribir(self.prefijo + validar_clave(clave), contenido)

    def listar(self, prefijo: str = "") -> list[str]:
        validar_prefijo(prefijo)
        return [c[len(self.prefijo) :] for c in self._base.listar(self.prefijo + prefijo)]

    def eliminar(self, clave: str) -> bool:
        return self._base.eliminar(self.prefijo + validar_clave(clave))

    def bloquear(self, clave: str) -> AbstractContextManager[Any]:
        return self._base.bloquear(self.prefijo + validar_clave(clave))


def almacen_por_defecto() -> AlmacenDocumentos:
    """
    El almacén de los repositorios de datos. Con login activo es el de la cuenta de la petición;
    si no hay cuenta (código fuera de una petición) falla en lugar de mezclar datos de todos.
    """
    base = almacen_global()
    if not cuentas_activas():
        return base
    cuenta = cuenta_actual()
    if cuenta is None:
        raise PermissionError("No hay una cuenta activa: inicia sesión para acceder a los datos.")
    return AlmacenPorCuenta(base, cuenta)


def almacen_en(ruta: str | None) -> tuple[AlmacenDocumentos, str] | None:
    """Para los repositorios que aceptan una ruta de archivo explícita (tests y CLI)."""
    if not ruta:
        return None
    return AlmacenArchivos(os.path.dirname(ruta)), os.path.basename(ruta)


def _es_json(texto: str) -> bool:
    try:
        json.loads(texto)
    except json.JSONDecodeError:
        return False
    return True


def respaldar_corrupto(almacen: AlmacenDocumentos, clave: str, texto: str) -> str | None:
    """
    Copia un documento que no es JSON válido a `respaldos/<clave>.<fecha>-<huella>.bak`, una sola
    vez por contenido (la huella es un hash del texto): leerlo varias veces no llena el almacén.
    Retorna la clave de la copia (nueva o la que ya existía); None si no se pudo guardar.
    """
    huella = hashlib.sha256(texto.encode("utf-8")).hexdigest()[:10]
    prefijo = f"{PREFIJO_RESPALDOS}{clave}."
    try:
        existente = next((c for c in almacen.listar(prefijo) if c.endswith(f"-{huella}.bak")), None)
        if existente is not None:
            return existente
        respaldo = f"{prefijo}{time.strftime('%Y%m%d-%H%M%S')}-{huella}.bak"
        almacen.escribir(respaldo, texto)
    except Exception as e:  # no poder respaldar no debe tumbar la lectura ni la escritura
        logger.error("No se pudo guardar la copia de %s: %s", clave, e)
        return None
    logger.warning("%s no era JSON válido; copia guardada en %s", clave, respaldo)
    return respaldo


def escribir_json(almacen: AlmacenDocumentos, clave: str, datos: Any, sangria: int = 2) -> None:
    """
    Escribe `datos` como JSON. Si lo guardado no es JSON válido, antes lo copia a `respaldos/`
    (ver `respaldar_corrupto`): el original no se pierde aunque nadie pudiera leerlo.
    """
    with almacen.bloquear(clave):
        try:
            actual = almacen.leer(clave)
        except UnicodeDecodeError:
            # No es texto UTF-8: no se puede copiar como texto, pero no debe impedir guardar
            logger.warning("%s no es texto UTF-8; se sobrescribe sin copia", clave)
            actual = None
        if actual is not None and actual.strip() and not _es_json(actual):
            respaldar_corrupto(almacen, clave, actual)
        almacen.escribir(clave, json.dumps(datos, indent=sangria, ensure_ascii=False))


class DocumentoJson:
    """Un documento JSON del almacén: el que usa por defecto o el de una ruta explícita."""

    def __init__(
        self,
        clave: str,
        ruta_archivo: str | None = None,
        almacen: AlmacenDocumentos | None = None,
    ):
        explicito = almacen_en(ruta_archivo)
        self._almacen, self.clave = explicito if explicito else (almacen, clave)

    @property
    def almacen(self) -> AlmacenDocumentos:
        return self._almacen or almacen_por_defecto()

    def bloqueo(self) -> AbstractContextManager[Any]:
        """Candado del documento para un ciclo leer-modificar-escribir (reentrante)."""
        return self.almacen.bloquear(self.clave)

    def leer(self, defecto: Any) -> Any:
        texto = self.almacen.leer(self.clave)
        if texto is None:
            return defecto
        try:
            return json.loads(texto)
        except json.JSONDecodeError as e:
            # Se sigue con el valor por defecto, pero ya se guarda la copia: así la web puede
            # avisar aunque nadie llegue a escribir encima
            logger.warning("%s no es JSON válido (%s); se usa el valor por defecto", self.clave, e)
            if texto.strip():
                respaldar_corrupto(self.almacen, self.clave, texto)
            return defecto

    def escribir(self, datos: Any, sangria: int = 2) -> None:
        escribir_json(self.almacen, self.clave, datos, sangria)


__all__ = [
    "PREFIJO_RESPALDOS",
    "AlmacenArchivos",
    "AlmacenDocumentos",
    "AlmacenPorCuenta",
    "AlmacenPostgres",
    "ClaveInvalida",
    "DocumentoJson",
    "almacen_en",
    "almacen_global",
    "almacen_por_defecto",
    "cuenta_actual",
    "cuentas_activas",
    "en_cuenta",
    "escribir_json",
    "respaldar_corrupto",
    "validar_clave",
    "validar_prefijo",
]
