"""Tests de extractores especializados, contexto práctico hacia Tutoría/Quiz y /api/proyectos/vincular."""

from __future__ import annotations

import json
from types import SimpleNamespace

from fastapi.testclient import TestClient

from modular_learning import bootstrap
from modular_learning.apps.api.main import create_app
from modular_learning.apps.api.seguridad import modo_local
from modular_learning.core.application.evaluacion import EvaluacionService
from modular_learning.core.application.proyectos import ProyectosService
from modular_learning.core.application.tutoria import SesionTutoria, TutoriaService
from modular_learning.core.domain.proyectos import Proyecto
from modular_learning.infrastructure.proyectos.inspector_local import InspectorProyectosLocal


class _FakeLector:
    def extraer_texto(self, ruta: str) -> str:
        return ""

    def leer_prompt(self, nombre: str) -> str:
        if nombre == "02_explicacion_tema.md":
            return "{tema} ({nivel_profundidad}) {contexto_roadmap}"
        return "{materia} {nombre_proyecto} {contexto}"


class _FakeBoveda:
    def __init__(self, notas: dict[str, str]):
        self._notas = notas

    def leer_nota(self, nota_id: str | None = None, ruta: str | None = None):
        if ruta and ruta in self._notas:
            return {"id": ruta, "contenido": self._notas[ruta]}
        return None


class _FakeProyectosRepo:
    def __init__(self, items: list[Proyecto]):
        self._items = items

    def listar(self, materia: str | None = None) -> list[Proyecto]:
        if not materia:
            return list(self._items)
        return [p for p in self._items if p.materia.lower() == materia.lower()]


def test_inspector_detecta_y_extrae_redes_iot_datos_y_software(tmp_path):
    inspector = InspectorProyectosLocal(_FakeLector())  # type: ignore[arg-type]

    # Redes (Cisco)
    dir_redes = tmp_path / "lab_ospf"
    dir_redes.mkdir()
    (dir_redes / "topologia.pkt").write_bytes(b"PKT")
    (dir_redes / "R1.cfg").write_text("hostname R1\nrouter ospf 1\n", encoding="utf-8")
    assert inspector.detectar_tipo(str(dir_redes)) == "redes"
    ctx_redes = inspector.extraer_contexto(str(dir_redes))
    assert "topologia.pkt" in ctx_redes
    assert "router ospf 1" in ctx_redes

    # IoT (Node-RED)
    dir_iot = tmp_path / "invernadero"
    dir_iot.mkdir()
    (dir_iot / "flows_sensor.json").write_text(
        json.dumps([{"type": "mqtt in"}, {"type": "function"}]),
        encoding="utf-8",
    )
    assert inspector.detectar_tipo(str(dir_iot)) == "iot"
    ctx_iot = inspector.extraer_contexto(str(dir_iot))
    assert "mqtt in" in ctx_iot

    # Datos (SQL + Notebook)
    dir_datos = tmp_path / "analitica"
    dir_datos.mkdir()
    (dir_datos / "esquema.sql").write_text("CREATE TABLE estudiantes (id INT);\n", encoding="utf-8")
    (dir_datos / "eda.ipynb").write_text(
        json.dumps({"cells": [{"cell_type": "markdown", "source": ["# Limpieza de datos"]}]}),
        encoding="utf-8",
    )
    assert inspector.detectar_tipo(str(dir_datos)) == "datos"
    ctx_datos = inspector.extraer_contexto(str(dir_datos))
    assert "estudiantes" in ctx_datos
    assert "Limpieza de datos" in ctx_datos

    # Software (package.json)
    dir_sw = tmp_path / "tienda_web"
    dir_sw.mkdir()
    (dir_sw / "package.json").write_text(
        json.dumps(
            {"name": "tienda", "dependencies": {"react": "^19"}, "scripts": {"dev": "vite"}}
        ),
        encoding="utf-8",
    )
    assert inspector.detectar_tipo(str(dir_sw)) == "software"
    ctx_sw = inspector.extraer_contexto(str(dir_sw))
    assert "react" in ctx_sw


