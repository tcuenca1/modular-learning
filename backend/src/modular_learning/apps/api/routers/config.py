"""Router de configuración del sistema."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException

from modular_learning.apps.api.dependencies import get_configuracion_service
from modular_learning.apps.api.errores import error_cliente, error_interno
from modular_learning.apps.api.schemas import AvisosVistos, GuardarConfig
from modular_learning.apps.api.seguridad import en_nube, modo_local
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
