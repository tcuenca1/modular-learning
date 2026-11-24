"""Tests de enrutamiento de GEMINI_MODELO_TEXTO vs multimodal y compatibilidad JSON con Gemma."""

from __future__ import annotations

from types import SimpleNamespace

from modular_learning.infrastructure.llm.gemini_adapter import LLM_GeminiAdapter


class _FakeModels:
    def __init__(self, respuestas: list[str | Exception]):
        self._respuestas = list(respuestas)
        self.llamadas: list[dict] = []

    def generate_content(self, *, model, contents, config=None):
        self.llamadas.append({"model": model, "contents": contents, "config": config})
        r = self._respuestas.pop(0)
        if isinstance(r, Exception):
            raise r
        return SimpleNamespace(text=r)


def _adaptador_con_falso(monkeypatch, respuestas, *, modelo_texto="gemma-3-27b-it"):
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    monkeypatch.setenv("GEMINI_MODELO_TEXTO", modelo_texto)
    monkeypatch.setenv("GEMINI_MODELO_RESPALDO", "gemini-2.5-flash-lite")
    adaptador = LLM_GeminiAdapter()
    adaptador._esperas = ()
    fake_models = _FakeModels(respuestas)
    adaptador._cliente = SimpleNamespace(models=fake_models)
    return adaptador, fake_models


def test_modelos_separa_texto_de_multimodal_sin_duplicados(monkeypatch):
    adaptador, _ = _adaptador_con_falso(monkeypatch, [])
    assert adaptador._modelos(solo_texto=True) == [
        "gemma-3-27b-it",
        "gemini-3.5-flash-lite",
        "gemini-2.5-flash-lite",
    ]
    assert adaptador._modelos(solo_texto=False) == [
        "gemini-3.5-flash-lite",
        "gemini-2.5-flash-lite",
    ]


def test_gemma_omite_response_mime_type_y_parsea_json_y_archivos_usan_flash(monkeypatch):
    adaptador, fake = _adaptador_con_falso(
        monkeypatch,
        ['```json\n{"ok": true}\n```', "# Apuntes PDF"],
    )

    datos = adaptador.generar_json_estructurado("Devuelve JSON")
    assert datos == {"ok": True}
    assert fake.llamadas[0]["model"] == "gemma-3-27b-it"
    assert fake.llamadas[0]["config"] is None

    texto = adaptador.generar_texto_con_archivo(
        {"mime_type": "application/pdf", "data": b"%PDF-1.4"}, "Extrae"
    )
    assert texto == "# Apuntes PDF"
    assert fake.llamadas[1]["model"] == "gemini-3.5-flash-lite"


def test_si_modelo_texto_esta_saturado_cae_al_principal(monkeypatch):
    adaptador, fake = _adaptador_con_falso(
        monkeypatch,
        [RuntimeError("503 UNAVAILABLE"), "respuesta desde flash"],
    )

    res = adaptador.generar_texto("Explica OSPF")
    assert res == "respuesta desde flash"
    assert [c["model"] for c in fake.llamadas] == ["gemma-3-27b-it", "gemini-3.5-flash-lite"]