def test_contexto_practico_sin_frontmatter_alimenta_tutoria_y_quiz():
    proyecto = Proyecto(
        id="redes--general--lab-ospf",
        nombre="Lab OSPF",
        materia="Redes",
        parcial="general",
        tipo="redes",
        ruta_origen="/tmp/lab_ospf",
        ruta_nota_obsidian="redes/proyectos/lab_ospf.md",
        fecha_analisis="2026-12-06T10:00:00",
        mtime_archivos=1.0,
        total_archivos=3,
        hash_estado="abc",
    )
    ficha = "---\ntipo: proyecto\n---\n\nTopología de 3 routers OSPF en área 0 con VLAN 10 y 20."
    proyectos_srv = ProyectosService(
        proyectos_repo=_FakeProyectosRepo([proyecto]),  # type: ignore[arg-type]
        registro_repo=SimpleNamespace(),  # type: ignore[arg-type]
        boveda_port=_FakeBoveda({proyecto.ruta_nota_obsidian: ficha}),  # type: ignore[arg-type]
        lector_docs=_FakeLector(),  # type: ignore[arg-type]
        llm=SimpleNamespace(),  # type: ignore[arg-type]
        inspector=SimpleNamespace(),  # type: ignore[arg-type]
    )

    resumen = proyectos_srv.obtener_contexto_practico_materia("Redes", max_caracteres=500)
    assert "Lab OSPF" in resumen
    assert "Topología de 3 routers OSPF" in resumen
    assert "tipo: proyecto" not in resumen

    # Tutoría recibe el contexto práctico
    tutor = TutoriaService(
        llm=SimpleNamespace(),  # type: ignore[arg-type]
        cronograma_repo=SimpleNamespace(),  # type: ignore[arg-type]
        boveda_port=SimpleNamespace(),  # type: ignore[arg-type]
        lector_docs=_FakeLector(),  # type: ignore[arg-type]
        ajustes_port=SimpleNamespace(),  # type: ignore[arg-type]
        proyectos_service=proyectos_srv,
    )
    sesion = SesionTutoria(
        sesion_id="s1",
        materia="Redes",
        tema="Enrutamiento OSPF",
        nivel_profundidad="INTERMEDIO",
        pasos=[{"titulo": "Áreas OSPF", "descripcion": "Conceptos clave"}],
    )
    prompt_tutor = tutor.construir_prompt_explicacion(sesion, 0)
    assert "CONTEXTO PRÁCTICO DEL ESTUDIANTE" in prompt_tutor
    assert "Topología de 3 routers OSPF" in prompt_tutor

    # Cuestionario recibe el contexto práctico al filtrar por asignatura
    prompts_recibidos: list[str] = []

    class _FakeLLMQuiz:
        def generar_json_estructurado(self, prompt: str):
            prompts_recibidos.append(prompt)
            return {
                "preguntas": [
                    {
                        "materia": "Redes",
                        "tema": "Enrutamiento OSPF",
                        "enunciado": "¿Cuál es el área backbone en OSPF?",
                        "opciones": ["A) Área 0", "B) Área 1", "C) Área 10", "D) Área 20"],
                        "respuesta_correcta": "A) Área 0",
                        "explicacion": "El área 0 conecta las demás áreas.",
                    }
                ]
            }

    class _FakeCronoRepo:
        def listar_cronogramas(self):
            return {"Redes": [{"tema": "Enrutamiento OSPF", "estado": "completado"}]}

    eval_srv = EvaluacionService(
        llm=_FakeLLMQuiz(),  # type: ignore[arg-type]
        cronograma_repo=_FakeCronoRepo(),  # type: ignore[arg-type]
        proyectos_service=proyectos_srv,
    )
    preguntas = eval_srv.generar_quiz(materia="Redes", cantidad=1)
    assert len(preguntas) == 1
    assert prompts_recibidos
    assert "Topología de 3 routers OSPF" in prompts_recibidos[0]


def test_vincular_proyecto_bloqueado_en_web_y_acepta_carpeta_externa_en_local(
    tmp_path, monkeypatch
):
    datos = tmp_path / "data"
    carpeta_externa = tmp_path / "mi_repo_aparte"
    carpeta_externa.mkdir()
    (carpeta_externa / "esquema.sql").write_text("CREATE TABLE cursos (id INT);", encoding="utf-8")

    monkeypatch.setenv("ML_DATA_DIR", str(datos))
    monkeypatch.delenv("ML_MODO_LOCAL", raising=False)
    monkeypatch.delenv("ML_EN_NUBE", raising=False)
    monkeypatch.delenv("ML_REQUIERE_ACCESO", raising=False)

    app = create_app(bootstrap.build_container(escribir_en_disco=modo_local))
    cliente = TestClient(app)
    cliente.post("/api/materias", json={"nombre": "Bases de Datos"})

    # En modo web puro devuelve 403
    bloqueado = cliente.post(
        "/api/proyectos/vincular",
        json={
            "materia": "Bases de Datos",
            "nombre": "Mi BD",
            "parcial": "general",
            "ruta": str(carpeta_externa),
        },
    )
    assert bloqueado.status_code == 403

    # En modo local acepta una carpeta externa (fuera de carpeta_material) y detecta tipo 'datos'
    monkeypatch.setenv("ML_MODO_LOCAL", "1")
    monkeypatch.setenv("RUTA_OBSIDIAN", str(tmp_path / "obs"))
    (tmp_path / "obs").mkdir()
    ok = cliente.post(
        "/api/proyectos/vincular",
        json={
            "materia": "Bases de Datos",
            "nombre": "Mi BD",
            "parcial": "general",
            "ruta": str(carpeta_externa),
        },
    )
    assert ok.status_code == 200
    proyecto = ok.json()["proyecto"]
    assert proyecto["nombre"] == "Mi BD"
    assert proyecto["tipo"] == "datos"
