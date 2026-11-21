"""Manejador central de errores del dominio: cada familia tiene su código HTTP."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from modular_learning.apps.api.errores import (
    error_cliente,
    error_interno,
    estado_error_dominio,
    registrar_manejadores,
)
from modular_learning.core.domain.errores import (
    Conflicto,
    DatoInvalido,
    ErrorDominio,
    NoEncontrado,
    NoPermitido,
)
from modular_learning.core.domain.materias import (
    MateriaDuplicada,
    MateriaNoEncontrada,
    NombreMateriaInvalido,
)
from modular_learning.core.domain.usuarios import (
    DemasiadosIntentos,
    RegistroNoDisponible,
    UsuarioDuplicado,
    UsuarioInvalido,
    UsuarioNoEncontrado,
)

CASOS = [
    (NombreMateriaInvalido("x"), 422),
    (UsuarioInvalido("x"), 422),
    (MateriaDuplicada("x"), 409),
    (UsuarioDuplicado("x"), 409),
    (MateriaNoEncontrada("x"), 404),
    (UsuarioNoEncontrado("x"), 404),
    (RegistroNoDisponible("x"), 403),
    (DemasiadosIntentos(30), 429),
    (ErrorDominio("otro"), 400),
]


@pytest.mark.parametrize(("error", "estado"), CASOS)
def test_estado_por_familia(error, estado):
    assert estado_error_dominio(error) == estado


def test_lo_que_no_es_del_dominio_no_tiene_estado():
    assert estado_error_dominio(ValueError("x")) is None
    assert error_cliente(ValueError("x")).status_code == 400


def test_siguen_siendo_value_error_o_lookup_error():
    # El código que ya capturaba ValueError/LookupError sigue funcionando
    assert isinstance(DatoInvalido("x"), ValueError)
    assert isinstance(Conflicto("x"), ValueError)
    assert isinstance(NoEncontrado("x"), LookupError)
    assert not isinstance(NoPermitido("x"), ValueError)


def _app() -> TestClient:
    app = FastAPI()
    registrar_manejadores(app)

    @app.get("/lanza/{cual}")
    def lanza(cual: int):
        raise CASOS[cual][0]

    @app.get("/generico")
    def generico():
        try:
            raise MateriaNoEncontrada("No existe /srv/app/datos/redes.json")
        except Exception as e:  # un router con `except Exception` no la convierte en 500
            raise error_interno(e) from e

    return TestClient(app)


@pytest.mark.parametrize("indice", range(len(CASOS)))
def test_sin_capturar_llega_con_su_codigo(indice):
    r = _app().get(f"/lanza/{indice}")
    assert r.status_code == CASOS[indice][1]
    assert r.json() == {"detail": str(CASOS[indice][0])}


def test_espera_lleva_retry_after():
    r = _app().get("/lanza/7")  # DemasiadosIntentos(30)
    assert r.status_code == 429 and r.headers["Retry-After"] == "30"


def test_error_interno_respeta_el_dominio_y_oculta_rutas():
    r = _app().get("/generico")
    assert r.status_code == 404
    assert "/srv" not in r.json()["detail"]
