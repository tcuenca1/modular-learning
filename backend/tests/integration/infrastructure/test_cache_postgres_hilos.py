"""
La instantánea en memoria de AlmacenPostgres no se rompe si un hilo escribe mientras otro lista.

Antes, `escribir` mutaba el diccionario compartido sin candado y `listar` podía fallar con
«dictionary changed size during iteration». Se usa un pool simulado: no hace falta Postgres.
"""

from __future__ import annotations

import threading
from contextlib import contextmanager

from modular_learning.infrastructure.persistence.almacen import AlmacenPostgres


class _Cursor:
    rowcount = 1

    def fetchall(self):
        return [(f"base/{i}.json", "{}") for i in range(500)]


class _Conexion:
    def execute(self, *_args, **_kwargs):
        return _Cursor()


class _Pool:
    @contextmanager
    def connection(self):
        yield _Conexion()


def test_escribir_mientras_otro_hilo_lista():
    almacen = AlmacenPostgres("postgresql://simulado", pool=_Pool(), segundos_cache=3600)
    errores: list[BaseException] = []
    parar = threading.Event()

    def listar() -> None:
        try:
            while not parar.is_set():
                almacen.listar("")
                almacen.listar("nuevas/")
        except BaseException as e:
            errores.append(e)

    def escribir() -> None:
        for i in range(3000):
            almacen.escribir(f"nuevas/{i}.json", "{}")
            if i % 3 == 0:
                almacen.eliminar(f"nuevas/{i}.json")
        parar.set()

    lectores = [threading.Thread(target=listar) for _ in range(3)]
    escritor = threading.Thread(target=escribir)
    for h in [*lectores, escritor]:
        h.start()
    for h in [escritor, *lectores]:
        h.join()

    assert errores == []
    assert len(almacen.listar("nuevas/")) == 3000 - len(range(0, 3000, 3))
    assert almacen.leer("nuevas/1.json") == "{}"
