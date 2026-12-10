"""Servicio de aplicación para ingesta y anonimización de material de estudio (`ml im`)."""

from __future__ import annotations

import copy
import logging
import mimetypes
import os
import re
import time
from collections.abc import Iterator
from typing import Any

from modular_learning.core.application.plugins import PluginsService
from modular_learning.core.application.proyectos import ProyectosService
from modular_learning.core.domain import alineador_curricular
from modular_learning.core.domain.errores import Conflicto, NoEncontrado
from modular_learning.core.domain.materias import resolver_materia
from modular_learning.core.domain.rutas import unir_dentro
from modular_learning.core.domain.similitud import buscar_duplicado, huella_texto
from modular_learning.core.ports.boveda import BovedaNotasPort
from modular_learning.core.ports.config import AjustesPort
from modular_learning.core.ports.conversor_pdf import ConversorPdfPort
from modular_learning.core.ports.documentos import LectorDocumentosPort
from modular_learning.core.ports.llm import LLMNoDisponible, LLMPort
from modular_learning.core.ports.repositorios import (
    CronogramaRepo,
    MateriaRepo,
    RegistroMaterialesRepo,
)

logger = logging.getLogger(__name__)

EXTENSIONES_MATERIAL = (".pdf", ".docx", ".txt", ".md", ".pptx")
# Imágenes de un .docx o .pptx que se describen con la IA en el plan B (cada una es una consulta)
MAXIMO_IMAGENES_DOCUMENTO = 6
MAXIMO_IMAGENES_DOCX = MAXIMO_IMAGENES_DOCUMENTO
PROMPT_FIGURA = (
    "Esta imagen forma parte de un material de clase. Descríbela en español en un máximo de "
    "cuatro frases para alguien que no puede verla: qué muestra (diagrama, gráfica, captura, "
    "fórmula, fotografía), sus elementos y relaciones, y transcribe el texto o los valores que "
    "contenga. No añadas información que no esté en la imagen."
)
EXTENSIONES_NO_SOPORTADAS_WEB: tuple[str, ...] = ()
TIPOS_MATERIAL = ("actividad", "diapositiva", "lectura", "material_complementario")

REGLA_PRIVACIDAD = (
    "\n\n[REGLA ESTRICTA DE PRIVACIDAD Y ANONIMIZACIÓN]:\n"
    "Oculta o anonimiza cualquier nombre de estudiante, profesor, número de identificación institucional, "
    "correos electrónicos o datos personales que aparezcan en el documento. Reemplázalos por etiquetas "
    "genéricas como [ESTUDIANTE], [DOCENTE] o [ID_OMITIDO]."
)


def _sin_materiales(clases: list[dict[str, Any]]) -> None:
    """Quita los materiales asociados de todas las clases (sin tocar temas ni estados)."""
    for c in clases:
        if c.get("materiales_asociados"):
            c["materiales_asociados"] = []


