"""P31: los mensajes de error no filtran rutas absolutas del servidor."""

from __future__ import annotations

import logging

from modular_learning.apps.api.errores import (
    MENSAJE_ERROR_INTERNO,
    error_cliente,
    error_interno,
    sin_rutas,
)


def test_sin_rutas_oculta_rutas_posix_y_windows():
    assert sin_rutas("No existe /home/user/datos/x.pdf aquí") == "No existe <ruta> aquí"
    assert sin_rutas("Falla C:\\Users\\yo\\Documentos\\a.pdf") == "Falla <ruta>"
    assert sin_rutas("Falla D:/uni/Redes") == "Falla <ruta>"


def test_sin_rutas_respeta_textos_normales():
    assert sin_rutas("Formato no soportado (.pdf/.docx). y/o algo") == (
        "Formato no soportado (.pdf/.docx). y/o algo"
    )


def test_error_cliente_oculta_rutas_y_registra_el_detalle(caplog):
    with caplog.at_level(logging.WARNING, logger="modular_learning.api"):
        exc = error_cliente(ValueError("No existe /srv/app/datos/x"))
    assert exc.status_code == 400
    assert "/srv" not in exc.detail
    assert "/srv/app/datos/x" in caplog.text


def test_error_interno_es_generico_y_registra_la_traza(caplog):
    with caplog.at_level(logging.ERROR, logger="modular_learning.api"):
        exc = error_interno(RuntimeError("boom en /srv/app/secreto.py"))
    assert exc.status_code == 500
    assert exc.detail == MENSAJE_ERROR_INTERNO
    assert "/srv" not in exc.detail
    assert "/srv/app/secreto.py" in caplog.text


def test_sin_rutas_conserva_el_resto_del_mensaje():
    assert sin_rutas("No pude leer C:\\Users\\ana\\x.pdf porque está dañado.") == (
        "No pude leer <ruta> porque está dañado."
    )
    assert sin_rutas("No existe /home/ana/x.pdf. Súbelo otra vez.") == (
        "No existe <ruta>. Súbelo otra vez."
    )
    assert sin_rutas("Error (en /srv/app/datos/x.json), reintenta") == (
        "Error (en <ruta>), reintenta"
    )


def test_sin_rutas_con_espacios_no_deja_trozos_de_la_ruta():
    assert sin_rutas("Falla C:\\Users\\Ana\\Mis documentos\\x.pdf: revisa el archivo") == (
        "Falla <ruta>: revisa el archivo"
    )
    assert sin_rutas("Falla /home/ana/Mis documentos/x.pdf: revisa") == "Falla <ruta>: revisa"
    assert sin_rutas("Dos: /a/b/c y D:\\x\\y fin") == "Dos: <ruta> y <ruta> fin"


def test_sin_rutas_tapa_carpetas_de_windows_con_varios_espacios():
    # Hallazgo AT-04 de la ronda 3: «Segundo Apellido» quedaba a la vista
    assert sin_rutas(
        "No se pudo leer C:\\Users\\Nombre Segundo Apellido\\Desktop\\x.pdf porque falta"
    ) == ("No se pudo leer <ruta> porque falta")
    assert sin_rutas("Falla C:\\Program Files (x86)\\App\\x.exe.") == "Falla <ruta>."
    assert sin_rutas(
        "[Errno 2] No such file or directory: 'C:\\\\Users\\\\Nombre Segundo Apellido\\\\x.pdf'"
    ) == ("[Errno 2] No such file or directory: '<ruta>'")
    assert "Apellido" not in sin_rutas("Falla /home/Nombre Segundo Apellido/datos/x.json")


def test_sin_rutas_tapa_unc_y_respeta_urls():
    assert sin_rutas("Sin acceso a \\\\servidor\\recurso\\x.pdf hoy") == "Sin acceso a <ruta> hoy"
    assert (
        sin_rutas("Ver https://ejemplo.org/a/b para más") == "Ver https://ejemplo.org/a/b para más"
    )
