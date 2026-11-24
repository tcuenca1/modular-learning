"""Tests de persistencia y lectura de notas Markdown en AlmacenDocumentos y la API."""

from __future__ import annotations

import os

from fastapi.testclient import TestClient

from modular_learning import bootstrap
from modular_learning.apps.api.main import create_app
from modular_learning.infrastructure.obsidian.boveda_obsidian import BovedaObsidianAdapter
from modular_learning.infrastructure.persistence.almacen import AlmacenArchivos


def test_boveda_persiste_material_y_tutoria_en_almacen_y_sobrevive_al_disco(tmp_path):
    almacen = AlmacenArchivos(str(tmp_path / "datos"))
    boveda_dir = str(tmp_path / "obsidian")
    boveda = BovedaObsidianAdapter(ruta_boveda_defecto=boveda_dir, almacen=lambda: almacen)

    ruta_mat = boveda.guardar_nota("Redes", "Material", "Semana 9", "# Subredes\nContenido clave")
    assert boveda.guardar_resumen("Redes", "Enrutamiento OSPF", "## Resumen\nCoste y áreas")

    # Simula disco efímero de Render: aunque el archivo en disco desaparezca, sigue en el almacén
    os.remove(ruta_mat)

    todas = boveda.listar_notas(materia="Redes")
    assert len(todas) == 2
    assert {n["tipo"] for n in todas} == {"material", "tutoria"}
    assert all("ruta" not in n for n in todas)

    solo_tutoria = boveda.listar_notas(materia="redes", tipo="tutoria")
    assert len(solo_tutoria) == 1
    assert solo_tutoria[0]["titulo"] == "Enrutamiento OSPF"

    leida_mat = boveda.leer_nota(ruta=ruta_mat)
    assert leida_mat is not None
    assert "Contenido clave" in leida_mat["contenido"]

    leida_tut = boveda.leer_nota(nota_id=solo_tutoria[0]["id"])
    assert leida_tut is not None
    assert "Coste y áreas" in leida_tut["contenido"]

    # Al eliminar la nota también desaparece del almacén
    assert boveda.eliminar_nota(ruta_mat) is True
    assert boveda.leer_nota(ruta=ruta_mat) is None
    assert len(boveda.listar_notas(materia="Redes")) == 1


def test_endpoints_notas_listan_y_leen_contenido_markdown(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("RUTA_OBSIDIAN", str(tmp_path / "vault"))
    monkeypatch.delenv("ML_REQUIERE_ACCESO", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    contenedor = bootstrap.build_container()
    contenedor.boveda_port.guardar_nota("Web", "Material", "Tema 1", "# HTML\nSemántica")
    contenedor.boveda_port.guardar_resumen("Web", "Flexbox", "Uso de ejes")

    with TestClient(create_app(contenedor)) as c:
        res_lista = c.get("/api/material/notas", params={"materia": "Web"})
        assert res_lista.status_code == 200
        notas = res_lista.json()["notas"]
        assert len(notas) == 2

        nota_tutoria = next(n for n in notas if n["tipo"] == "tutoria")
        res_ver = c.get("/api/material/notas/ver", params={"id": nota_tutoria["id"]})
        assert res_ver.status_code == 200
        assert "Uso de ejes" in res_ver.json()["contenido"]

        assert c.get("/api/material/notas/ver", params={"id": "no/existe.md"}).status_code == 404
        assert c.get("/api/material/notas/ver").status_code == 422
