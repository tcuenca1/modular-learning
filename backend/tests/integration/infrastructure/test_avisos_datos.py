"""Avisos de datos dañados (QA-11 de la ronda 3): la copia se guarda al leer y la web avisa."""

from __future__ import annotations

from modular_learning.infrastructure.persistence.almacen import (
    PREFIJO_RESPALDOS,
    AlmacenArchivos,
    AlmacenPorCuenta,
    DocumentoJson,
)
from modular_learning.infrastructure.persistence.json_repositorios import JsonCronogramaRepo
from modular_learning.infrastructure.persistence.respaldos import (
    avisos_de_datos,
    marcar_avisos_vistos,
    nombre_legible,
)

ROTO = '{"clases": [{"tema": "Redes", '


def test_leer_un_documento_danado_ya_guarda_la_copia_una_sola_vez(tmp_path):
    almacen = AlmacenArchivos(tmp_path)
    almacen.escribir("repaso/tarjetas.json", ROTO)
    doc = DocumentoJson("repaso/tarjetas.json", almacen=almacen)
    assert doc.leer([]) == []
    assert doc.leer([]) == []
    copias = almacen.listar(PREFIJO_RESPALDOS)
    assert len(copias) == 1 and almacen.leer(copias[0]) == ROTO
    doc.escribir([{"id": "nueva"}])  # escribir encima no duplica la copia del mismo contenido
    assert almacen.listar(PREFIJO_RESPALDOS) == copias


def test_un_cronograma_danado_tambien_se_respalda_al_leerlo(tmp_path):
    almacen = AlmacenArchivos(tmp_path)
    almacen.escribir("schedules/REDES_Y_COMUNICACIONES_cronograma.json", ROTO)
    assert JsonCronogramaRepo(almacen=almacen).obtener_cronograma("Redes y Comunicaciones") is None
    [aviso] = avisos_de_datos(almacen)
    assert aviso["nombre"] == "Cronograma de Redes Y Comunicaciones"
    assert aviso["documento"] == "schedules/REDES_Y_COMUNICACIONES_cronograma.json"


def test_marcar_vistos_los_oculta_y_conserva_la_copia(tmp_path):
    almacen = AlmacenArchivos(tmp_path)
    for clave in ("repaso/tarjetas.json", "config/materias.json"):
        almacen.escribir(clave, ROTO)
        DocumentoJson(clave, almacen=almacen).leer(None)
    avisos = avisos_de_datos(almacen)
    assert {a["nombre"] for a in avisos} == {"Tarjetas de repaso", "Lista de asignaturas"}
    assert marcar_avisos_vistos(almacen, [avisos[0]["respaldo"], "respaldos/no-existe.bak"]) == 1
    assert [a["respaldo"] for a in avisos_de_datos(almacen)] == [avisos[1]["respaldo"]]
    assert len(almacen.listar(PREFIJO_RESPALDOS)) == 2  # las copias siguen ahí


def test_cada_cuenta_ve_solo_sus_avisos(tmp_path):
    base = AlmacenArchivos(tmp_path)
    ana, luis = AlmacenPorCuenta(base, "ana"), AlmacenPorCuenta(base, "luis")
    ana.escribir("repaso/tarjetas.json", ROTO)
    DocumentoJson("repaso/tarjetas.json", almacen=ana).leer([])
    assert len(avisos_de_datos(ana)) == 1
    assert avisos_de_datos(luis) == []


def test_nombres_legibles():
    assert nombre_legible("plugins/web_memoria.json") == "Memoria del plugin Web"
    assert nombre_legible("guias/guias.json") == "Guías offline"
    assert nombre_legible("otra/cosa.json") == "otra/cosa.json"


def test_api_de_avisos(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from modular_learning import bootstrap
    from modular_learning.apps.api.main import create_app

    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("ML_REQUIERE_ACCESO", raising=False)
    AlmacenArchivos(tmp_path).escribir("repaso/tarjetas.json", ROTO)
    cliente = TestClient(create_app(bootstrap.build_container()))
    assert cliente.get("/api/repaso/resumen").status_code == 200  # lo lee: se respalda
    avisos = cliente.get("/api/config/avisos-datos").json()["avisos"]
    assert [a["nombre"] for a in avisos] == ["Tarjetas de repaso"]
    r = cliente.post("/api/config/avisos-datos/vistos", json={"respaldos": [avisos[0]["respaldo"]]})
    assert r.json() == {"avisos": []}
    assert cliente.get("/api/config/avisos-datos").json() == {"avisos": []}
