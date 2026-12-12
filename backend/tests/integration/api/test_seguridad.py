"""P33: cabeceras de seguridad, validación de Host, documentación de la API y compresión."""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient
from starlette.responses import JSONResponse

from modular_learning import bootstrap
from modular_learning.apps.api.main import RUTA_ESTATICOS, create_app
from modular_learning.apps.api.seguridad import (
    CABECERAS_SEGURIDAD,
    MAX_CUERPO_JSON_BYTES,
    LimiteCuerpo,
    comprobar_arranque,
    hosts_permitidos,
    max_subida_bytes,
)

requiere_build = pytest.mark.skipif(
    not (RUTA_ESTATICOS / "assets").exists(), reason="el frontend no está compilado"
)


@pytest.fixture
def crear_cliente(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path / "data"))

    def _crear() -> TestClient:
        return TestClient(create_app(bootstrap.build_container()))

    return _crear


def test_toda_respuesta_lleva_las_cabeceras_de_seguridad(crear_cliente):
    cliente = crear_cliente()
    for ruta in ("/", "/api/materias", "/api/salud", "/ruta-spa-cualquiera"):
        r = cliente.get(ruta)
        for nombre, valor in CABECERAS_SEGURIDAD.items():
            assert r.headers[nombre] == valor, (ruta, nombre)
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
    assert "strict-transport-security" not in r.headers


def test_csp_permite_lo_que_usa_el_build(crear_cliente):
    csp = crear_cliente().get("/").headers["content-security-policy"]
    assert "script-src 'self'" in csp and "'unsafe-inline'" not in csp.split("style-src")[0]
    # Las fuentes van dentro del build: la política no admite ningún dominio externo
    assert "font-src 'self' data:;" in csp and "https://" not in csp


def test_hsts_solo_en_la_nube(crear_cliente, monkeypatch):
    monkeypatch.setenv("ML_EN_NUBE", "1")
    assert "max-age" in crear_cliente().get("/").headers["strict-transport-security"]


def test_host_no_permitido_da_400_pero_el_healthcheck_pasa(crear_cliente):
    cliente = crear_cliente()
    assert cliente.get("/api/materias", headers={"Host": "evil.example"}).status_code == 400
    assert cliente.get("/", headers={"Host": "evil.example"}).status_code == 400
    assert cliente.get("/api/salud", headers={"Host": "evil.example"}).status_code == 200
    assert cliente.get("/api/materias", headers={"Host": "localhost:8000"}).status_code == 200


def test_hosts_configurables_por_entorno(monkeypatch):
    monkeypatch.setenv("ML_HOSTS_PERMITIDOS", "mi.app, otra.app")
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "svc.onrender.com")
    assert hosts_permitidos() == ["mi.app", "otra.app", "svc.onrender.com"]
    monkeypatch.delenv("ML_HOSTS_PERMITIDOS")
    monkeypatch.delenv("RENDER_EXTERNAL_HOSTNAME")
    assert hosts_permitidos() == ["localhost", "127.0.0.1"]


def test_documentacion_de_la_api_solo_fuera_de_la_nube(crear_cliente, monkeypatch):
    local = crear_cliente()
    assert all(local.get(r).status_code == 200 for r in ("/docs", "/redoc", "/openapi.json"))
    monkeypatch.setenv("ML_EN_NUBE", "1")
    nube = crear_cliente()
    assert all(nube.get(r).status_code == 404 for r in ("/docs", "/redoc", "/openapi.json"))
    assert nube.get("/api/materias").status_code == 200


@requiere_build
def test_assets_comprimidos_y_con_cache_larga(crear_cliente):
    cliente = crear_cliente()
    html = cliente.get("/")
    assert html.headers["cache-control"] == "no-cache"
    js = re.search(r'/assets/[^"]+\.js', html.text).group(0)
    r = cliente.get(js, headers={"Accept-Encoding": "gzip"})
    assert r.status_code == 200
    assert r.headers["content-encoding"] == "gzip"
    assert r.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert "/assets/" not in cliente.get("/api/materias").headers.get("cache-control", "")


def test_los_eventos_sse_no_se_comprimen(app_con_stream):
    r = app_con_stream.get("/api/prueba-sse", headers={"Accept-Encoding": "gzip"})
    assert "content-encoding" not in r.headers
    assert "data: hola" in r.text


@pytest.fixture
def app_con_stream(crear_cliente):
    from fastapi.responses import StreamingResponse
    from fastapi.routing import APIRoute

    cliente = crear_cliente()

    def prueba_sse() -> StreamingResponse:
        return StreamingResponse(iter(["data: hola\n\n" * 200]), media_type="text/event-stream")

    # Antes del comodín de la SPA, que si no respondería 404
    cliente.app.router.routes.insert(0, APIRoute("/api/prueba-sse", prueba_sse))
    return cliente


