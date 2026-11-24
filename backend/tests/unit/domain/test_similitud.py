"""Tests unitarios de detección de duplicados y similitud de texto."""

from __future__ import annotations

from modular_learning.core.domain.similitud import (
    buscar_duplicado,
    huella_texto,
    similitud_huellas,
)


def test_huella_y_similitud_detectan_textos_casi_identicos():
    base = (
        "El protocolo OSPF utiliza el algoritmo de Dijkstra para calcular el arbol de rutas "
        "mas cortas en redes IP. Cada router mantiene una base de datos de estado de enlace "
        "sincronizada dentro de su area y calcula el costo acumulado de cada interfaz. "
        "Cuando cambia la topologia de la red, los routers inundan paquetes LSA para converger "
        "de manera rapida y evitar bucles de enrutamiento en sistemas autonomos grandes."
    )
    variacion = base.replace("costo", "coste")
    h1 = huella_texto(base)
    h2 = huella_texto(variacion)
    assert len(h1) > 10
    assert similitud_huellas(h1, h2) >= 0.90
    h_otro = huella_texto(
        "La programacion funcional en TypeScript favorece funciones puras, inmutabilidad y "
        "composicion declarativa para construir interfaces de usuario predecibles y faciles de probar."
    )
    assert similitud_huellas(h1, h_otro) < 0.20


def test_huella_vacia_si_no_hay_texto_suficiente():
    assert huella_texto("hola") == []
    assert similitud_huellas([], ["abc"]) == 0.0


def test_buscar_duplicado_solo_compara_dentro_de_la_misma_asignatura():
    h = huella_texto(
        "Las tablas de enrutamiento definen el siguiente salto para cada prefijo de red IPv4 "
        "mediante la coincidencia de prefijo mas largo en la interfaz de salida correspondiente."
    )
    registros = [
        {"nombre": "Semana 9.pdf", "materia": "redes", "sha256": "abc123", "huella_texto": h},
    ]

    # Exacto en la misma asignatura
    dup = buscar_duplicado(registros, "Redes", sha256="abc123", huella=[])
    assert dup == {"archivo": "Semana 9.pdf", "similitud": 100, "exacto": True}

    # Similar por texto (aunque cambie el SHA-256)
    dup_texto = buscar_duplicado(registros, "Redes", sha256="otro", huella=h)
    assert dup_texto == {"archivo": "Semana 9.pdf", "similitud": 100, "exacto": False}

    # Otra asignatura distinta no cuenta como duplicado
    assert buscar_duplicado(registros, "Programación Web", sha256="abc123", huella=h) is None
