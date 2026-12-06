"""Tests unitarios para los comandos, alias, `--version`, `config` y `spinner` de la CLI."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from typer.testing import CliRunner

from modular_learning.apps.cli.main import app
from modular_learning.apps.cli.ui.spinner import spinner

runner = CliRunner()


def test_cli_version_y_help():
    res_ver = runner.invoke(app, ["--version"])
    assert res_ver.exit_code == 0
    assert "modular-learning" in res_ver.output

    res_help = runner.invoke(app, ["--help"])
    assert res_help.exit_code == 0
    for cmd in ("tutoria", "silabo", "ingestar", "quiz", "stats", "plugins", "config"):
        assert cmd in res_help.output


@pytest.mark.parametrize(
    ("comando", "modulo"),
    [
        ("tutoria", "init"),
        ("init", "init"),
        ("ingestar", "im"),
        ("im", "im"),
    ],
)
def test_alias_comandos_invocan_su_modulo(monkeypatch, comando, modulo):
    llamado = MagicMock()
    monkeypatch.setattr(f"modular_learning.apps.cli.commands.{modulo}.run", llamado)
    res = runner.invoke(app, [comando])
    assert res.exit_code == 0
    llamado.assert_called_once_with()


@pytest.mark.parametrize("comando", ["silabo", "es"])
def test_silabo_y_alias_es_pasan_ruta_opcional(monkeypatch, comando):
    llamado = MagicMock()
    monkeypatch.setattr("modular_learning.apps.cli.commands.es.run", llamado)

    res_sin_ruta = runner.invoke(app, [comando])
    assert res_sin_ruta.exit_code == 0
    llamado.assert_called_once_with(ruta=None)

    llamado.reset_mock()
    res_con_ruta = runner.invoke(app, [comando, "mi_silabo.pdf"])
    assert res_con_ruta.exit_code == 0
    llamado.assert_called_once_with(ruta="mi_silabo.pdf")


def test_plugins_y_alias_up_pasan_carpeta(monkeypatch, tmp_path):
    llamado = MagicMock()
    monkeypatch.setattr("modular_learning.apps.cli.commands.up.run", llamado)

    for cmd in ("plugins", "up"):
        llamado.reset_mock()
        res = runner.invoke(app, [cmd, "--carpeta", str(tmp_path)])
        assert res.exit_code == 0
        llamado.assert_called_once_with(carpeta=str(tmp_path))


def test_ml_config_muestra_y_guarda_rutas(monkeypatch, tmp_path):
    carpeta_mat = tmp_path / "Estudios"
    carpeta_obs = tmp_path / "Obsidian"
    carpeta_mat.mkdir()
    carpeta_obs.mkdir()

    servicio = MagicMock()
    servicio.obtener_ajustes.return_value = {
        "carpeta_material": str(carpeta_mat),
        "carpeta_material_existe": True,
        "ruta_obsidian": str(carpeta_obs),
        "ruta_obsidian_existe": True,
    }
    servicio.guardar_ajustes.return_value = {
        "carpeta_material": str(carpeta_mat),
        "carpeta_material_existe": True,
        "ruta_obsidian": str(carpeta_obs),
        "ruta_obsidian_existe": True,
    }
    monkeypatch.setattr(
        "modular_learning.apps.cli.commands.config.get_container",
        lambda: SimpleNamespace(configuracion_service=servicio),
    )

    # Lectura sin opciones
    res_ver = runner.invoke(app, ["config"])
    assert res_ver.exit_code == 0
    assert "Configuración local" in res_ver.output
    servicio.guardar_ajustes.assert_not_called()

    # Escritura con opciones
    res_guardar = runner.invoke(
        app,
        ["config", "--material", str(carpeta_mat), "--obsidian", str(carpeta_obs)],
    )
    assert res_guardar.exit_code == 0
    servicio.guardar_ajustes.assert_called_once_with(str(carpeta_mat), str(carpeta_obs))


def test_ml_config_error_ruta_invalida(monkeypatch, tmp_path):
    servicio = MagicMock()
    servicio.obtener_ajustes.return_value = {"carpeta_material": "", "ruta_obsidian": ""}
    servicio.guardar_ajustes.side_effect = FileNotFoundError("La carpeta no existe.")
    monkeypatch.setattr(
        "modular_learning.apps.cli.commands.config.get_container",
        lambda: SimpleNamespace(configuracion_service=servicio),
    )

    res = runner.invoke(app, ["config", "--material", str(tmp_path / "no_existe")])
    assert res.exit_code == 1
    assert "La carpeta no existe." in res.output


def test_spinner_rich_exito_cambio_texto_y_error():
    with spinner("Cargando...") as sp:
        assert sp.text == "Cargando..."

    with spinner("Paso 1") as sp:
        sp.text = "Paso 2"
        assert sp.text == "Paso 2"

    with pytest.raises(RuntimeError, match="fallo"), spinner("Fallando..."):
        raise RuntimeError("fallo")


def test_flujo_interactivo_silabo_sin_argumento(monkeypatch, tmp_path):
    """Comprueba que `ml silabo` sin argumentos pide la ruta en consola y procesa con spinner."""
    archivo = tmp_path / "Redes_Silabo.md"
    archivo.write_text("# Silabo Redes\nClase 1: Fundamentos", encoding="utf-8")

    silabo_srv = MagicMock()
    silabo_srv.sugerir_nombre_materia.return_value = "Redes"
    silabo_srv.procesar_archivo_individual.return_value = {
        "materia": "Redes",
        "total_clases": 1,
        "ruta_salida": str(tmp_path / "redes_cronograma.json"),
    }
    monkeypatch.setattr(
        "modular_learning.apps.cli.commands.es.bootstrap.get_container",
        lambda: SimpleNamespace(silabo_service=silabo_srv),
    )

    # Entrada interactiva: primero la ruta del archivo, luego Enter para aceptar el nombre sugerido
    res = runner.invoke(app, ["silabo"], input=f"{archivo}\n\n")
    assert res.exit_code == 0
    assert "Se extrajeron 1 clases para 'Redes'" in res.output
    silabo_srv.procesar_archivo_individual.assert_called_once_with(str(archivo), "Redes")


def test_flujo_interactivo_ingestar_y_stats(monkeypatch, tmp_path):
    """Comprueba los flujos interactivos de `ml ingestar` (con questionary + spinner) y `ml stats`."""
    ingesta_srv = MagicMock()
    ingesta_srv.escanear_materia.return_value = {
        "existe": True,
        "carpeta": str(tmp_path),
        "total": 1,
        "omitidos": 0,
        "pendientes": [
            {"nombre": "clase1.md", "ruta": str(tmp_path / "clase1.md"), "tipo": "lectura"}
        ],
    }
    ingesta_srv.ingestar_archivo.return_value = {
        "contenido_md": "# Nota generada\nContenido breve.",
        "alineacion": {"clase_asignada": 1, "peso_afinidad": 92},
        "ruta_salida": str(tmp_path / "clase1_Notas.md"),
    }
    materias_srv = MagicMock()
    materias_srv.listar_materias.return_value = ["Redes"]
    telemetria_srv = MagicMock()
    telemetria_srv.obtener_estadisticas.return_value = {
        "total_temas": 4,
        "temas_completados": 2,
        "porcentaje_global": 50.0,
        "materias": {"Redes": {"completados": 2, "total": 4, "porcentaje": 50.0}},
        "plugins_activos": 1,
    }
    contenedor = SimpleNamespace(
        materias_service=materias_srv,
        ingesta_service=ingesta_srv,
        telemetria_service=telemetria_srv,
    )
    monkeypatch.setattr(
        "modular_learning.apps.cli.commands.im.bootstrap.get_container", lambda: contenedor
    )
    monkeypatch.setattr(
        "modular_learning.apps.cli.commands.stats.bootstrap.get_container", lambda: contenedor
    )
    monkeypatch.setattr(
        "modular_learning.apps.cli.commands.im.questionary.select",
        lambda *a, **kw: SimpleNamespace(ask=lambda: "Redes"),
    )

    res_im = runner.invoke(app, ["ingestar"])
    assert res_im.exit_code == 0
    assert "Asignado a Clase 1 (Afinidad: 92%)" in res_im.output
    ingesta_srv.ingestar_archivo.assert_called_once()

    res_stats = runner.invoke(app, ["stats"])
    assert res_stats.exit_code == 0
    assert "50.0%" in res_stats.output
    assert "Redes" in res_stats.output