@pytest.mark.parametrize(
    "ruta",
    [
        "/%2e%2e/%2e%2e/%2e%2e/%2e%2e/%2e%2e/pyproject.toml",
        "/..%2f..%2f..%2f..%2f..%2fpyproject.toml",
        "/assets/../../../../../pyproject.toml",
    ],
)
def test_la_web_estatica_no_sirve_archivos_fuera_de_static(crear_cliente, ruta):
    r = crear_cliente().get(ruta)
    assert "[build-system]" not in r.text and "setuptools" not in r.text


def test_las_respuestas_de_la_api_no_se_guardan_en_cache(crear_cliente):
    cliente = crear_cliente()
    assert cliente.get("/api/materias").headers["cache-control"] == "no-store"
    assert cliente.get("/api/salud").headers["cache-control"] == "no-store"
    assert "no-store" not in cliente.get("/").headers["cache-control"]  # la web estática sí cachea


def test_la_documentacion_tampoco_se_publica_con_login(crear_cliente, monkeypatch):
    monkeypatch.setenv("ML_REQUIERE_ACCESO", "1")
    monkeypatch.setenv("ML_CONTRASENA", "clave-del-administrador-1")
    con_login = crear_cliente()
    assert all(con_login.get(r).status_code == 404 for r in ("/docs", "/redoc", "/openapi.json"))


@pytest.mark.parametrize(
    ("cabeceras", "estado"),
    [
        ({}, 200),  # CLI, scripts y pruebas: sin cabeceras de navegador
        ({"Sec-Fetch-Site": "same-origin"}, 200),
        ({"Sec-Fetch-Site": "none"}, 200),  # el usuario escribió la dirección
        ({"Sec-Fetch-Site": "cross-site"}, 403),
        ({"Sec-Fetch-Site": "same-site"}, 403),  # otro puerto u otro subdominio
        ({"Origin": "http://testserver"}, 200),
        ({"Origin": "https://otra.web"}, 403),
    ],
)
def test_la_api_rechaza_peticiones_de_otro_sitio(crear_cliente, cabeceras, estado):
    cliente = crear_cliente()
    assert cliente.get("/api/materias", headers=cabeceras).status_code == estado


