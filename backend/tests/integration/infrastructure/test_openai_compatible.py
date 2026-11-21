"""
Adaptador compatible con OpenAI contra un servidor simulado en 127.0.0.1: no sale a internet ni
usa claves reales.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest

from modular_learning.core.ports.llm import LLMNoDisponible
from modular_learning.infrastructure.llm import gestor_llm
from modular_learning.infrastructure.llm.openai_compatible import (
    MENSAJE_SIN_CONFIGURAR,
    LLMOpenAICompatible,
    mensajes_chat,
)

CLAVE_FALSA = "clave-de-prueba-no-real"


class _Servidor:
    """Responde según un guion: cada elemento es (estado, cuerpo, cabeceras) o un SSE."""

    def __init__(self) -> None:
        self.guion: list[tuple[int, Any, dict[str, str]]] = []
        self.peticiones: list[dict[str, Any]] = []
        servidor = self

        class Manejador(BaseHTTPRequestHandler):
            def log_message(self, *_args):  # silencio en los tests
                pass

            def do_POST(self):
                largo = int(self.headers.get("Content-Length", 0))
                servidor.peticiones.append(
                    {
                        "ruta": self.path,
                        "cabeceras": dict(self.headers),
                        "cuerpo": json.loads(self.rfile.read(largo)),
                    }
                )
                estado, cuerpo, cabeceras = servidor.guion.pop(0)
                self.send_response(estado)
                for k, v in cabeceras.items():
                    self.send_header(k, v)
                if isinstance(cuerpo, list):  # streaming: lista de trozos de texto
                    self.send_header("Content-Type", "text/event-stream")
                    self.end_headers()
                    for trozo in cuerpo:
                        evento = {"choices": [{"delta": {"content": trozo}}]}
                        self.wfile.write(f"data: {json.dumps(evento)}\n\n".encode())
                    self.wfile.write(b"data: [DONE]\n\n")
                    return
                datos = json.dumps(cuerpo).encode()
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(datos)))
                self.end_headers()
                self.wfile.write(datos)

        self._http = ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
        self.url = f"http://127.0.0.1:{self._http.server_address[1]}/v1"
        threading.Thread(
            target=self._http.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
        ).start()

    def responder(self, estado: int = 200, cuerpo: Any = None, **cabeceras: str) -> None:
        self.guion.append((estado, cuerpo, {k.replace("_", "-"): v for k, v in cabeceras.items()}))

    def texto(self, contenido: str) -> None:
        self.responder(200, {"choices": [{"message": {"content": contenido}}]})

    def cerrar(self) -> None:
        self._http.shutdown()
        self._http.server_close()


@pytest.fixture
def servidor():
    s = _Servidor()
    yield s
    s.cerrar()


@pytest.fixture
def entorno(monkeypatch, servidor):
    for var in ("OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL", "OPENAI_MODELO_RESPALDO"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("OPENAI_BASE_URL", servidor.url)
    monkeypatch.setenv("OPENAI_API_KEY", CLAVE_FALSA)
    monkeypatch.setenv("OPENAI_MODEL", "modelo-principal")
    return monkeypatch


def _adaptador() -> tuple[LLMOpenAICompatible, list[float]]:
    esperas: list[float] = []
    llm = LLMOpenAICompatible()
    llm._dormir = esperas.append
    return llm, esperas


def test_texto_con_historial(entorno, servidor):
    servidor.texto("Hola")
    llm, _ = _adaptador()
    historial = [
        {"role": "user", "parts": ["¿Qué es una subred?"]},
        {"role": "model", "parts": ["Una división de la red."]},
    ]
    assert llm.generar_texto("¿Y la máscara?", contexto_previo=historial) == "Hola"
    peticion = servidor.peticiones[0]
    assert peticion["ruta"] == "/v1/chat/completions"
    assert peticion["cabeceras"]["Authorization"] == f"Bearer {CLAVE_FALSA}"
    assert peticion["cuerpo"]["model"] == "modelo-principal"
    assert peticion["cuerpo"]["messages"] == [
        {"role": "user", "content": "¿Qué es una subred?"},
        {"role": "assistant", "content": "Una división de la red."},
        {"role": "user", "content": "¿Y la máscara?"},
    ]


def test_json_estructurado(entorno, servidor):
    servidor.texto('```json\n{"pasos": [{"titulo": "Uno"}]}\n```')
    llm, _ = _adaptador()
    assert llm.generar_json_estructurado("dame JSON") == {"pasos": [{"titulo": "Uno"}]}
    assert servidor.peticiones[0]["cuerpo"]["response_format"] == {"type": "json_object"}


def test_json_invalido_es_un_error_claro(entorno, servidor):
    servidor.texto("no es json")
    llm, _ = _adaptador()
    with pytest.raises(RuntimeError, match="JSON válido"):
        llm.generar_json_estructurado("dame JSON")


def test_stream(entorno, servidor):
    servidor.responder(200, ["Hola ", "mundo"])
    llm, _ = _adaptador()
    assert "".join(llm.generar_respuesta_stream("explica")) == "Hola mundo"
    assert servidor.peticiones[0]["cuerpo"]["stream"] is True


def test_reintenta_un_fallo_pasajero(entorno, servidor):
    servidor.responder(503, {"error": {"message": "saturado"}})
    servidor.texto("ya")
    llm, esperas = _adaptador()
    assert llm.generar_texto("hola") == "ya"
    assert esperas == [1.5]


def test_limite_respeta_retry_after(entorno, servidor):
    servidor.responder(429, {"error": {"message": "despacio"}}, Retry_After="2")
    servidor.texto("ya")
    llm, esperas = _adaptador()
    assert llm.generar_texto("hola") == "ya"
    assert esperas == [2.0]


def test_pasa_al_modelo_de_respaldo(entorno, servidor):
    entorno.setenv("OPENAI_MODELO_RESPALDO", "modelo-respaldo")
    for _ in range(4):
        servidor.responder(503, {"error": {"message": "saturado"}})
    servidor.texto("del respaldo")
    llm, esperas = _adaptador()
    assert llm.generar_texto("hola") == "del respaldo"
    assert [p["cuerpo"]["model"] for p in servidor.peticiones] == ["modelo-principal"] * 4 + [
        "modelo-respaldo"
    ]
    assert esperas == [1.5, 3.0, 6.0]


def test_saturado_sin_respaldo_avisa_al_estudiante(entorno, servidor):
    for _ in range(4):
        servidor.responder(503, {"error": {"message": "saturado"}})
    llm, _ = _adaptador()
    with pytest.raises(LLMNoDisponible):
        llm.generar_texto("hola")


def test_error_no_pasajero_no_se_reintenta_ni_muestra_la_clave(entorno, servidor):
    servidor.responder(401, {"error": {"message": "Incorrect API key provided"}})
    llm, esperas = _adaptador()
    with pytest.raises(RuntimeError) as e:
        llm.generar_texto("hola")
    assert "401" in str(e.value) and CLAVE_FALSA not in str(e.value)
    assert esperas == [] and len(servidor.peticiones) == 1


def test_sin_clave_con_la_url_de_openai_no_llama(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    llamadas: list[Any] = []
    llm = LLMOpenAICompatible(abrir=lambda *a, **k: llamadas.append(a))
    with pytest.raises(LLMNoDisponible, match="OPENAI_API_KEY"):
        llm.generar_texto("hola")
    assert str(LLMNoDisponible(MENSAJE_SIN_CONFIGURAR))
    assert llamadas == []


def test_servidor_local_sin_clave_no_envia_authorization(entorno, servidor):
    entorno.delenv("OPENAI_API_KEY")
    servidor.texto("desde Ollama")
    llm, _ = _adaptador()
    assert llm.generar_texto("hola") == "desde Ollama"
    assert "Authorization" not in servidor.peticiones[0]["cabeceras"]


def test_imagen_va_como_image_url(entorno, servidor):
    servidor.texto("una gráfica")
    llm, _ = _adaptador()
    llm.generar_texto_con_archivo({"mime_type": "image/png", "data": b"\x89PNG"}, "describe")
    partes = servidor.peticiones[0]["cuerpo"]["messages"][0]["content"]
    assert partes[0] == {"type": "text", "text": "describe"}
    assert partes[1]["image_url"]["url"].startswith("data:image/png;base64,")


def test_pdf_va_como_texto(entorno, servidor, tmp_path):
    import pymupdf

    ruta = tmp_path / "apunte.pdf"
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "Mascara de subred 255.255.255.0")
    doc.save(ruta)
    servidor.texto("resumen")
    llm, _ = _adaptador()
    llm.generar_texto_con_archivo({"mime_type": "application/pdf", "path": str(ruta)}, "resume")
    contenido = servidor.peticiones[0]["cuerpo"]["messages"][0]["content"]
    assert contenido.startswith("resume") and "255.255.255.0" in contenido


def test_stream_cortado_a_mitad_pide_reintentar(entorno):
    class _Corte:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def __iter__(self):
            yield b'data: {"choices": [{"delta": {"content": "Hola"}}]}\n'
            raise ConnectionResetError("cortado")

    llm = LLMOpenAICompatible(abrir=lambda *a, **k: _Corte())
    flujo = llm.generar_respuesta_stream("explica")
    assert next(flujo) == "Hola"
    with pytest.raises(LLMNoDisponible, match="Reintentar"):
        next(flujo)


def test_mensajes_chat_admite_content_y_partes_dict():
    assert mensajes_chat("p", [{"role": "system", "content": "s"}, {"parts": [{"text": "t"}]}]) == [
        {"role": "system", "content": "s"},
        {"role": "user", "content": "t"},
        {"role": "user", "content": "p"},
    ]


# ----------------------------------------------------------------------------- elección
def test_gemini_es_el_proveedor_por_defecto(monkeypatch):
    monkeypatch.delenv("ML_PROVEEDOR_IA", raising=False)
    from modular_learning.infrastructure.llm.gemini_adapter import LLM_GeminiAdapter

    assert gestor_llm.proveedor_ia() == "gemini"
    assert isinstance(gestor_llm.obtener_llm(), LLM_GeminiAdapter)


def test_openai_se_elige_por_entorno(entorno):
    entorno.setenv("ML_PROVEEDOR_IA", " OpenAI ")
    assert isinstance(gestor_llm.obtener_llm(), LLMOpenAICompatible)
    assert gestor_llm.ia_configurada() is True


def test_proveedor_desconocido_falla_al_arrancar(monkeypatch):
    monkeypatch.setenv("ML_PROVEEDOR_IA", "otro")
    with pytest.raises(ValueError, match="ML_PROVEEDOR_IA"):
        gestor_llm.obtener_llm()


def test_la_api_dice_que_proveedor_usa(entorno, servidor, tmp_path):
    from fastapi.testclient import TestClient

    from modular_learning import bootstrap
    from modular_learning.apps.api.main import create_app

    entorno.chdir(tmp_path)
    entorno.setenv("ML_DATA_DIR", str(tmp_path / "data"))
    entorno.delenv("ML_REQUIERE_ACCESO", raising=False)
    entorno.setenv("ML_PROVEEDOR_IA", "openai")
    contenedor = bootstrap.build_container()
    datos = TestClient(create_app(contenedor)).get("/api/config").json()
    assert datos["proveedor_ia"] == "openai" and datos["ia_configurada"] is True
    # La cuota por cuenta envuelve también a este proveedor, y la consulta llega al simulado
    servidor.texto("hola desde el simulado")
    assert contenedor.tutoria_service.llm.generar_texto("hola") == "hola desde el simulado"


def test_un_proveedor_mal_escrito_detiene_el_arranque(monkeypatch):
    # Hallazgo QA-03 de la ronda 3: antes arrancaba y toda la API respondía 500
    from modular_learning.apps.api import main

    monkeypatch.setenv("ML_PROVEEDOR_IA", "claude")
    with pytest.raises(SystemExit, match="ML_PROVEEDOR_IA"):
        main.comprobar_proveedor_ia()
    llamadas: list[object] = []
    monkeypatch.setattr("uvicorn.run", lambda *a, **k: llamadas.append(a))
    with pytest.raises(SystemExit):
        main.run()
    assert llamadas == []
    monkeypatch.setenv("ML_PROVEEDOR_IA", "openai")
    main.comprobar_proveedor_ia()


def test_no_sigue_redirecciones_ni_reenvia_la_clave(entorno, servidor):
    # Hallazgo AT-03 de la ronda 3: urlopen seguía la 302 conservando Authorization
    destino = _Servidor()
    try:
        destino.texto("no debería llegar aquí")
        servidor.responder(302, {}, Location=f"{destino.url}/chat/completions")
        llm, _ = _adaptador()
        with pytest.raises(RuntimeError, match="302"):
            llm.generar_texto("hola")
        assert destino.peticiones == []
    finally:
        destino.cerrar()


@pytest.mark.parametrize("valor", ["-5", "nan", "inf", "abc"])
def test_retry_after_raro_no_rompe_la_llamada(entorno, servidor, valor):
    # Hallazgo AT-09 de la ronda 3: «-5» o «nan» hacían fallar con ValueError
    servidor.responder(429, {"error": {"message": "despacio"}}, Retry_After=valor)
    servidor.texto("ya")
    llm, esperas = _adaptador()
    assert llm.generar_texto("hola") == "ya"
    assert len(esperas) == 1 and 0 < esperas[0] <= 60


def test_la_clave_no_aparece_aunque_el_proveedor_la_repita(entorno, servidor, caplog):
    # Hallazgo AT-10 de la ronda 3
    servidor.responder(401, {"error": {"message": f"Clave {CLAVE_FALSA} no válida"}})
    llm, _ = _adaptador()
    with pytest.raises(RuntimeError) as e:
        llm.generar_texto("hola")
    assert CLAVE_FALSA not in str(e.value)
    assert CLAVE_FALSA not in caplog.text


def test_servidor_de_ia_apagado_lo_dice(entorno, monkeypatch):
    # Hallazgo QA-09 de la ronda 3: un Ollama apagado se anunciaba como «saturado»
    monkeypatch.setenv("OPENAI_BASE_URL", "http://127.0.0.1:9/v1")  # puerto cerrado
    llm, _ = _adaptador()
    with pytest.raises(LLMNoDisponible, match="No se puede conectar"):
        llm.generar_texto("hola")


def test_respuesta_enorme_se_rechaza(entorno, servidor, monkeypatch):
    from modular_learning.infrastructure.llm import openai_compatible

    monkeypatch.setattr(openai_compatible, "TAMANO_MAXIMO_RESPUESTA", 1000)
    servidor.texto("x" * 5000)
    llm, _ = _adaptador()
    with pytest.raises(RuntimeError, match="demasiado grande"):
        llm.generar_texto("hola")
