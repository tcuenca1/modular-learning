"""Tests unitarios para SilaboService usando FakeLLM y adaptadores en memoria."""

from __future__ import annotations

import pytest

from modular_learning.core.application.silabo import SilaboService
from tests.unit.application.fake_adapters import (
    FakeLLM,
    InMemoryCronogramaRepo,
    InMemoryLectorDocumentosPort,
    InMemoryMateriaRepo,
)


@pytest.fixture
def silabo_env():
    cronograma_repo = InMemoryCronogramaRepo()
    materia_repo = InMemoryMateriaRepo(["Redes"])
    lector_docs = InMemoryLectorDocumentosPort()

    fake_llm = FakeLLM(
        json_default={
            "clases": [
                {"clase": 1, "tema": "Introducción a IoT", "estado": "pendiente"},
                {"clase": 2, "tema": "Protocolo MQTT", "estado": "pendiente"},
            ]
        }
    )

    service = SilaboService(
        llm=fake_llm,
        cronograma_repo=cronograma_repo,
        materia_repo=materia_repo,
        lector_docs=lector_docs,
    )

    return {
        "service": service,
        "llm": fake_llm,
        "cronograma": cronograma_repo,
        "materias": materia_repo,
        "lector": lector_docs,
    }


def test_extraer_cronograma(silabo_env, tmp_path):
    service = silabo_env["service"]

    # Crear archivo de prueba
    archivo_silabo = tmp_path / "SYLLABUS-Internet-de-las-Cosas.md"
    silabo_env["lector"].materiales[str(archivo_silabo)] = (
        "4.2 Estructura de la unidad didáctica por temas\nClase 1: Introducción\n4.3 Distribución de horas"
    )

    resultado = service.extraer_cronograma(str(archivo_silabo), "Internet de las Cosas")
    assert "clases" in resultado
    assert len(resultado["clases"]) == 2
    assert resultado["clases"][0]["tema"] == "Introducción a IoT"


def test_guardar_cronograma(silabo_env):
    service = silabo_env["service"]
    cronograma_repo = silabo_env["cronograma"]
    materia_repo = silabo_env["materias"]

    datos = [
        {"clase": 1, "tema": "Tema 1", "estado": "pendiente"},
        {"clase": 2, "tema": "Tema 2", "estado": "pendiente"},
    ]

    ruta = service.guardar_cronograma("Sistemas Distribuidos", datos)
    assert "sistemas_distribuidos_cronograma.json" in ruta.lower()
    assert "Sistemas Distribuidos" in materia_repo.cargar_materias()
    assert len(cronograma_repo.obtener_cronograma("Sistemas Distribuidos")) == 2


def test_sugerir_nombre_materia():
    service = SilaboService(
        llm=FakeLLM(),
        cronograma_repo=InMemoryCronogramaRepo(),
        materia_repo=InMemoryMateriaRepo(),
        lector_docs=InMemoryLectorDocumentosPort(),
    )

    sug1 = service.sugerir_nombre_materia("SYLLABUS-Redes-de-Computadoras.pdf")
    assert "Redes" in sug1

    sug2 = service.sugerir_nombre_materia("Syllabus_Sistemas_Operativos.txt")
    assert "Sistemas" in sug2


def test_delimitar_seccion_temas():
    service = SilaboService(
        llm=FakeLLM(),
        cronograma_repo=InMemoryCronogramaRepo(),
        materia_repo=InMemoryMateriaRepo(),
        lector_docs=InMemoryLectorDocumentosPort(),
    )

    texto = (
        "1. Datos Generales\n"
        "4.2 Estructura de la unidad didáctica por temas\n"
        "Semana 1: Protocolos de enrutamiento\n"
        "4.3 Distribución de horas en unidades y temas\n"
        "5. Metodología"
    )

    delimitado = service.delimitar_seccion_temas(texto)
    assert "4.2 Estructura" in delimitado
    assert "Semana 1: Protocolos" in delimitado
    assert "5. Metodología" not in delimitado


def test_guardar_cronograma_no_sobrescribe_nombre_catalogo():
    materia_repo = InMemoryMateriaRepo(["Ingeniería de Software II"])
    cronograma_repo = InMemoryCronogramaRepo()
    service = SilaboService(
        llm=FakeLLM(),
        cronograma_repo=cronograma_repo,
        materia_repo=materia_repo,
        lector_docs=InMemoryLectorDocumentosPort(),
    )

    datos = {"clases": [{"tema": "Arquitectura Hexagonal", "estado": "pendiente"}]}
    ruta = service.guardar_cronograma("INGENIERIA DE SOFTWARE II", datos)

    assert ruta is not None
    # El nombre en el catálogo se mantiene intacto
    assert materia_repo.cargar_materias() == ["Ingeniería de Software II"]
    # El cronograma se guarda en la misma clave
    cronogramas = cronograma_repo.listar_cronogramas()
    assert "ingenieria-de-software-ii" in cronogramas
    assert len(cronogramas["ingenieria-de-software-ii"]) == 1


# ----------------------------------------------------------------------------- parciales
def test_guardar_cronograma_crea_los_parciales_que_marco_la_ia(silabo_env):
    service, cronograma = silabo_env["service"], silabo_env["cronograma"]
    clases = [
        {"tema": "Modelo OSI", "fin_parcial": ""},
        {"tema": "Subredes", "fin_parcial": "  Parcial   1 "},
        {"tema": "VLAN"},
        {"tema": "OSPF", "fin_parcial": "Examen final"},
    ]
    service.guardar_cronograma("Redes", {"clases": clases})

    guardadas = cronograma.obtener_cronograma("Redes")
    assert all("fin_parcial" not in c for c in guardadas)  # la marca no se guarda en la clase
    assert cronograma.obtener_parciales("Redes") == [
        {"nombre": "Parcial 1", "hasta": guardadas[1]["id"]},
        {"nombre": "Examen final", "hasta": guardadas[3]["id"]},
    ]


def test_guardar_cronograma_sin_marcas_no_toca_los_parciales(silabo_env):
    service, cronograma = silabo_env["service"], silabo_env["cronograma"]
    service.guardar_cronograma("Redes", [{"tema": "A"}, {"tema": "B"}])
    id_a = cronograma.obtener_cronograma("Redes")[0]["id"]
    cronograma.guardar_parciales("Redes", [{"nombre": "Mío", "hasta": id_a}])

    service.guardar_cronograma("Redes", cronograma.obtener_cronograma("Redes"))
    assert cronograma.obtener_parciales("Redes") == [{"nombre": "Mío", "hasta": id_a}]


def test_separar_parciales_ignora_marcas_invalidas_y_repetidas():
    clases = [
        {"tema": "A", "fin_parcial": "Parcial 1"},
        {"tema": "B", "fin_parcial": "parcial 1"},
        {"tema": "C", "fin_parcial": 7},
        {"tema": "D", "fin_parcial": None},
        "no es una clase",
        {"tema": "E", "fin_parcial": "x" * 90},
    ]
    cortes = SilaboService.separar_parciales(clases)
    assert cortes == [(0, "Parcial 1"), (5, "x" * 40)]
    assert all("fin_parcial" not in c for c in clases if isinstance(c, dict))


def test_un_silabo_en_word_tambien_se_acepta(silabo_env):
    lector = silabo_env["lector"]
    lector.materiales.update({"/s/silabo.docx": "x", "/s/silabo.pdf": "x", "/s/notas.xlsx": "x"})
    encontrados = silabo_env["service"].escanear_directorio_silabos("/s")
    assert sorted(encontrados) == ["/s/silabo.docx", "/s/silabo.pdf"]
