"""Tests unitarios para el servicio de ingesta de material de estudio."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest

from modular_learning.core.application.ingesta import IngestaService
from tests.unit.application.fake_adapters import (
    FakeConversorPdfPort,
    FakeLLM,
    InMemoryAjustesPort,
    InMemoryBovedaPort,
    InMemoryCronogramaRepo,
    InMemoryLectorDocumentosPort,
    InMemoryMateriaRepo,
    InMemoryRegistroMaterialesRepo,
)


@pytest.fixture
def mock_plugins_service():
    service = MagicMock()
    service.obtener_plugin.return_value = None
    return service


def test_clasificar_tipo_material():
    service = IngestaService(
        llm=FakeLLM(),
        registro_repo=InMemoryRegistroMaterialesRepo(),
        boveda_port=InMemoryBovedaPort(),
        lector_docs=InMemoryLectorDocumentosPort(),
        ajustes_port=InMemoryAjustesPort(),
    )

    raiz = "/data/material/Redes"

    assert service.clasificar_tipo_material("/data/material/Redes/Tarea1.pdf", raiz) == "actividad"
    assert (
        service.clasificar_tipo_material(
            "/data/material/Redes/Material de Estudio/Semana1.pdf", raiz
        )
        == "diapositiva"
    )
    assert (
        service.clasificar_tipo_material("/data/material/Redes/Material Adicional/RFC.pdf", raiz)
        == "lectura"
    )
    assert (
        service.clasificar_tipo_material("/data/material/Redes/Otros/info.pdf", raiz)
        == "material_complementario"
    )


def test_ingestar_archivo_txt(mock_plugins_service):
    lector_docs = InMemoryLectorDocumentosPort()
    lector_docs.materiales["/tmp/apuntes.txt"] = "Conceptos de redes y sockets."

    registro_repo = InMemoryRegistroMaterialesRepo()
    boveda_port = InMemoryBovedaPort()
    ajustes_port = InMemoryAjustesPort()
    cronograma_repo = InMemoryCronogramaRepo(
        {"Redes": [{"tema": "Sockets", "estado": "pendiente"}]}
    )

    service = IngestaService(
        llm=FakeLLM(texto_default="# Resumen de Apuntes"),
        registro_repo=registro_repo,
        boveda_port=boveda_port,
        lector_docs=lector_docs,
        ajustes_port=ajustes_port,
        plugins_service=mock_plugins_service,
        cronograma_repo=cronograma_repo,
    )

    resultado = service.ingestar_archivo(
        ruta_archivo="/tmp/apuntes.txt",
        nombre_original="apuntes.txt",
        materia="Redes",
        tipo="lectura",
    )

    assert resultado["archivo"] == "apuntes.txt"
    assert resultado["materia"] == "Redes"
    assert resultado["contenido_md"] == "# Resumen de Apuntes"
    assert registro_repo.verificar_material_ingestado("apuntes.txt") is True
    assert len(boveda_port.notas) == 1


def test_escanear_materia():
    lector_docs = InMemoryLectorDocumentosPort()
    lector_docs.materiales = {
        "/material/Redes/lab1.pdf": "...",
        "/material/Redes/lab2.docx": "...",
        "/material/Redes/presentacion.pptx": "...",
        "/material/Redes/imagen.png": "...",
    }

    registro_repo = InMemoryRegistroMaterialesRepo()
    registro_repo.registrar_material("lab1.pdf", "Redes")

    service = IngestaService(
        llm=FakeLLM(),
        registro_repo=registro_repo,
        boveda_port=InMemoryBovedaPort(),
        lector_docs=lector_docs,
        ajustes_port=InMemoryAjustesPort(carpeta_mat="/material"),
    )

    escaneo = service.escanear_materia("Redes")

    assert escaneo["materia"] == "Redes"
    assert escaneo["existe"] is True
    assert escaneo["total"] == 3  # lab1.pdf, lab2.docx y presentacion.pptx
    assert escaneo["omitidos"] == 1  # lab1.pdf
    assert escaneo["no_soportados"] == 0
    assert len(escaneo["pendientes"]) == 2
    nombres_pendientes = [p["nombre"] for p in escaneo["pendientes"]]
    assert "lab2.docx" in nombres_pendientes
    assert "presentacion.pptx" in nombres_pendientes


@pytest.mark.parametrize(("peso", "asignado"), [(90, True), (30, False)])
def test_ingesta_alinea_material_con_cronograma(peso, asignado):
    respuesta = json.dumps(
        {"clase_asignada": 1, "peso_afinidad": peso, "subtemas_a_incorporar": ["VLANs"]}
    )
    cronograma_repo = InMemoryCronogramaRepo(
        {"Redes": [{"tema": "Switching", "estado": "pendiente"}]}
    )
    service = IngestaService(
        llm=FakeLLM(texto_default=respuesta),
        registro_repo=InMemoryRegistroMaterialesRepo(),
        boveda_port=InMemoryBovedaPort(),
        lector_docs=InMemoryLectorDocumentosPort(),
        ajustes_port=InMemoryAjustesPort(),
        cronograma_repo=cronograma_repo,
    )

    resultado = service.ingestar_archivo("/x/lab.txt", "lab.txt", "Redes", "actividad")

    assert resultado["alineacion"]["asignado"] is asignado
    clase = cronograma_repo.obtener_cronograma("Redes")[0]
    if asignado:
        assert clase["materiales_asociados"] == ["lab.txt"]
        assert clase["subtemas_adicionales"] == ["VLANs"]
        assert "Redes" not in cronograma_repo.transversal
    else:
        assert "materiales_asociados" not in clase
        assert cronograma_repo.transversal["Redes"][0]["archivo"] == "lab.txt"


def test_eliminar_material_reversibilidad():
    registro_repo = InMemoryRegistroMaterialesRepo()
    boveda_port = InMemoryBovedaPort()
    cronograma_repo = InMemoryCronogramaRepo(
        {
            "Redes": [
                {
                    "tema": "Switching",
                    "estado": "pendiente",
                    "materiales_asociados": ["guia1.pdf", "otro.pdf"],
                }
            ]
        }
    )
    cronograma_repo.agregar_material_transversal("Redes", {"archivo": "guia2.pdf"})

    nota_path = boveda_port.guardar_nota("Redes", "Actividad", "guia1_Notas", "# Notas")
    registro_repo.registrar_material("guia1.pdf", "Redes", nota=nota_path)
    registro_repo.registrar_material("guia2.pdf", "Redes")

    service = IngestaService(
        llm=FakeLLM(),
        registro_repo=registro_repo,
        boveda_port=boveda_port,
        lector_docs=InMemoryLectorDocumentosPort(),
        ajustes_port=InMemoryAjustesPort(),
        cronograma_repo=cronograma_repo,
    )

    assert registro_repo.verificar_material_ingestado("guia1.pdf") is True
    assert nota_path in boveda_port.notas

    # Eliminar guia1.pdf (asociado a clase y con nota en bóveda)
    res = service.eliminar_material("guia1.pdf", borrar_nota=True)
    assert res is not None
    assert registro_repo.verificar_material_ingestado("guia1.pdf") is False
    assert nota_path not in boveda_port.notas
    clase = cronograma_repo.obtener_cronograma("Redes")[0]
    assert clase["materiales_asociados"] == ["otro.pdf"]

    # Eliminar guia2.pdf (transversal)
    service.eliminar_material("guia2.pdf", borrar_nota=False)
    assert "Redes" in cronograma_repo.transversal
    assert len(cronograma_repo.transversal["Redes"]) == 0


def test_vaciar_materiales_solo_borra_las_notas_registradas():
    registro_repo = InMemoryRegistroMaterialesRepo()
    boveda = InMemoryBovedaPort()
    nota_generada = boveda.guardar_nota("Redes", "Actividad", "Tarea1_Notas", "# Tarea 1")
    nota_propia = boveda.guardar_nota("Redes", "Actividad", "Mis_apuntes", "# Escrita a mano")
    registro_repo.registrar_material("Tarea1.pdf", "Redes", nota=nota_generada)

    service = IngestaService(
        llm=FakeLLM(),
        registro_repo=registro_repo,
        boveda_port=boveda,
        lector_docs=InMemoryLectorDocumentosPort(),
        ajustes_port=InMemoryAjustesPort(),
    )
    resultado = service.vaciar_materiales(borrar_notas_obsidian=True)

    assert resultado["total_materiales_eliminados"] == 1
    assert resultado["notas_obsidian_borradas"] == 1
    assert nota_generada not in boveda.notas
    assert nota_propia in boveda.notas
    assert registro_repo.listar_materiales() == []


def test_ingesta_usa_nombre_catalogo_para_carpeta_obsidian():
    materia_repo = InMemoryMateriaRepo(["Ingeniería de Software II"])
    boveda = InMemoryBovedaPort()
    registro_repo = InMemoryRegistroMaterialesRepo()
    service = IngestaService(
        llm=FakeLLM(texto_default="# Resumen de prueba"),
        registro_repo=registro_repo,
        boveda_port=boveda,
        lector_docs=InMemoryLectorDocumentosPort(),
        ajustes_port=InMemoryAjustesPort(),
        materia_repo=materia_repo,
    )

    res = service.ingestar_archivo(
        ruta_archivo="archivo.txt",
        nombre_original="archivo.txt",
        materia="ingenieria de software ii",
    )

    nota_path = res["ruta_salida"]
    assert "Ingeniería de Software II" in nota_path
    assert any("/Ingeniería de Software II/" in k for k in boveda.notas)


def test_ingestar_pptx_con_conversor_envia_pdf():
    conversor = FakeConversorPdfPort(ruta_retorno="/tmp/slides.pdf")
    fake_llm = FakeLLM()
    service = IngestaService(
        llm=fake_llm,
        registro_repo=InMemoryRegistroMaterialesRepo(),
        boveda_port=InMemoryBovedaPort(),
        lector_docs=InMemoryLectorDocumentosPort(),
        ajustes_port=InMemoryAjustesPort(),
        conversor_pdf=conversor,
    )

    res = service.ingestar_archivo("presentacion.pptx", "presentacion.pptx", "Redes")
    assert res is not None
    assert conversor.archivos_convertidos == ["presentacion.pptx"]
    assert any(
        llamada.get("archivo", {}).get("mime_type") == "application/pdf"
        and llamada.get("archivo", {}).get("path") == "/tmp/slides.pdf"
        for llamada in fake_llm.llamadas_texto
    )
    assert conversor.temporales_borrados == ["/tmp/slides.pdf"]


def test_ingestar_pptx_sin_conversor_plan_b_envia_texto_y_aviso():
    conversor = FakeConversorPdfPort(ruta_retorno=None)
    fake_llm = FakeLLM(texto_default="# Resumen PPTX")
    lector = InMemoryLectorDocumentosPort()
    texto_largo = (
        "--- Diapositiva 1 ---\n"
        "Arquitectura de Software y Sistemas Distribuidos en la Nube. "
        "En esta sesión analizamos los principios de diseño de microservicios, "
        "patrones de integración de datos, desacoplamiento de componentes mediante eventos, "
        "resiliencia ante fallos y escalabilidad horizontal de servicios."
    )
    lector.materiales["presentacion.pptx"] = texto_largo
    service = IngestaService(
        llm=fake_llm,
        registro_repo=InMemoryRegistroMaterialesRepo(),
        boveda_port=InMemoryBovedaPort(),
        lector_docs=lector,
        ajustes_port=InMemoryAjustesPort(),
        conversor_pdf=conversor,
    )

    res = service.ingestar_archivo("presentacion.pptx", "presentacion.pptx", "Redes")
    assert "aviso" in res
    assert "diagramas" in res["aviso"] or "imágenes" in res["aviso"]
    assert "Microsoft PowerPoint" in res["aviso"]
    assert any(
        "Arquitectura de Software" in llamada.get("prompt", "")
        for llamada in fake_llm.llamadas_texto
    )


def test_ingestar_pptx_plan_b_describe_imagenes_incrustadas_aunque_haya_poco_texto():
    conversor = FakeConversorPdfPort(ruta_retorno=None)
    fake_llm = FakeLLM(texto_default="Diagrama de firewall perimetral.")
    lector = InMemoryLectorDocumentosPort()
    lector.materiales["visual.pptx"] = "--- Diapositiva 1 ---\nFirewall"
    lector.imagenes["visual.pptx"] = [
        {"mime_type": "image/png", "data": b"img1"},
        {"mime_type": "image/jpeg", "data": b"img2"},
    ]
    service = IngestaService(
        llm=fake_llm,
        registro_repo=InMemoryRegistroMaterialesRepo(),
        boveda_port=InMemoryBovedaPort(),
        lector_docs=lector,
        ajustes_port=InMemoryAjustesPort(),
        conversor_pdf=conversor,
    )

    res = service.ingestar_archivo("visual.pptx", "visual.pptx", "Redes")
    assert res is not None
    assert "2 imágenes incrustadas" in res["aviso"]
    assert sum(1 for ll in fake_llm.llamadas_texto if "archivo" in ll) == 2
    assert any(
        "FIGURAS DEL DOCUMENTO" in ll.get("prompt", "")
        and "Diagrama de firewall perimetral." in ll.get("prompt", "")
        for ll in fake_llm.llamadas_texto
    )


def test_ingestar_pptx_plan_b_sin_texto_error_no_llama_llm_ni_guarda_nota():
    conversor = FakeConversorPdfPort(ruta_retorno=None)
    fake_llm = FakeLLM(texto_default="# Resumen PPTX")
    boveda = InMemoryBovedaPort()
    registro = InMemoryRegistroMaterialesRepo()
    lector = InMemoryLectorDocumentosPort()
    # Solo marcas o menos de 200 caracteres utiles
    lector.materiales["presentacion.pptx"] = (
        "--- Diapositiva 1 ---\n--- Diapositiva 2 ---\nTitulo corto"
    )

    service = IngestaService(
        llm=fake_llm,
        registro_repo=registro,
        boveda_port=boveda,
        lector_docs=lector,
        ajustes_port=InMemoryAjustesPort(),
        conversor_pdf=conversor,
    )

    with pytest.raises(
        ValueError,
        match="instala LibreOffice o Microsoft PowerPoint para procesarla",
    ):
        service.ingestar_archivo("presentacion.pptx", "presentacion.pptx", "Redes")

    assert len(fake_llm.llamadas_texto) == 0
    assert len(boveda.notas) == 0
    assert len(registro.listar_materiales()) == 0


def test_ingestar_pptx_borra_temporal_si_llm_falla():
    conversor = FakeConversorPdfPort(ruta_retorno="/tmp/error_slides.pdf")

    class LLMConFallo(FakeLLM):
        def generar_texto_con_archivo(self, archivo_inline: dict, prompt: str) -> str:
            raise RuntimeError("Fallo simulado del LLM")

    service = IngestaService(
        llm=LLMConFallo(),
        registro_repo=InMemoryRegistroMaterialesRepo(),
        boveda_port=InMemoryBovedaPort(),
        lector_docs=InMemoryLectorDocumentosPort(),
        ajustes_port=InMemoryAjustesPort(),
        conversor_pdf=conversor,
    )

    with pytest.raises(RuntimeError, match="Fallo simulado del LLM"):
        service.ingestar_archivo("presentacion.pptx", "presentacion.pptx", "Redes")

    assert conversor.temporales_borrados == ["/tmp/error_slides.pdf"]


def test_vaciar_materiales_limpia_referencias_en_cronograma_sin_tocar_clases_ni_estados():
    cronograma_repo = InMemoryCronogramaRepo(
        {
            "redes": [
                {
                    "id": "clase-1",
                    "tema": "Sockets y TCP",
                    "estado": "completado",
                    "materiales_asociados": ["Sockets.pdf", "Guia.docx"],
                },
                {
                    "id": "clase-2",
                    "tema": "Protocolo HTTP",
                    "estado": "pendiente",
                    "materiales_asociados": ["RFC2616.pdf"],
                },
            ]
        }
    )
    cronograma_repo.agregar_material_transversal(
        "redes", {"archivo": "Syllabus.pdf", "titulo": "Programa"}
    )
    registro_repo = InMemoryRegistroMaterialesRepo()
    registro_repo.registrar_material("Sockets.pdf", "redes")
    registro_repo.registrar_material("RFC2616.pdf", "redes")

    service = IngestaService(
        llm=FakeLLM(),
        registro_repo=registro_repo,
        boveda_port=InMemoryBovedaPort(),
        lector_docs=InMemoryLectorDocumentosPort(),
        ajustes_port=InMemoryAjustesPort(),
        cronograma_repo=cronograma_repo,
    )

    resultado = service.vaciar_materiales(borrar_notas_obsidian=False)
    assert resultado["total_materiales_eliminados"] == 2

    # El cronograma conserva sus 2 clases y sus estados sin modificaciones
    clases = cronograma_repo.obtener_cronograma("redes")
    assert len(clases) == 2
    assert clases[0]["id"] == "clase-1"
    assert clases[0]["tema"] == "Sockets y TCP"
    assert clases[0]["estado"] == "completado"
    assert clases[0]["materiales_asociados"] == []

    assert clases[1]["id"] == "clase-2"
    assert clases[1]["tema"] == "Protocolo HTTP"
    assert clases[1]["estado"] == "pendiente"
    assert clases[1]["materiales_asociados"] == []

    # El material transversal también se limpió
    assert cronograma_repo.transversal.get("redes", []) == []


# ----------------------------------------------------------------------------- .docx
def _servicio_docx(llm, lector, conversor=None):
    return IngestaService(
        llm=llm,
        registro_repo=InMemoryRegistroMaterialesRepo(),
        boveda_port=InMemoryBovedaPort(),
        lector_docs=lector,
        ajustes_port=InMemoryAjustesPort(),
        conversor_pdf=conversor,
    )


def test_ingestar_docx_con_conversor_envia_el_pdf_con_tablas_e_imagenes():
    conversor = FakeConversorPdfPort(ruta_retorno="/tmp/guia.pdf")
    llm = FakeLLM()
    _servicio_docx(llm, InMemoryLectorDocumentosPort(), conversor).ingestar_archivo(
        "guia.docx", "guia.docx", "Redes"
    )
    assert conversor.archivos_convertidos == ["guia.docx"]
    assert llm.llamadas_texto[0]["archivo"] == {
        "mime_type": "application/pdf",
        "path": "/tmp/guia.pdf",
    }
    assert conversor.temporales_borrados == ["/tmp/guia.pdf"]


def test_ingestar_docx_sin_conversor_describe_las_imagenes_y_las_suma_al_texto():
    lector = InMemoryLectorDocumentosPort()
    lector.materiales["guia.docx"] = "Texto\n[Tabla]\n| VLAN | Puerto |"
    lector.imagenes["guia.docx"] = [
        {"mime_type": "image/png", "data": b"uno"},
        {"mime_type": "image/jpeg", "data": b"dos"},
    ]
    llm = FakeLLM(texto_default="Una topología en estrella.")
    res = _servicio_docx(llm, lector, FakeConversorPdfPort(ruta_retorno=None)).ingestar_archivo(
        "guia.docx", "guia.docx", "Redes"
    )
    assert res is not None
    figuras = [ll for ll in llm.llamadas_texto if "archivo" in ll]
    assert [f["archivo"]["mime_type"] for f in figuras] == ["image/png", "image/jpeg"]
    final = next(
        ll["prompt"]
        for ll in llm.llamadas_texto
        if "CONTENIDO DEL DOCUMENTO" in ll.get("prompt", "")
    )
    assert "| VLAN | Puerto |" in final
    assert "[Figura 1: Una topología en estrella.]" in final
    assert "[Figura 2: Una topología en estrella.]" in final


def test_ingestar_docx_limita_las_imagenes_que_describe():
    lector = InMemoryLectorDocumentosPort()
    lector.imagenes["guia.docx"] = [{"mime_type": "image/png", "data": b"x"}] * 9
    llm = FakeLLM()
    _servicio_docx(llm, lector).ingestar_archivo("guia.docx", "guia.docx", "Redes")
    assert sum(1 for ll in llm.llamadas_texto if "archivo" in ll) == 6


def test_ingestar_docx_sin_imagenes_solo_envia_el_texto():
    lector = InMemoryLectorDocumentosPort()
    lector.materiales["guia.docx"] = "Solo texto"
    llm = FakeLLM()
    _servicio_docx(llm, lector).ingestar_archivo("guia.docx", "guia.docx", "Redes")
    assert not any("archivo" in ll for ll in llm.llamadas_texto)
    assert any("Solo texto" in ll.get("prompt", "") for ll in llm.llamadas_texto)


def test_la_ingesta_no_pisa_una_edicion_hecha_mientras_responde_la_ia():
    cronograma_repo = InMemoryCronogramaRepo(
        {
            "Redes": [
                {"tema": "Switching", "estado": "pendiente"},
                {"tema": "Routing", "estado": "pendiente"},
            ]
        }
    )
    cronograma_repo.guardar_cronograma("Redes", cronograma_repo.obtener_cronograma("Redes"))
    respuesta = json.dumps(
        {"clase_asignada": 2, "peso_afinidad": 90, "subtemas_a_incorporar": ["OSPF"]}
    )

    class LLMQueTarda(FakeLLM):
        def generar_texto(self, prompt, contexto_previo=None):
            if "CRONOGRAMA OFICIAL" in prompt:
                # Mientras la IA decide, el estudiante marca la primera clase como completada
                def completar(clases):
                    clases[0]["estado"] = "completado"

                cronograma_repo.actualizar_cronograma("Redes", completar)
                return respuesta
            return super().generar_texto(prompt, contexto_previo)

    service = IngestaService(
        llm=LLMQueTarda(texto_default="# Apuntes"),
        registro_repo=InMemoryRegistroMaterialesRepo(),
        boveda_port=InMemoryBovedaPort(),
        lector_docs=InMemoryLectorDocumentosPort(),
        ajustes_port=InMemoryAjustesPort(),
        cronograma_repo=cronograma_repo,
    )
    service.ingestar_archivo("ospf.txt", "ospf.txt", "Redes")

    clases = cronograma_repo.obtener_cronograma("Redes")
    assert clases[0]["estado"] == "completado"  # la edición manual sigue ahí
    assert clases[1]["materiales_asociados"] == ["ospf.txt"]
    assert clases[1]["subtemas_adicionales"] == ["OSPF"]


def test_ingestar_rechaza_duplicado_o_similar_antes_de_llamar_al_llm():
    from modular_learning.core.domain.errores import Conflicto

    lector = InMemoryLectorDocumentosPort()
    texto_base = (
        "El protocolo OSPF utiliza el algoritmo de Dijkstra para calcular el arbol de rutas "
        "mas cortas en redes IP. Cada router mantiene una base de datos de estado de enlace "
        "sincronizada dentro de su area y calcula el costo acumulado de cada interfaz. "
        "Cuando cambia la topologia de la red, los routers inundan paquetes LSA para converger "
        "de manera rapida y evitar bucles de enrutamiento en sistemas autonomos grandes."
    )
    lector.materiales["semana9.txt"] = texto_base
    lector.materiales["semana9_copia.txt"] = texto_base.replace("costo", "coste")
    llm = FakeLLM(texto_default="# Resumen OSPF")
    service = IngestaService(
        llm=llm,
        registro_repo=InMemoryRegistroMaterialesRepo(),
        boveda_port=InMemoryBovedaPort(),
        lector_docs=lector,
        ajustes_port=InMemoryAjustesPort(),
    )

    service.ingestar_archivo("semana9.txt", "semana9.txt", "Redes", sha256="hash-1")
    llamadas_tras_primero = len(llm.llamadas_texto)

    # Mismo hash exacto -> Conflicto sin llamar al LLM
    with pytest.raises(Conflicto, match="idéntico a «semana9.txt»"):
        service.ingestar_archivo("semana9_copia.txt", "semana9_copia.txt", "Redes", sha256="hash-1")
    assert len(llm.llamadas_texto) == llamadas_tras_primero

    # Distinto hash pero texto >= 90% similar en la misma materia -> Conflicto sin llamar al LLM
    with pytest.raises(Conflicto, match="coincide en un"):
        service.ingestar_archivo("semana9_copia.txt", "semana9_copia.txt", "Redes", sha256="hash-2")
    assert len(llm.llamadas_texto) == llamadas_tras_primero

    # Con forzar=True sí se procesa
    res = service.ingestar_archivo(
        "semana9_copia.txt", "semana9_copia.txt", "Redes", forzar=True, sha256="hash-2"
    )
    assert res["archivo"] == "semana9_copia.txt"
    assert len(llm.llamadas_texto) > llamadas_tras_primero

    # En otra asignatura distinta no se bloquea
    res_otra = service.ingestar_archivo("semana9.txt", "semana9.txt", "Web", sha256="hash-1")
    assert res_otra["materia"] == "Web"
