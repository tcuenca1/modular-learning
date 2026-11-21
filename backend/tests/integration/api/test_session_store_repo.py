"""`SessionStore` guarda las tutorías con el puerto `SesionesTutoriaRepo` que recibe."""

from __future__ import annotations

from modular_learning.apps.api.session_store import CADUCIDAD_SESION_SEGUNDOS, SessionStore
from modular_learning.core.application.tutoria import SesionTutoria
from tests.unit.application.fake_adapters import InMemorySesionesTutoriaRepo


def _sesion(sid: str = "abc1") -> SesionTutoria:
    return SesionTutoria(sid, "Redes", "OSI", "INTERMEDIO", [{"titulo": "P1"}])


def test_guarda_y_retoma_con_el_repositorio():
    repo = InMemorySesionesTutoriaRepo()
    store = SessionStore(repo, ahora=lambda: 50.0)
    sesion = _sesion()
    store.guardar_sesion("abc1", sesion)
    sesion.registrar_intercambio("duda", "respuesta")
    store.persistir_sesion("abc1")
    assert repo.sesiones["abc1"][1] == 50.0

    otro_arranque = SessionStore(repo, ahora=lambda: 60.0)
    assert otro_arranque.obtener_sesion("abc1") == sesion

    otro_arranque.eliminar_sesion("abc1")
    assert repo.sesiones == {}


def test_el_repositorio_puede_resolverse_al_usarlo():
    repo = InMemorySesionesTutoriaRepo()
    pedidos = []
    store = SessionStore(lambda: pedidos.append(1) or repo)
    assert pedidos == []  # crear el almacén de sesiones no pide el repositorio
    store.guardar_sesion("abc1", _sesion())
    assert "abc1" in repo.sesiones


def test_sin_repositorio_solo_vive_en_memoria():
    store = SessionStore()
    store.guardar_sesion("abc1", _sesion())
    assert store.obtener_sesion("abc1") is not None
    assert SessionStore().obtener_sesion("abc1") is None


def test_caducadas_se_borran_al_iniciar_otra():
    repo = InMemorySesionesTutoriaRepo()
    ahora = [1_000.0]
    store = SessionStore(repo, ahora=lambda: ahora[0])
    store.guardar_sesion("vieja1", _sesion("vieja1"))
    ahora[0] += CADUCIDAD_SESION_SEGUNDOS + 1
    store.guardar_sesion("nueva1", _sesion("nueva1"))
    assert set(repo.sesiones) == {"nueva1"}
    assert store.obtener_sesion("vieja1") is None
