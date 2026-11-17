"""Sesiones revocables, IP real tras proxies y registro de actividad del administrador."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from modular_learning import bootstrap
from modular_learning.apps.api.actividad import accion_de, resumir_agente
from modular_learning.apps.api.main import create_app
from modular_learning.apps.api.seguridad import ip_cliente
from modular_learning.infrastructure.persistence.actividad import RegistroActividad
from modular_learning.infrastructure.persistence.almacen import AlmacenArchivos

ADMIN, CLAVE_ADMIN = "estudiante", "clave-del-administrador-1"
ANA, CLAVE_ANA = "ana@correo.com", "clave-de-ana-12345"
CHROME = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/140.0 Safari/537.36"


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("ML_REQUIERE_ACCESO", "1")
    monkeypatch.setenv("ML_USUARIO", ADMIN)
    monkeypatch.setenv("ML_CONTRASENA", CLAVE_ADMIN)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("ML_PROXIES_CONFIABLES", raising=False)
    monkeypatch.delenv("ML_EN_NUBE", raising=False)
    return tmp_path


@pytest.fixture
def app(entorno):
    return create_app(bootstrap.build_container())


def _cliente(app) -> TestClient:
    c = TestClient(app, headers={"user-agent": CHROME})
    c.__enter__()
    return c


def _entrar(c: TestClient, correo: str, clave: str):
    return c.post("/api/auth/login", json={"correo": correo, "contrasena": clave})


# ----------------------------------------------------------------------------- IP real
@pytest.mark.parametrize(
    ("proxies", "cabecera", "esperada"),
    [
        ("0", "1.1.1.1, 2.2.2.2", "9.9.9.9"),  # sin proxies: la conexión directa
        ("1", "1.1.1.1", "1.1.1.1"),
        ("1", "6.6.6.6, 1.1.1.1", "1.1.1.1"),  # lo que añade el visitante no cuenta
        ("2", "6.6.6.6, 1.1.1.1, 10.0.0.2", "1.1.1.1"),
        ("3", "1.1.1.1", "1.1.1.1"),
        ("1", "", "9.9.9.9"),
    ],
)
def test_ip_del_visitante_segun_los_proxies(monkeypatch, proxies, cabecera, esperada):
    monkeypatch.setenv("ML_PROXIES_CONFIABLES", proxies)
    assert ip_cliente(cabecera, "9.9.9.9") == esperada


def test_por_defecto_un_proxy_en_la_nube_y_ninguno_en_local(monkeypatch):
    monkeypatch.delenv("ML_PROXIES_CONFIABLES", raising=False)
    monkeypatch.delenv("ML_EN_NUBE", raising=False)
    assert ip_cliente("1.1.1.1", "9.9.9.9") == "9.9.9.9"
    monkeypatch.setenv("ML_EN_NUBE", "1")
    assert ip_cliente("6.6.6.6, 1.1.1.1", "9.9.9.9") == "1.1.1.1"


def test_resumen_del_navegador():
    assert resumir_agente(CHROME) == "Chrome en Windows"
    assert resumir_agente("Mozilla/5.0 (Android 14) Firefox/130.0") == "Firefox en Android"
    assert resumir_agente("") == "Navegador desconocido"


def test_acciones_que_se_cuentan():
    assert accion_de("POST", "/api/tutoria/iniciar") == "Tutorías iniciadas"
    assert accion_de("POST", "/api/tutoria/abc/finalizar") == "Tutorías terminadas"
    assert accion_de("GET", "/api/quiz/generar") == "Cuestionarios"
    assert accion_de("GET", "/api/materias") is None


# ----------------------------------------------------------------------------- sesiones por API
def test_salir_anula_la_cookie_aunque_alguien_la_haya_copiado(app):
    c = _cliente(app)
    assert _entrar(c, ADMIN, CLAVE_ADMIN).status_code == 200
    copia = c.cookies.get("ml_sesion")
    assert c.post("/api/auth/logout").status_code == 200

    otro = _cliente(app)
    otro.cookies.set("ml_sesion", copia)
    assert otro.get("/api/materias").status_code == 401


def test_ver_y_cerrar_mis_sesiones(app):
    portatil, movil = _cliente(app), _cliente(app)
    _entrar(portatil, ADMIN, CLAVE_ADMIN)
    _entrar(movil, ADMIN, CLAVE_ADMIN)

    sesiones = portatil.get("/api/auth/sesiones").json()["sesiones"]
    assert len(sesiones) == 2
    assert [s["actual"] for s in sesiones].count(True) == 1
    assert all(s["agente"] == "Chrome en Windows" for s in sesiones)

    del_movil = next(s["id"] for s in sesiones if not s["actual"])
    assert portatil.delete(f"/api/auth/sesiones/{del_movil}").status_code == 200
    assert movil.get("/api/materias").status_code == 401
    assert portatil.get("/api/materias").status_code == 200
    assert portatil.delete(f"/api/auth/sesiones/{del_movil}").status_code == 404

    _entrar(movil, ADMIN, CLAVE_ADMIN)
    assert portatil.post("/api/auth/sesiones/cerrar-otras").json() == {"cerradas": 1}
    assert movil.get("/api/materias").status_code == 401


# ----------------------------------------------------------------------------- actividad
def test_el_administrador_ve_accesos_acciones_y_visitas(app):
    visitante = TestClient(app)
    visitante.get("/")
    visitante.get("/entrar")

    admin = _cliente(app)
    _entrar(admin, ADMIN, "clave-equivocada-1")
    _entrar(admin, ADMIN, CLAVE_ADMIN)
    admin.get("/")  # con sesión no cuenta como visita
    admin.post("/api/auth/usuarios", json={"correo": ANA, "nombre": "Ana", "contrasena": CLAVE_ANA})
    admin.post("/api/materias", json={"nombre": "Redes"})

    ana = _cliente(app)
    _entrar(ana, ANA, CLAVE_ANA)
    assert ana.get("/api/auth/actividad").status_code == 403

    hoy = admin.get("/api/auth/actividad").json()["dias"][0]
    assert hoy["fecha"] == datetime.now(timezone.utc).date().isoformat()
    assert hoy["visitas"] == 2
    tipos = [e["tipo"] for e in hoy["eventos"]]
    assert tipos == ["acceso", "acceso", "acceso_fallido"]  # del más reciente al más antiguo
    assert hoy["eventos"][0]["correo"] == ANA
    assert hoy["eventos"][0]["detalle"] == "Chrome en Windows"
    assert hoy["eventos"][0]["origen"] == "testclient"
    resumen = {r["correo"]: r["acciones"] for r in hoy["resumen"]}
    assert resumen[ADMIN] == {"Asignaturas creadas": 1}


def test_los_dias_viejos_se_borran(tmp_path):
    almacen = AlmacenArchivos(str(tmp_path))
    instante = [datetime(2026, 1, 1, tzinfo=timezone.utc)]
    registro = RegistroActividad(lambda: almacen, lambda: instante[0])
    registro.visita()
    instante[0] += timedelta(days=31)
    registro.visita()
    assert almacen.listar("auth/actividad/") == ["auth/actividad/2026-02-01.json"]
    dias = registro.dias(3)
    assert [d["visitas"] for d in dias] == [1, 0, 0]
