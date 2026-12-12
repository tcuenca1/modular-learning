"""Tests unitarios para las reglas puras de sincronización Web <-> Desktop."""

from __future__ import annotations

import json

import pytest

from modular_learning.core.domain.sincronizacion import (
    es_clave_sincronizable,
    fusionar_materias_json,
    planificar_sincronizacion,
)


@pytest.mark.parametrize(
    "clave",
    [
        "config/materias.json",
        "schedules/redes_cronograma.json",
        "repaso/tarjetas.json",
        "guias/guia_1.json",
        "materiales/registro.json",
        "notas/redes/clase1.md",
    ],
)
def test_claves_academicas_permitidas(clave):
    assert es_clave_sincronizable(clave) is True


@pytest.mark.parametrize(
    "clave",
    [
        "",
        ".env",
        "config/ajustes.json",
        "config/sync_cuenta.json",
        "cuentas/u1/config/materias.json",
        "actividad/2026-12.json",
        "respaldos/copia.json",
        "../schedules/x.json",
        "schedules/../../secreto",
        "/schedules/x.json",
        "schedules\\x.json",
        "C:/schedules/x.json",
    ],
)
def test_claves_sensibles_o_invalidas_son_rechazadas(clave):
    assert es_clave_sincronizable(clave) is False


def test_fusionar_materias_json_conserva_asignaturas_de_ambos_lados():
    local = json.dumps([{"slug": "redes", "nombre": "Redes", "carpeta": "Sem 5"}])
    remoto = json.dumps(
        [
            {"slug": "redes", "nombre": "Redes de Datos", "carpeta": "Sem 5"},
            {"slug": "bd", "nombre": "Bases de Datos", "carpeta": ""},
        ]
    )
    resultado = json.loads(fusionar_materias_json(local, remoto))
    assert [m["slug"] for m in resultado] == ["redes", "bd"]
    assert resultado[0]["nombre"] == "Redes de Datos"


def test_planificar_sincronizacion_fusionar_subir_y_descargar():
    local = {
        "schedules/a.json": "local-a",
        "schedules/comun.json": "igual",
        "config/ajustes.json": "secreto-local",
    }
    remoto = {
        "schedules/b.json": "remoto-b",
        "schedules/comun.json": "igual",
    }

    plan_fusion = planificar_sincronizacion(local, remoto, modo="fusionar")
    assert plan_fusion.subir_remoto == {"schedules/a.json": "local-a"}
    assert plan_fusion.escribir_local == {"schedules/b.json": "remoto-b"}
    assert plan_fusion.sin_cambios == 1

    plan_subir = planificar_sincronizacion(local, remoto, modo="subir")
    assert plan_subir.escribir_local == {}
    assert plan_subir.subir_remoto == {"schedules/a.json": "local-a"}

    plan_descargar = planificar_sincronizacion(local, remoto, modo="descargar")
    assert plan_descargar.subir_remoto == {}
    assert plan_descargar.escribir_local == {"schedules/b.json": "remoto-b"}


def test_fusion_tres_bandas_sube_avance_local_sin_sobrescribirlo_con_remoto_viejo():
    from modular_learning.core.domain.sincronizacion import hash_documento

    base_v1 = '{"clases": [{"estado": "pendiente"}]}'
    local_v2 = '{"clases": [{"estado": "completado"}]}'
    hashes_base = {"schedules/redes_cronograma.json": hash_documento(base_v1)}

    plan = planificar_sincronizacion(
        local={"schedules/redes_cronograma.json": local_v2},
        remoto={"schedules/redes_cronograma.json": base_v1},
        modo="fusionar",
        hashes_base=hashes_base,
    )
    assert plan.escribir_local == {}
    assert plan.subir_remoto == {"schedules/redes_cronograma.json": local_v2}


def test_fusionar_materias_permite_limpiar_carpeta_y_protege_json_corrupto():
    local = json.dumps([{"slug": "redes", "nombre": "Redes", "carpeta": "Sem 5"}])
    remoto_sin_carpeta = json.dumps([{"slug": "redes", "nombre": "Redes", "carpeta": ""}])
    fusion = json.loads(fusionar_materias_json(local, remoto_sin_carpeta))
    assert fusion[0]["carpeta"] == ""

    # Si el remoto está corrupto, conserva el catálogo local válido
    protegido = json.loads(fusionar_materias_json(local, "{json roto"))
    assert protegido[0]["slug"] == "redes"


def test_rechaza_caracteres_windows_y_claves_muy_largas():
    assert es_clave_sincronizable("notas/clase<1>.md") is False
    assert es_clave_sincronizable("notas/" + "a" * 240 + ".md") is False
