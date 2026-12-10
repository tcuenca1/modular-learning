"""Router de configuración del sistema."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request

from modular_learning import settings
from modular_learning.apps.api.dependencies import get_configuracion_service
from modular_learning.apps.api.errores import error_cliente, error_interno
from modular_learning.apps.api.schemas import AvisosVistos, GuardarConfig, GuardarConfigIA
from modular_learning.apps.api.seguridad import en_nube, modo_local
from modular_learning.apps.desktop.actualizador import (
    comprobar_actualizacion,
    descargar_y_verificar_instalador,
    lanzar_instalador,
)
from modular_learning.core.application.configuracion import ConfiguracionService
from modular_learning.infrastructure.llm.cuota import ContadorUsoIA
from modular_learning.infrastructure.llm.gestor_llm import ia_configurada, proveedor_ia
from modular_learning.infrastructure.persistence.almacen import (
    almacen_por_defecto,
)
from modular_learning.infrastructure.persistence.respaldos import (
    avisos_de_datos,
    marcar_avisos_vistos,
)

router = APIRouter(prefix="/api/config", tags=["config"])


@router.get("")
def obtener_configuracion(
    servicio: Annotated[ConfiguracionService, Depends(get_configuracion_service)],
) -> dict[str, Any]:
    datos = dict(servicio.obtener_ajustes())
    datos["en_nube"] = en_nube()
    datos["modo_local"] = modo_local()
    # Sin clave la web funciona, pero tutoría, quiz, ingesta y sílabos no (la web lo avisa)
    datos["ia_configurada"] = ia_configurada()
    datos["proveedor_ia"] = proveedor_ia()
    # Con cuentas: consultas de IA usadas hoy y tope diario (None si no hay cuota)
    datos["cuota_ia"] = ContadorUsoIA().estado()
    if not datos["modo_local"]:
        # En modo web puro las rutas son del servidor, no del equipo del usuario: no se exponen
        datos["carpeta_material"] = ""
        datos["ruta_obsidian"] = ""
    return datos


@router.get("/avisos-datos")
def listar_avisos_de_datos() -> dict[str, list[dict[str, Any]]]:
    """Documentos que no se pudieron leer y de los que se guardó una copia (aún sin ver)."""
    return {"avisos": avisos_de_datos(almacen_por_defecto())}


@router.post("/avisos-datos/vistos")
def marcar_avisos_de_datos_vistos(body: AvisosVistos) -> dict[str, list[dict[str, Any]]]:
    """El usuario ya leyó esos avisos: dejan de mostrarse (las copias se conservan)."""
    almacen = almacen_por_defecto()
    marcar_avisos_vistos(almacen, body.respaldos)
    return {"avisos": avisos_de_datos(almacen)}


@router.post("")
def guardar_configuracion(
    body: GuardarConfig,
    servicio: Annotated[ConfiguracionService, Depends(get_configuracion_service)],
) -> dict[str, Any]:
    if not modo_local():
        # Solo en modo local (ML_MODO_LOCAL=1 sin nube ni cuentas) se configuran rutas de disco
        raise HTTPException(
            403,
            "Las carpetas locales solo están disponibles en modo escritorio/local.",
        )
    try:
        return servicio.guardar_ajustes(body.carpeta_material, body.ruta_obsidian)
    except (FileNotFoundError, ValueError) as e:
        raise error_cliente(e) from e
    except Exception as e:
        raise error_interno(e) from e


def _escribir_env_local(ruta_env: Path, valores: dict[str, str]) -> None:
    """Actualiza o añade claves en `<ML_DATA_DIR>/.env` preservando otras líneas."""
    ruta_env.parent.mkdir(parents=True, exist_ok=True)
    lineas_existentes: list[str] = []
    if ruta_env.is_file():
        lineas_existentes = ruta_env.read_text(encoding="utf-8").splitlines()

    pendientes = dict(valores)
    salida: list[str] = []
    for linea in lineas_existentes:
        limpia = linea.strip()
        if limpia and not limpia.startswith("#") and "=" in limpia:
            clave = limpia.split("=", 1)[0].strip()
            if clave in pendientes:
                valor = pendientes.pop(clave)
                if valor:
                    salida.append(f"{clave}={valor}")
                continue
        salida.append(linea)

    for clave, valor in pendientes.items():
        if valor:
            salida.append(f"{clave}={valor}")

    ruta_env.write_text("\n".join(salida) + "\n", encoding="utf-8")
    if os.name != "nt":
        try:
            os.chmod(ruta_env, 0o600)
        except OSError:
            pass


@router.post("/ia")
def guardar_configuracion_ia(
    body: GuardarConfigIA,
    request: Request,
) -> dict[str, Any]:
    """Guarda proveedor y clave de IA en `<ML_DATA_DIR>/.env` (solo en modo local/escritorio)."""
    if not modo_local():
        raise HTTPException(
            403,
            "La configuración de clave de IA desde la interfaz solo está disponible en modo escritorio/local.",
        )

    clave = body.api_key.strip()
    base_url = (body.base_url or "").strip()
    modelo = (body.modelo or "").strip()

    if any("\n" in v or "\r" in v for v in (clave, base_url, modelo)):
        raise HTTPException(422, "Los valores de configuración no pueden contener saltos de línea.")

    cambios: dict[str, str] = {"ML_PROVEEDOR_IA": body.proveedor}
    if body.proveedor == "gemini":
        if not clave:
            raise HTTPException(422, "Debes introducir tu clave de API de Gemini.")
        cambios["GEMINI_API_KEY"] = clave
        if modelo:
            cambios["GEMINI_MODEL"] = modelo
    else:
        if not clave and not base_url:
            raise HTTPException(
                422,
                "Debes indicar una clave de API o una URL de servidor local (ej. Ollama/LM Studio).",
            )
        if clave:
            cambios["OPENAI_API_KEY"] = clave
        if base_url:
            cambios["OPENAI_BASE_URL"] = base_url
        if modelo:
            cambios["OPENAI_MODEL"] = modelo

    ruta_env = Path(settings.ruta_data()) / ".env"
    _escribir_env_local(ruta_env, cambios)
    for k, v in cambios.items():
        if v:
            os.environ[k] = v

    # Fuerza a reconstruir el contenedor en la siguiente petición para que tome el nuevo LLM
    request.app.state.container = None

    return {
        "ok": True,
        "ia_configurada": ia_configurada(),
        "proveedor_ia": proveedor_ia(),
    }


@router.get("/actualizacion")
def consultar_actualizacion(
    request: Request,
    forzar: bool = False,
) -> dict[str, Any]:
    """Comprueba si hay una versión más reciente publicada en GitHub Releases (solo escritorio)."""
    version_actual = str(getattr(request.app, "version", "0.0.0"))
    if not modo_local():
        return {"disponible": False, "version_actual": version_actual}
    return comprobar_actualizacion(version_actual, forzar=forzar)


@router.post("/actualizacion/instalar")
def instalar_actualizacion(request: Request) -> dict[str, Any]:
    """Descarga el instalador, verifica su SHA-256 y lo ejecuta (solo escritorio en Windows)."""
    if not modo_local():
        raise HTTPException(
            403,
            "La instalación de actualizaciones solo está disponible en la aplicación de escritorio.",
        )
    version_actual = str(getattr(request.app, "version", "0.0.0"))
    info = comprobar_actualizacion(version_actual, forzar=True)
    if not info.get("disponible"):
        raise HTTPException(409, "Ya estás usando la versión más reciente.")
    descarga_url = info.get("descarga_url")
    if not descarga_url:
        raise HTTPException(
            404,
            "Esta versión todavía no tiene un instalador de Windows publicado en GitHub Releases.",
        )
    try:
        ruta_exe = descargar_y_verificar_instalador(
            str(descarga_url),
            info.get("sha256_url"),
            nombre_archivo=str(info.get("nombre_instalador") or "ModularLearning-Setup.exe"),
        )
        lanzar_instalador(ruta_exe)
    except (ValueError, FileNotFoundError) as err:
        raise error_cliente(err) from err
    except RuntimeError as err:
        raise error_cliente(err, 400) from err
    except Exception as err:
        raise error_interno(err) from err

    return {
        "ok": True,
        "version_nueva": info.get("version_nueva"),
        "mensaje": "Instalador verificado e iniciado. La aplicación se cerrará para completar la actualización.",
    }
