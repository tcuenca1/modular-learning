"""Adaptador práctico para Desarrollo y Programación Web (y proyectos de software)."""

from __future__ import annotations

import os

from modular_learning.core.ports.plugin_practico import PluginMetadatos, PluginPracticoBase
from modular_learning.infrastructure.persistence.almacen import DocumentoJson
from modular_learning.infrastructure.plugins.web_analisis import (
    explorar_estructura,
    extraer_git_log,
    extraer_readme,
    extraer_rutas_y_modelos,
    extraer_stack_dependencias,
)

METADATOS = PluginMetadatos(
    id="web",
    nombre="Proyectos Web y Software",
    opcion_key="Web (Proyectos)",
    categoria="Desarrollo de Software",
    descripcion=(
        "Inspecciona la estructura de tu proyecto: README, dependencias, rutas, modelos "
        "y últimos commits."
    ),
    materia_defecto="programacion-web",
    claves_seleccion=("web",),
    palabras_clave=(
        "web",
        "programacion",
        "frontend",
        "backend",
        "javascript",
        "html",
        "css",
    ),
    carpeta_convencional="Programacion Web",
    etiqueta="Web",
    titulo_carpeta_asignada="Proyecto Asignado",
    titulo_carpeta_convencional="Proyecto Convencional",
    titulo_sincronizacion="Sincronización de Programación Web",
    texto_sin_contexto="Sin proyectos web registrados.",
    orden_sincronizacion=2,
)


class WebPlugin(PluginPracticoBase):
    """Adaptador práctico para Desarrollo y Programación Web (y proyectos de software)."""

    @property
    def metadatos(self) -> PluginMetadatos:
        return METADATOS

    def analizar_carpeta(self, ruta_carpeta: str) -> str:
        return self.analizar_proyecto(ruta_carpeta)

    def __init__(self, memoria: DocumentoJson | None = None):
        self._memoria = memoria or DocumentoJson("plugins/web_memoria.json")

    def guardar_contexto_extraido(self, metadatos: str) -> None:
        metadatos = metadatos.strip()
        if not metadatos:
            return

        historial = self._memoria.leer([])
        if not isinstance(historial, list):
            historial = []

        historial.append(metadatos)
        historial = historial[-3:]

        try:
            self._memoria.escribir(historial, sangria=4)
        except Exception as e:
            print(f"⚠️ No se pudo guardar la memoria del plugin Web: {e}")

    def cargar_contexto_reciente(self) -> str:
        try:
            historial = self._memoria.leer([])
        except Exception:
            return ""
        if isinstance(historial, list) and historial:
            return historial[-1]
        return ""

    def analizar_proyecto(self, ruta_carpeta: str) -> str:
        """
        Analiza un directorio de proyecto de desarrollo sin enviar todo el código:
        README, stack/dependencias, árbol de carpetas, rutas/modelos y commits recientes.
        Ignora node_modules, dist, .venv y archivos secretos (.env).
        """
        if not os.path.isdir(ruta_carpeta):
            return f"⚠️ La carpeta configurada para proyectos Web no existe: {ruta_carpeta}"

        nombre_carpeta = os.path.basename(os.path.normpath(ruta_carpeta))
        readme_desc = extraer_readme(ruta_carpeta)
        stack_info = extraer_stack_dependencias(ruta_carpeta)
        arbol = explorar_estructura(ruta_carpeta)
        rutas, modelos = extraer_rutas_y_modelos(ruta_carpeta)
        commits = extraer_git_log(ruta_carpeta)

        lineas = [
            "### 💻 Análisis de Proyecto de Desarrollo (Web y Software)",
            f"- **Carpeta:** `{ruta_carpeta}`",
            f"- **Nombre del proyecto:** {stack_info['nombre'] or nombre_carpeta}",
        ]

        if stack_info["lenguaje_ecosistema"]:
            lineas.append(f"- **Ecosistema:** {stack_info['lenguaje_ecosistema']}")
        if stack_info["frameworks"]:
            lineas.append(f"- **Frameworks detectados:** {', '.join(stack_info['frameworks'])}")
        if stack_info["dependencias"]:
            lineas.append(
                f"- **Dependencias principales:** {', '.join(stack_info['dependencias'][:10])}"
            )
        if stack_info["scripts"]:
            lineas.append(f"- **Scripts configurados:** {', '.join(stack_info['scripts'])}")

        if readme_desc:
            lineas.append("\n#### 📖 Descripción (README):")
            lineas.append(f"> {readme_desc.replace(chr(10), ' ')}")

        if arbol:
            lineas.append("\n#### 🗂️ Estructura del Proyecto:")
            lineas.extend(arbol)

        if rutas:
            lineas.append("\n#### 🌐 Rutas y Endpoints Detectados:")
            for r in rutas:
                lineas.append(f"- `{r}`")

        if modelos:
            lineas.append("\n#### 🧱 Modelos y Esquemas:")
            for m in modelos:
                lineas.append(f"- `{m}`")

        if commits:
            lineas.append("\n#### 📜 Últimos Commits (Git):")
            for c in commits:
                lineas.append(f"- {c}")

        resultado = "\n".join(lineas)
        self.guardar_contexto_extraido(resultado)
        return resultado

    def obtener_instrucciones_ia(self) -> str:
        contexto_extra = self.cargar_contexto_reciente()
        instrucciones = (
            "[ADAPTADOR PRÁCTICO: DESARROLLO Y PROGRAMACIÓN WEB]\n"
            "Reglas estrictas de mentoría:\n"
            "1. Enfócate en buenas prácticas de arquitectura web (separación frontend/backend, controladores, rutas, modelos).\n"
            "2. Proporciona ejemplos limpios, modernos y estructurados (HTML5 semántico, CSS/Tailwind, JavaScript ES6+ / Frameworks).\n"
            "3. Si el estudiante trabaja sobre su propio código, respeta su arquitectura y convenciones actuales.\n"
        )
        if contexto_extra:
            instrucciones += (
                f"\n[PROYECTO LOCAL REAL DEL ESTUDIANTE]:\n{contexto_extra}\n"
                "DIRECTIVA OBLIGATORIA: Basa tus explicaciones, sugerencias de código y ejemplos prácticos en la estructura de carpetas, dependencias, rutas y modelos reales detectados en este proyecto.\n"
            )
        return instrucciones

    def generar_ejercicio_base(self, tema: str) -> str:
        return (
            f"### 💻 Ejercicio Práctico de Programación Web\n"
            f"- **Tema:** {tema}\n"
            f"- **Estructura recomendada:** Modular, con controladores limpios y manejo de solicitudes HTTP.\n"
        )


__all__ = ["METADATOS", "WebPlugin"]
