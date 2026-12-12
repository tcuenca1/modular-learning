"""P30: validación de nombres y existencia de asignaturas en MateriasService."""

from __future__ import annotations

import pytest

from modular_learning.core.application.materias import MateriasService
from modular_learning.core.domain.materias import (
    LONGITUD_MAXIMA_NOMBRE,
    MateriaDuplicada,
    MateriaNoEncontrada,
    NombreMateriaInvalido,
    validar_nombre_materia,
)
from tests.unit.application.fake_adapters import InMemoryCronogramaRepo, InMemoryMateriaRepo


def _servicio(materias: list[str] | None = None) -> MateriasService:
    return MateriasService(
        InMemoryMateriaRepo(materias or ["Redes de Datos"]), InMemoryCronogramaRepo()
    )


@pytest.mark.parametrize(
    "nombre",
    [
        "",
        "   ",
        "!!!",
        "😀",
        "a/b",
        "a\\b",
        "..",
        "Redes..II",
        "Redes\x00",
        "Redes\x07II",
        # Con id propio: el id por defecto (el valor entero) no cabe en una variable de
        # entorno de Windows y pytest falla al anotar la prueba en curso
        pytest.param("x" * (LONGITUD_MAXIMA_NOMBRE + 1), id="un_caracter_de_mas"),
        pytest.param("x" * 20_000_000, id="veinte_millones"),
        "- - -",
    ],
)
def test_crear_materia_rechaza_nombres_invalidos(nombre):
    servicio = _servicio()
    with pytest.raises(NombreMateriaInvalido):
        servicio.crear_materia(nombre)
    assert servicio.listar_materias() == ["Redes de Datos"]


def test_crear_materia_acepta_nombre_normal_y_normaliza_espacios():
    servicio = _servicio()
    materia = servicio.crear_materia("  Cálculo   II (Avanzado) ")
    assert materia.nombre == "Cálculo II (Avanzado)"
    assert materia.slug == "calculo-ii-avanzado"
    assert "Cálculo II (Avanzado)" in servicio.listar_materias()


def test_crear_materia_acepta_longitud_maxima():
    nombre = "x" * LONGITUD_MAXIMA_NOMBRE
    assert validar_nombre_materia(nombre) == nombre


@pytest.mark.parametrize("duplicado", ["redes de datos", "REDES DE DATOS", "Redes  de  Datos"])
def test_crear_materia_rechaza_duplicados_sin_tildes_ni_mayusculas(duplicado):
    servicio = _servicio()
    with pytest.raises(MateriaDuplicada):
        servicio.crear_materia(duplicado)
    assert len(servicio.listar_catalogo()) == 1


def test_duplicado_sin_tildes():
    servicio = _servicio(["Ingeniería de Software"])
    with pytest.raises(MateriaDuplicada):
        servicio.crear_materia("INGENIERIA DE SOFTWARE")


def test_renombrar_materia_inexistente_no_la_crea():
    servicio = _servicio()
    with pytest.raises(MateriaNoEncontrada):
        servicio.renombrar_materia("fantasma", "Fantasma")
    assert servicio.listar_materias() == ["Redes de Datos"]


def test_renombrar_valida_el_nombre_y_los_duplicados():
    servicio = _servicio(["Redes de Datos", "Fisica"])
    with pytest.raises(NombreMateriaInvalido):
        servicio.renombrar_materia("fisica", "a/b")
    with pytest.raises(MateriaDuplicada):
        servicio.renombrar_materia("fisica", "redes de datos")
    # Corregir tildes o mayúsculas de la propia asignatura sí se permite
    assert servicio.renombrar_materia("fisica", "Física").nombre == "Física"


def test_agregar_clase_a_materia_inexistente_falla_y_no_crea_cronograma():
    servicio = _servicio()
    with pytest.raises(MateriaNoEncontrada):
        servicio.agregar_clase("fantasma", {"tema": "T"})
    assert servicio.listar_cronogramas() == {}