def test_otro_sitio_no_puede_guardar_ni_lanzar_ingestas(crear_cliente):
    cliente = crear_cliente()
    ajena = {"Origin": "https://otra.web"}
    r = cliente.post(
        "/api/config", json={"carpeta_material": "x", "ruta_obsidian": "y"}, headers=ajena
    )
    assert r.status_code == 403
    assert "otro sitio" in r.json()["detail"]
    # El healthcheck y la web estática no se ven afectados
    assert cliente.get("/api/salud", headers=ajena).status_code == 200
    assert cliente.get("/", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 200


def test_un_cuerpo_json_enorme_da_413(crear_cliente):
    cliente = crear_cliente()
    enorme = {"carpeta_material": "x" * (MAX_CUERPO_JSON_BYTES + 10), "ruta_obsidian": "y"}
    r = cliente.post("/api/config", json=enorme)
    assert r.status_code == 413
    assert "tamaño máximo" in r.json()["detail"]


def test_una_subida_mayor_que_el_tope_da_413(crear_cliente, monkeypatch):
    monkeypatch.setenv("ML_MAX_SUBIDA_MB", "1")
    cliente = crear_cliente()
    archivo = {"archivo": ("silabo.pdf", b"0" * (2 * 1024 * 1024), "application/pdf")}
    r = cliente.post("/api/silabo/extraer", files=archivo, data={"materia": "Redes"})
    assert r.status_code == 413
    assert "1 MB" in r.json()["detail"]


def test_el_tope_tambien_corta_un_cuerpo_sin_content_length():
    async def app(scope, receive, send):  # lee todo el cuerpo, como haría un endpoint
        while (await receive()).get("more_body"):
            pass
        await JSONResponse({"ok": True})(scope, receive, send)

    def trozos():
        for _ in range(4):
            yield b"0" * 1024

    cliente = TestClient(LimiteCuerpo(app, max_subida=2048))
    cabeceras = {"Content-Type": "multipart/form-data; boundary=x"}
    assert cliente.post("/x", content=trozos(), headers=cabeceras).status_code == 413
    assert cliente.post("/x", content=b"0" * 100, headers=cabeceras).status_code == 200


def test_max_subida_ignora_valores_invalidos(monkeypatch):
    monkeypatch.setenv("ML_MAX_SUBIDA_MB", "muchos")
    assert max_subida_bytes() == 25 * 1024 * 1024
    monkeypatch.setenv("ML_MAX_SUBIDA_MB", "-3")
    assert max_subida_bytes() == 25 * 1024 * 1024
    monkeypatch.setenv("ML_MAX_SUBIDA_MB", "5")
    assert max_subida_bytes() == 5 * 1024 * 1024


def test_no_arranca_expuesto_a_la_red_sin_login(monkeypatch):
    monkeypatch.delenv("ML_ACEPTO_SIN_LOGIN", raising=False)
    comprobar_arranque("127.0.0.1", con_login=False)
    comprobar_arranque("localhost", con_login=False)
    comprobar_arranque("0.0.0.0", con_login=True)
    with pytest.raises(SystemExit, match="sin login"):
        comprobar_arranque("0.0.0.0", con_login=False)
    monkeypatch.setenv("ML_ACEPTO_SIN_LOGIN", "1")
    comprobar_arranque("0.0.0.0", con_login=False)


def test_la_configuracion_avisa_si_falta_la_clave_de_la_ia(crear_cliente, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert crear_cliente().get("/api/config").json()["ia_configurada"] is False
    monkeypatch.setenv("GEMINI_API_KEY", "tu_api_key_aqui")  # el texto de la plantilla no cuenta
    assert crear_cliente().get("/api/config").json()["ia_configurada"] is False
    monkeypatch.setenv("GEMINI_API_KEY", "una-clave-real")
    assert crear_cliente().get("/api/config").json()["ia_configurada"] is True


def test_en_la_nube_las_rutas_del_servidor_se_reducen_a_su_ultimo_tramo(monkeypatch):
    from modular_learning.apps.api.seguridad import sin_rutas_del_servidor

    datos = {
        "nombre": "Web",
        "carpeta": "/app/data/material/Redes/",
        "ruta_origen": r"C:\material\Redes\Proyecto",
        "ruta_nota_obsidian": "/app/boveda/Redes/Proyecto.md",
        "otro": "/no/se/toca",
    }
    # Solo en modo local explícito (sin nube ni cuentas) se conservan rutas completas
    monkeypatch.delenv("ML_EN_NUBE", raising=False)
    monkeypatch.delenv("ML_REQUIERE_ACCESO", raising=False)
    monkeypatch.setenv("ML_MODO_LOCAL", "1")
    assert sin_rutas_del_servidor(datos) == datos

    # En modo web puro (sin ML_MODO_LOCAL) también se ocultan rutas del servidor
    monkeypatch.delenv("ML_MODO_LOCAL", raising=False)
    limpio_web = sin_rutas_del_servidor(datos)
    assert limpio_web["carpeta"] == "Redes"
    assert limpio_web["ruta_origen"] == "Proyecto"
    assert limpio_web["ruta_nota_obsidian"] == "Proyecto.md"
    assert limpio_web["otro"] == "/no/se/toca"

    # En la nube siempre se ocultan, incluso si ML_MODO_LOCAL=1
    monkeypatch.setenv("ML_MODO_LOCAL", "1")
    monkeypatch.setenv("ML_EN_NUBE", "1")
    limpio = sin_rutas_del_servidor(datos)
    assert limpio["carpeta"] == "Redes"
    assert limpio["ruta_origen"] == "Proyecto"
    assert limpio["ruta_nota_obsidian"] == "Proyecto.md"
    assert limpio["otro"] == "/no/se/toca" and datos["carpeta"].startswith("/app")


def test_robots_y_sitemap_usan_origen_publico_y_no_exigen_sesion(crear_cliente, monkeypatch):
    monkeypatch.setenv("ML_HOSTS_PERMITIDOS", "modular-learning.onrender.com,localhost")
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://modular-learning.onrender.com/")
    cliente = crear_cliente()

    robots = cliente.get("/robots.txt", headers={"Host": "modular-learning.onrender.com"})
    assert robots.status_code == 200
    assert "text/plain" in robots.headers["content-type"]

    portada = cliente.get("/", headers={"Host": "modular-learning.onrender.com"})
    assert portada.status_code == 200
    if 'property="og:image"' in portada.text:
        assert (
            'content="https://modular-learning.onrender.com/portada/og-social.png"' in portada.text
        )
        assert 'content="https://modular-learning.onrender.com/"' in portada.text
        assert "<title>Modular Learning</title>" in portada.text
    assert "Disallow: /api/" in robots.text
    assert "Disallow: /entrar" in robots.text
    assert "Sitemap: https://modular-learning.onrender.com/sitemap.xml" in robots.text

    sitemap = cliente.get("/sitemap.xml", headers={"Host": "modular-learning.onrender.com"})
    assert sitemap.status_code == 200
    assert "application/xml" in sitemap.headers["content-type"]
    assert "<loc>https://modular-learning.onrender.com/</loc>" in sitemap.text


def test_sitemap_usa_https_con_x_forwarded_proto_sin_render_url(crear_cliente, monkeypatch):
    monkeypatch.delenv("RENDER_EXTERNAL_URL", raising=False)
    monkeypatch.setenv("ML_HOSTS_PERMITIDOS", "estudio.ejemplo.com")
    cliente = crear_cliente()

    sitemap = cliente.get(
        "/sitemap.xml",
        headers={"Host": "estudio.ejemplo.com", "X-Forwarded-Proto": "https"},
    )
    assert sitemap.status_code == 200
    assert "<loc>https://estudio.ejemplo.com/</loc>" in sitemap.text