class IngestaService:
    """Caso de uso para la ingesta multimodal, extracción con IA, alineación y archivo en Obsidian."""

    def __init__(
        self,
        llm: LLMPort,
        registro_repo: RegistroMaterialesRepo,
        boveda_port: BovedaNotasPort,
        lector_docs: LectorDocumentosPort,
        ajustes_port: AjustesPort,
        plugins_service: PluginsService | None = None,
        cronograma_repo: CronogramaRepo | None = None,
        proyectos_service: ProyectosService | None = None,
        materia_repo: MateriaRepo | None = None,
        conversor_pdf: ConversorPdfPort | None = None,
    ):
        self.llm = llm
        self.registro_repo = registro_repo
        self.boveda_port = boveda_port
        self.lector_docs = lector_docs
        self.ajustes_port = ajustes_port
        self.plugins_service = plugins_service
        self.cronograma_repo = cronograma_repo
        self.proyectos_service = proyectos_service
        self.materia_repo = materia_repo
        self.conversor_pdf = conversor_pdf

    def clasificar_tipo_material(self, ruta_archivo: str, ruta_raiz_lote: str) -> str:
        """Clasifica el material según su ubicación en la carpeta de la asignatura."""
        rel_path = os.path.relpath(ruta_archivo, ruta_raiz_lote)
        partes_upper = [p.upper() for p in rel_path.split(os.sep)]
        if "PROYECTO" in partes_upper or "PROYECTOS" in partes_upper:
            return "proyecto"
        if len(rel_path.split(os.sep)) == 1:
            return "actividad"
        ruta_upper = rel_path.upper()
        if "ACTIVIDADES" in partes_upper or "ACTIVIDAD" in partes_upper:
            return "actividad"
        if "MATERIAL DE ESTUDIO" in ruta_upper:
            return "diapositiva"
        if "MATERIAL ADICIONAL" in ruta_upper:
            return "lectura"
        return "material_complementario"

    def _describir_imagenes(self, ruta: str) -> tuple[list[str], int]:
        """Describe hasta MAXIMO_IMAGENES_DOCUMENTO imágenes incrustadas con la IA."""
        imagenes = self.lector_docs.extraer_imagenes(ruta)
        figuras: list[str] = []
        for numero, imagen in enumerate(imagenes[:MAXIMO_IMAGENES_DOCUMENTO], start=1):
            try:
                descripcion = self.llm.generar_texto_con_archivo(imagen, PROMPT_FIGURA)
            except LLMNoDisponible:
                raise  # sin IA (o sin cuota) no tiene sentido seguir con el documento
            except Exception:
                continue  # una imagen ilegible no impide procesar el resto
            if descripcion and descripcion.strip():
                figuras.append(f"[Figura {numero}: {descripcion.strip()}]")
        return figuras, len(imagenes)

    def _generar_desde_docx(self, ruta: str, prompt: str) -> tuple[str, str | None]:
        """
        Un .docx con su texto, sus tablas y sus imágenes. Si hay conversor a PDF se envía el
        PDF (el modelo ve la página tal cual). Si no, el texto con las tablas y, aparte, una
        descripción de cada imagen hecha por el modelo.
        """
        pdf_temporal = self.conversor_pdf.convertir_a_pdf(ruta) if self.conversor_pdf else None
        if pdf_temporal:
            try:
                contenido = self.llm.generar_texto_con_archivo(
                    {"mime_type": "application/pdf", "path": pdf_temporal}, prompt
                )
                return contenido, None
            finally:
                if self.conversor_pdf:
                    self.conversor_pdf.borrar_temporal(pdf_temporal)

        texto = self.lector_docs.extraer_texto(ruta)
        figuras, total_imagenes = self._describir_imagenes(ruta)
        if figuras:
            texto = (
                f"{texto}\n\nFIGURAS DEL DOCUMENTO (descritas a partir de sus imágenes):\n"
                + "\n".join(figuras)
            )
        aviso = None
        if total_imagenes > MAXIMO_IMAGENES_DOCUMENTO:
            aviso = (
                f"El documento tiene {total_imagenes} imágenes y solo se interpretaron las primeras "
                f"{MAXIMO_IMAGENES_DOCUMENTO}."
            )
        contenido = self.llm.generar_texto(f"{prompt}\n\nCONTENIDO DEL DOCUMENTO:\n{texto}")
        return contenido, aviso

    def _generar_desde_pptx(self, ruta: str, prompt: str) -> tuple[str, str | None]:
        """
        Una presentación .pptx. Si hay conversor a PDF (LibreOffice o Microsoft PowerPoint) se
        envía el PDF completo. Si no, se extrae el texto y las imágenes incrustadas con python-pptx.
        """
        pdf_temporal = self.conversor_pdf.convertir_a_pdf(ruta) if self.conversor_pdf else None
        if pdf_temporal:
            try:
                contenido = self.llm.generar_texto_con_archivo(
                    {"mime_type": "application/pdf", "path": pdf_temporal}, prompt
                )
                return contenido, None
            finally:
                if self.conversor_pdf:
                    self.conversor_pdf.borrar_temporal(pdf_temporal)

        texto = self.lector_docs.extraer_texto(ruta)
        texto_util = re.sub(
            r"---\s*Diapositiva\s*\d+\s*---", "", texto, flags=re.IGNORECASE
        ).strip()
        figuras, total_imagenes = self._describir_imagenes(ruta)

        if len(texto_util) < 200 and not figuras:
            raise ValueError(
                "La presentación es solo imágenes o contenido visual sin texto: "
                "instala LibreOffice o Microsoft PowerPoint para procesarla"
            )

        if figuras:
            texto = (
                f"{texto}\n\nFIGURAS DEL DOCUMENTO (descritas a partir de sus imágenes):\n"
                + "\n".join(figuras)
            )
            if total_imagenes > MAXIMO_IMAGENES_DOCUMENTO:
                aviso = (
                    "No se encontró LibreOffice ni Microsoft PowerPoint para convertir a PDF. "
                    f"Se extrajo el texto y se interpretaron las primeras "
                    f"{MAXIMO_IMAGENES_DOCUMENTO} de {total_imagenes} imágenes incrustadas "
                    "(los diagramas vectoriales pueden omitirse)."
                )
            else:
                etiqueta_img = (
                    "1 imagen incrustada"
                    if len(figuras) == 1
                    else (f"{len(figuras)} imágenes incrustadas")
                )
                aviso = (
                    "No se encontró LibreOffice ni Microsoft PowerPoint para convertir a PDF. "
                    f"Se extrajo el texto y {etiqueta_img} "
                    "(los diagramas vectoriales pueden omitirse)."
                )
        else:
            aviso = (
                "Se extrajo únicamente el texto de la presentación (plan B con python-pptx). "
                "Los diagramas visuales no se pudieron procesar "
                "(ni LibreOffice ni Microsoft PowerPoint disponibles)."
            )

        contenido = self.llm.generar_texto(f"{prompt}\n\nCONTENIDO DEL DOCUMENTO:\n{texto}")
        return contenido, aviso

    def _generar_contenido(self, ruta: str, prompt: str) -> tuple[str, str | None]:
        ext = os.path.splitext(ruta)[1].lower()
        if ext == ".docx":
            return self._generar_desde_docx(ruta, prompt)

        if ext in (".txt", ".md"):
            texto = self.lector_docs.extraer_texto(ruta)
            return (
                self.llm.generar_texto(f"{prompt}\n\nCONTENIDO DEL DOCUMENTO:\n{texto}"),
                None,
            )

        if ext == ".pptx":
            return self._generar_desde_pptx(ruta, prompt)

        mime = (
            "application/pdf" if ext == ".pdf" else (mimetypes.guess_type(ruta)[0] or "text/plain")
        )
        return (
            self.llm.generar_texto_con_archivo({"mime_type": mime, "path": ruta}, prompt),
            None,
        )

    def _alinear_con_cronograma(
        self,
        materia: str,
        contenido_md: str,
        nombre_archivo: str,
        alcance: str = "automatico",
    ) -> dict[str, Any]:
        """
        Asigna el material a una, varias o todas las clases del cronograma. Si `alcance` es
        `"toda_la_asignatura"`, se vincula directamente a todas las clases sin consultar a la IA.
        En modo `"automatico"`, la IA decide sobre una copia y el cambio se aplica después de
        forma atómica sobre el cronograma actual.
        """
        if not self.cronograma_repo:
            return {}
        copia = copy.deepcopy(self.cronograma_repo.obtener_cronograma(materia) or [])
        if alcance == "toda_la_asignatura":
            resultado = alineador_curricular.asignar_a_toda_la_asignatura(copia, nombre_archivo)
        else:
            resultado = alineador_curricular.asignar_material_a_clase(
                copia, contenido_md, nombre_archivo, llm=self.llm
            )
        if resultado.get("asignado") is True:

            def asignar(clases: list[dict[str, Any]]) -> None:
                alineador_curricular.aplicar_asignacion(clases, resultado, nombre_archivo)

            self.cronograma_repo.actualizar_cronograma(materia, asignar)
        elif resultado.get("asignado") is False:
            self.cronograma_repo.agregar_material_transversal(
                materia, alineador_curricular.item_material_transversal(nombre_archivo, resultado)
            )
        return resultado

    def _nombre_materia(self, materia: str) -> str:
        if self.materia_repo:
            m_obj = resolver_materia(self.materia_repo.listar(), materia)
            if m_obj:
                return m_obj.nombre
        return materia

    def _huella_de_archivo(self, ruta_archivo: str) -> list[str]:
        """Extrae texto plano del archivo (si es posible) para construir su huella de similitud."""
        try:
            texto = self.lector_docs.extraer_texto(ruta_archivo)
        except Exception:
            return []
        return huella_texto(texto)

    def ingestar_archivo(
        self,
        ruta_archivo: str,
        nombre_original: str,
        materia: str,
        tipo: str = "material_complementario",
        *,
        forzar: bool = False,
        sha256: str | None = None,
        alcance: str = "automatico",
    ) -> dict[str, Any]:
        """Ingesta un archivo individual, extrae contenido anonimizado y lo sincroniza."""
        materia = self._nombre_materia(materia)
        if tipo not in TIPOS_MATERIAL:
            tipo = "material_complementario"

        huella = self._huella_de_archivo(ruta_archivo)
        if not forzar:
            duplicado = buscar_duplicado(
                self.registro_repo.listar_materiales(),
                materia,
                sha256=sha256,
                huella=huella,
            )
            if duplicado:
                if duplicado["exacto"]:
                    raise Conflicto(
                        f"Este archivo es idéntico a «{duplicado['archivo']}», "
                        f"que ya fue procesado en {materia}."
                    )
                raise Conflicto(
                    f"Este archivo coincide en un {duplicado['similitud']} % con "
                    f"«{duplicado['archivo']}», que ya fue procesado en {materia}."
                )

        ruta_boveda = self.ajustes_port.ruta_boveda()
        try:
            plantilla = self.lector_docs.leer_prompt("05_ingesta_material.md")
        except Exception:
            plantilla = "Actúa como un extractor de conocimiento experto y transcribe este documento en Markdown."

        prompt = (
            plantilla.replace("{materia}", materia)
            .replace("{tipo}", tipo)
            .replace("{fecha}", time.strftime("%Y-%m-%d"))
            .replace("{materia_slug}", materia.lower().replace(" ", "_"))
            + REGLA_PRIVACIDAD
        )

        contenido_md, aviso = self._generar_contenido(ruta_archivo, prompt)

        base = os.path.splitext(nombre_original)[0].replace(" ", "_")
        ruta_salida = self.boveda_port.guardar_nota(
            materia, tipo.capitalize(), f"{base}_Notas", contenido_md, ruta_boveda
        )

        self.registro_repo.registrar_material(
            nombre_original,
            materia,
            nota=ruta_salida,
            sha256=sha256,
            huella_texto=huella or None,
        )

        alcance_normalizado = (
            "toda_la_asignatura" if alcance == "toda_la_asignatura" else "automatico"
        )
        alineacion: dict[str, Any] = {}
        try:
            alineacion = self._alinear_con_cronograma(
                materia, contenido_md, nombre_original, alcance=alcance_normalizado
            )
        except Exception as e:
            logger.warning("No se pudo alinear '%s' con el cronograma: %s", nombre_original, e)
            alineacion = {"error": str(e)}

        plugin_actualizado = False
        if self.plugins_service:
            plugin = self.plugins_service.obtener_plugin(materia)
            if plugin:
                try:
                    tecnico = self.llm.generar_texto(
                        "Extrae únicamente un listado técnico de los comandos, nodos, topologías o "
                        "configuraciones exactas que aparecen en este documento. Devuelve solo la lista, "
                        f"sin introducciones.\n\nDOCUMENTO:\n{contenido_md[:8000]}"
                    ).strip()
                    if tecnico:
                        plugin.guardar_contexto_extraido(tecnico)
                        plugin_actualizado = True
                except Exception as e:
                    logger.warning("No se pudo actualizar la memoria del plugin: %s", e)

        resultado_final: dict[str, Any] = {
            "archivo": nombre_original,
            "materia": materia,
            "tipo": tipo,
            "ruta_salida": ruta_salida,
            "contenido_md": contenido_md,
            "alineacion": alineacion,
            "plugin_actualizado": plugin_actualizado,
        }
        if aviso:
            resultado_final["aviso"] = aviso
        return resultado_final

    def listar_materiales_ingestados(self) -> list[dict[str, Any]]:
        """Retorna todos los archivos registrados en la auditoría de ingesta."""
        return self.registro_repo.listar_materiales()

    def eliminar_material(
        self, nombre_archivo: str, borrar_nota: bool = True
    ) -> dict[str, Any] | None:
        """
        Elimina el archivo del registro. Si borrar_nota es True y existe la nota en Obsidian,
        la borra de la bóveda. También desvincula el archivo del cronograma de la asignatura.
        """
        eliminado = self.registro_repo.eliminar_material(nombre_archivo)
        if not eliminado:
            return None

        if borrar_nota and eliminado.get("nota"):
            self.boveda_port.eliminar_nota(eliminado["nota"])

        materia = eliminado.get("materia", "")
        if materia and self.cronograma_repo:
            self.cronograma_repo.quitar_material_transversal(materia, nombre_archivo)
            if self.cronograma_repo.obtener_cronograma(materia):

                def desvincular(clases: list[dict[str, Any]]) -> None:
                    for c in clases:
                        asoc = c.get("materiales_asociados", [])
                        if nombre_archivo in asoc:
                            c["materiales_asociados"] = [x for x in asoc if x != nombre_archivo]

                self.cronograma_repo.actualizar_cronograma(materia, desvincular)

        return eliminado

    def escanear_materia(self, materia: str) -> dict[str, Any]:
        """Detecta los archivos nuevos (no ingestados) de la carpeta de la asignatura."""
        # La asignatura nunca puede salirse de la carpeta de material (p. ej. "../..")
        carpeta = unir_dentro(self.ajustes_port.carpeta_material(), materia)
        archivos = self.lector_docs.listar_archivos(carpeta) if carpeta else None
        resultado: dict[str, Any] = {
            "materia": materia,
            "carpeta": carpeta or "",
            "existe": archivos is not None,
            "total": 0,
            "omitidos": 0,
            "no_soportados": 0,
            "pendientes": [],
        }
        if not resultado["existe"]:
            return resultado

        for ruta in archivos or []:
            nombre = os.path.basename(ruta)
            ext = os.path.splitext(nombre)[1].lower()
            if ext in EXTENSIONES_NO_SOPORTADAS_WEB:
                resultado["no_soportados"] += 1
                continue
            if ext not in EXTENSIONES_MATERIAL:
                continue

            tipo = self.clasificar_tipo_material(ruta, carpeta)
            if tipo == "proyecto":
                continue

            resultado["total"] += 1
            if self.registro_repo.verificar_material_ingestado(nombre):
                resultado["omitidos"] += 1
                continue
            resultado["pendientes"].append(
                {
                    "nombre": nombre,
                    "ruta": ruta,
                    "tipo": tipo,
                }
            )

        if self.proyectos_service:
            resultado["proyectos"] = self.proyectos_service.escanear_proyectos_en_carpeta(
                materia, carpeta
            )
        else:
            resultado["proyectos"] = []

        return resultado

    def vaciar_materiales(self, borrar_notas_obsidian: bool = True) -> dict[str, Any]:
        """
        Vacía el registro de materiales y de proyectos. Con `borrar_notas_obsidian`, borra
        también las notas que generó cada ingesta (las que figuran en el registro), nunca otras
        notas de la bóveda.
        """
        notas_borradas = 0
        if borrar_notas_obsidian:
            for material in self.registro_repo.listar_materiales():
                nota = material.get("nota")
                if nota and self.boveda_port.eliminar_nota(nota):
                    notas_borradas += 1
        total_materiales = self.registro_repo.vaciar()

        total_proyectos = 0
        if self.proyectos_service:
            total_proyectos = self.proyectos_service.vaciar_proyectos(borrar_notas_obsidian)

        if self.cronograma_repo:
            cronogramas = self.cronograma_repo.listar_cronogramas()
            for materia, clases in cronogramas.items():
                if any(c.get("materiales_asociados") for c in clases or []):
                    self.cronograma_repo.actualizar_cronograma(materia, _sin_materiales)
                self.cronograma_repo.limpiar_material_transversal(materia)

        return {
            "total_materiales_eliminados": total_materiales,
            "total_proyectos_eliminados": total_proyectos,
            "notas_obsidian_borradas": notas_borradas,
        }

    def escanear(self, materias: list[str]) -> list[dict[str, Any]]:
        return [self.escanear_materia(m) for m in materias]

    def ingestar_pendientes_stream(self, materias: list[str]) -> Iterator[dict[str, Any]]:
        """Procesa los archivos nuevos de las asignaturas indicadas emitiendo eventos de progreso."""
        escaneos = self.escanear(materias)
        total = sum(len(e["pendientes"]) for e in escaneos)
        yield {"evento": "inicio", "total": total, "materias": materias}

        exitosos = fallidos = 0
        hecho = 0
        for escaneo in escaneos:
            for item in escaneo["pendientes"]:
                hecho += 1
                base = {
                    "evento": "archivo",
                    "indice": hecho,
                    "total": total,
                    "materia": escaneo["materia"],
                    "archivo": item["nombre"],
                    "tipo": item["tipo"],
                }
                try:
                    r = self.ingestar_archivo(
                        item["ruta"], item["nombre"], escaneo["materia"], item["tipo"]
                    )
                    exitosos += 1
                    al = r.get("alineacion") or {}
                    evento: dict[str, Any] = {
                        **base,
                        "ok": True,
                        "clase_asignada": al.get("clase_asignada"),
                        "afinidad": al.get("peso_afinidad"),
                        "ruta_salida": r["ruta_salida"],
                    }
                    if r.get("aviso"):
                        evento["aviso"] = r["aviso"]
                    yield evento
                except Exception as e:
                    fallidos += 1
                    yield {**base, "ok": False, "error": str(e)}

        yield {
            "evento": "fin",
            "exitosos": exitosos,
            "fallidos": fallidos,
            "omitidos": sum(e["omitidos"] for e in escaneos),
        }

    def listar_notas(
        self, materia: str | None = None, tipo: str | None = None
    ) -> list[dict[str, Any]]:
        """Lista las notas Markdown persistidas (materiales y cierres de tutoría)."""
        return self.boveda_port.listar_notas(materia=materia, tipo=tipo)

    def leer_nota(self, nota_id: str | None = None, ruta: str | None = None) -> dict[str, Any]:
        """Devuelve el contenido Markdown de una nota por id o ruta; 404 si no existe."""
        nota = self.boveda_port.leer_nota(nota_id=nota_id, ruta=ruta)
        if nota is None:
            raise NoEncontrado("Nota no encontrada.")
        return nota

    def actualizar_nota(self, nota_id: str, contenido: str) -> dict[str, Any]:
        """Actualiza el contenido Markdown de una nota existente; 404 si no existe."""
        actualizada = self.boveda_port.actualizar_nota(nota_id, contenido)
        if actualizada is None:
            raise NoEncontrado("Nota no encontrada.")
        return actualizada

    def importar_nota_markdown(
        self,
        materia: str,
        nombre_archivo: str,
        contenido: str,
        *,
        tipo: str = "material",
        sobrescribir: bool = False,
    ) -> dict[str, Any]:
        """
        Importa una nota Markdown ya redactada directamente a la bóveda/almacén sin invocar a la IA.
        Si ya existe una nota con el mismo nombre y tipo en esa asignatura y `sobrescribir` es
        False, la omite para evitar duplicados.
        """
        materia_limpia = self._nombre_materia((materia or "").strip() or "General")
        if self.materia_repo:
            self.materia_repo.agregar_materia(materia_limpia)

        nombre_base = os.path.splitext(os.path.basename(nombre_archivo))[0].strip() or "nota"
        archivo_md = f"{nombre_base}.md"
        tipo_norm = (tipo or "material").strip().lower()
        if tipo_norm in ("tutoria", "tutorías", "tutorias"):
            subcarpeta = "Tutoria"
            tipo_efectivo = "tutoria"
        elif tipo_norm in ("proyecto", "proyectos"):
            subcarpeta = "Proyectos"
            tipo_efectivo = "proyecto"
        else:
            subcarpeta = "Material"
            tipo_efectivo = "material"

        if not sobrescribir:
            existentes = self.boveda_port.listar_notas(materia=materia_limpia, tipo=tipo_efectivo)
            if any(str(n.get("archivo") or "").lower() == archivo_md.lower() for n in existentes):
                return {
                    "estado": "omitida",
                    "archivo": archivo_md,
                    "materia": materia_limpia,
                    "tipo": tipo_efectivo,
                }

        ruta_boveda = self.ajustes_port.ruta_boveda()
        ruta_guardada = self.boveda_port.guardar_nota(
            materia_limpia, subcarpeta, nombre_base, contenido, ruta_boveda
        )
        if tipo_efectivo == "material" and not self.registro_repo.verificar_material_ingestado(
            archivo_md
        ):
            self.registro_repo.registrar_material(
                archivo_md,
                materia_limpia,
                nota=ruta_guardada,
            )
        return {
            "estado": "importada",
            "archivo": archivo_md,
            "materia": materia_limpia,
            "tipo": tipo_efectivo,
            "ruta": ruta_guardada,
        }


__all__ = [
    "EXTENSIONES_MATERIAL",
    "EXTENSIONES_NO_SOPORTADAS_WEB",
    "REGLA_PRIVACIDAD",
    "TIPOS_MATERIAL",
    "IngestaService",
]