def test_guardar_parciales_en_materia_inexistente_falla():
    servicio = _servicio()
    with pytest.raises(MateriaNoEncontrada):
        servicio.guardar_parciales("fantasma", [{"nombre": "P1", "hasta": "x"}])
    assert servicio.obtener_parciales("fantasma") == []


def test_agregar_clase_y_parciales_en_materia_existente():
    servicio = _servicio()
    clase = servicio.agregar_clase("redes-de-datos", {"tema": "Capa 2"})
    servicio.guardar_parciales("Redes de Datos", [{"nombre": "P1", "hasta": clase["id"]}])
    assert servicio.obtener_parciales("redes-de-datos")[0]["hasta"] == clase["id"]


def test_no_se_crea_otra_asignatura_con_el_nombre_de_una_renombrada():
    # Hallazgo QA-12 de la ronda 3: «Química» renombrada a «Física» conserva el slug «quimica»
    from modular_learning.core.application.materias import MateriasService
    from modular_learning.core.domain.materias import MateriaDuplicada
    from tests.unit.application.fake_adapters import InMemoryCronogramaRepo, InMemoryMateriaRepo

    servicio = MateriasService(
        materia_repo=InMemoryMateriaRepo(["Química", "Biología"]),
        cronograma_repo=InMemoryCronogramaRepo(),
    )
    servicio.renombrar_materia("quimica", "Física")
    with pytest.raises(MateriaDuplicada):
        servicio.crear_materia("Física")
    with pytest.raises(MateriaDuplicada):
        servicio.renombrar_materia("biologia", "fisica")
    servicio.renombrar_materia("quimica", "Física I")  # la propia asignatura sí puede


def test_los_parciales_deben_terminar_en_una_clase_del_cronograma():
    # Hallazgo QA-13 de la ronda 3 (ya pasaba en main)
    from modular_learning.core.application.materias import MateriasService
    from modular_learning.core.domain.errores import DatoInvalido
    from tests.unit.application.fake_adapters import InMemoryCronogramaRepo, InMemoryMateriaRepo

    servicio = MateriasService(
        materia_repo=InMemoryMateriaRepo(["Redes"]),
        cronograma_repo=InMemoryCronogramaRepo({"redes": [{"id": "c1", "tema": "OSI"}]}),
    )
    assert servicio.guardar_parciales("redes", [{"nombre": "P1", "hasta": "c1"}])
    # Un corte antiguo, guardado con la fecha de la clase, se sigue aceptando
    servicio.guardar_parciales(
        "redes", [{"nombre": "P1", "hasta": "c1"}, {"nombre": "P0", "hasta": "05/03/2026"}]
    )
    with pytest.raises(DatoInvalido, match="no está en el cronograma"):
        servicio.guardar_parciales("redes", [{"nombre": "P1", "hasta": "zzz"}])
    with pytest.raises(DatoInvalido, match="nombre"):
        servicio.guardar_parciales("redes", [{"nombre": " ", "hasta": "c1"}])


def test_crear_asignatura_ejemplo_crea_cronograma_y_es_idempotente():
    from datetime import date

    servicio = _servicio([])
    materia, creada = servicio.crear_asignatura_ejemplo(hoy=date(2026, 5, 10))
    assert creada is True
    assert materia.nombre == "Fundamentos de Redes (Ejemplo)"
    assert materia.carpeta == "Ejemplo"
    clases = servicio.obtener_cronograma(materia.nombre)
    assert clases is not None and len(clases) == 4
    assert clases[0]["estado"] == "completado"
    assert clases[1]["fecha"] == "2026-05-10"

    # Segunda llamada: idempotente, no duplica ni falla
    materia2, creada2 = servicio.crear_asignatura_ejemplo(hoy=date(2026, 5, 10))
    assert creada2 is False
    assert materia2.slug == materia.slug
