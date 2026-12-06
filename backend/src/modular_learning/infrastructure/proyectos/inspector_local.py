"""Lectura en disco de los proyectos de una asignatura (estructura, huella y contexto)."""

from __future__ import annotations

import hashlib
import json
import os
import re
from typing import Any

from modular_learning.core.domain.proyectos import HuellaProyecto, ParcialProyecto, TipoProyecto
from modular_learning.core.ports.documentos import LectorDocumentosPort
from modular_learning.core.ports.proyectos import InspectorProyectosPort

CARPETAS_IGNORADAS_PROYECTO = {
    "node_modules",
    "dist",
    "build",
    ".next",
    ".nuxt",
    "out",
    ".git",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    ".idea",
    ".vscode",
    ".turbo",
    ".cache",
    "coverage",
    ".pytest_cache",
}

EXTENSIONES_DOCUMENTO = {".pdf", ".docx", ".txt", ".md", ".xlsx", ".pptx"}
EXTENSIONES_TEXTO = {".docx", ".txt", ".md"}
MARCAS_FASES = ("01_", "02_", "03_", "04_", "normativa", "entregable", "estructura", "fase")
ARCHIVOS_MANIFIESTO = {"package.json", "pyproject.toml", "cargo.toml", "go.mod", "pom.xml"}
EXTENSIONES_CODIGO = (
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".py",
    ".html",
    ".css",
    ".php",
    ".java",
    ".cs",
    ".go",
    ".rs",
)
EXTENSIONES_REDES = (".pkt", ".pka", ".cfg", ".ios")
EXTENSIONES_DATOS = (".ipynb", ".sql")
_RE_CREATE_TABLE = re.compile(
    r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([`\"\[]?[\w.]+[`\"\]]?)", re.IGNORECASE
)
MAX_CARACTERES_DOCUMENTO = 12000
MAX_LINEAS_ARBOL = 40


def _leer_texto_seguro(ruta: str, limite: int | None = None) -> str:
    with open(ruta, encoding="utf-8", errors="replace") as archivo:
        return archivo.read(limite) if limite is not None else archivo.read()


def _es_ignorado(nombre: str) -> bool:
    return nombre.startswith(".env") or nombre.endswith(".tmp")


def _parcial_de_carpeta(nombre: str) -> ParcialProyecto:
    nombre = nombre.upper()
    if "PRIMER" in nombre or "1" in nombre:
        return "primer_parcial"
    if "SEGUNDO" in nombre or "2" in nombre:
        return "segundo_parcial"
    return "general"


class InspectorProyectosLocal(InspectorProyectosPort):
    """Recorre las carpetas de proyectos ignorando dependencias, compilados y secretos."""

    def __init__(self, lector_docs: LectorDocumentosPort):
        self.lector_docs = lector_docs

    def _recorrer(self, ruta: str):
        for root, dirs, files in os.walk(ruta):
            dirs[:] = [d for d in dirs if d not in CARPETAS_IGNORADAS_PROYECTO]
            yield root, dirs, files

    def _candidatos(self, carpeta: str, parcial: ParcialProyecto) -> list[dict[str, Any]]:
        encontrados = []
        for item in sorted(os.listdir(carpeta)):
            ruta = os.path.join(carpeta, item)
            nombre_base, ext = os.path.splitext(item)
            es_carpeta = os.path.isdir(ruta)
            if es_carpeta or ext.lower() in EXTENSIONES_DOCUMENTO:
                encontrados.append(
                    {
                        "parcial": parcial,
                        "nombre": item if es_carpeta else nombre_base,
                        "ruta": ruta,
                        "tipo": self.detectar_tipo(ruta),
                    }
                )
        return encontrados

    def escanear(self, carpeta_materia: str) -> list[dict[str, Any]]:
        if not os.path.isdir(carpeta_materia):
            return []
        detectados: list[dict[str, Any]] = []
        for entrada in sorted(os.listdir(carpeta_materia)):
            ruta_entrada = os.path.join(carpeta_materia, entrada)
            if not os.path.isdir(ruta_entrada):
                continue
            nombre = entrada.upper().strip()
            if nombre == "PROYECTO":
                detectados.extend(self._candidatos(ruta_entrada, "general"))
            elif nombre == "PROYECTOS":
                for sub in sorted(os.listdir(ruta_entrada)):
                    ruta_sub = os.path.join(ruta_entrada, sub)
                    if os.path.isdir(ruta_sub):
                        detectados.extend(self._candidatos(ruta_sub, _parcial_de_carpeta(sub)))
        return detectados

    def huella(self, ruta: str) -> HuellaProyecto | None:
        if not os.path.exists(ruta):
            return None
        if os.path.isfile(ruta):
            mtime = os.path.getmtime(ruta)
            size = os.path.getsize(ruta)
            firma = f"{os.path.basename(ruta)}:{mtime}:{size}"
            return HuellaProyecto(mtime, 1, hashlib.sha1(firma.encode()).hexdigest()[:12])

        mtime_max = 0.0
        elementos: list[str] = []
        for root, _dirs, files in self._recorrer(ruta):
            for f in sorted(files):
                if _es_ignorado(f):
                    continue
                f_path = os.path.join(root, f)
                try:
                    stat = os.stat(f_path)
                except OSError:
                    continue
                mtime_max = max(mtime_max, stat.st_mtime)
                elementos.append(f"{os.path.relpath(f_path, ruta)}:{stat.st_mtime}:{stat.st_size}")

        # Una muestra de los primeros archivos basta para notar cambios sin leer su contenido
        muestra = "\n".join(elementos[:200])
        h = hashlib.sha1(muestra.encode()).hexdigest()[:12] if elementos else "vacio"
        return HuellaProyecto(mtime_max, len(elementos), h)

    def detectar_tipo(self, ruta: str) -> TipoProyecto:
        if os.path.isfile(ruta):
            return "documento_rector"
        tiene_codigo = tiene_flujos_nr = tiene_redes = tiene_datos = False
        for _root, _dirs, files in self._recorrer(ruta):
            for f in files:
                f_low = f.lower()
                if f_low.endswith(EXTENSIONES_REDES) or "running-config" in f_low:
                    tiene_redes = True
                if f_low.endswith(".ino") or (
                    f_low.endswith(".json")
                    and any(k in f_low for k in ("flow", "flujo", "nodered"))
                ):
                    tiene_flujos_nr = True
                if f_low.endswith(EXTENSIONES_DATOS):
                    tiene_datos = True
                if f_low in ARCHIVOS_MANIFIESTO or f_low.endswith(EXTENSIONES_CODIGO):
                    tiene_codigo = True
        if tiene_redes:
            return "redes"
        if tiene_flujos_nr:
            return "iot"
        if tiene_datos and not tiene_codigo:
            return "datos"
        if tiene_codigo:
            return "software"
        if tiene_datos:
            return "datos"
        # Carpetas por fases (01_..., Entregables) o cualquier otra: documentación
        return "documental_auditoria"

    def _extraer_detalles_especializados(self, ruta: str) -> list[str]:
        """Extrae pistas técnicas compactas según los artefactos presentes en la carpeta."""
        detalles: list[str] = []
        archivos_pkt: list[str] = []
        nodos_nodered: set[str] = set()
        tablas_sql: list[str] = []
        titulos_nb: list[str] = []

        # 1. Manifiestos de software en la raíz
        pkg_path = os.path.join(ruta, "package.json")
        if os.path.isfile(pkg_path):
            try:
                pkg = json.loads(_leer_texto_seguro(pkg_path))
                deps = sorted(list((pkg.get("dependencies") or {}).keys())[:15])
                scripts = sorted(list((pkg.get("scripts") or {}).keys())[:8])
                if deps or scripts:
                    detalles.append(
                        f"package.json ({pkg.get('name', 'proyecto')}): "
                        f"dependencias={', '.join(deps) or 'ninguna'}; "
                        f"scripts={', '.join(scripts) or 'ninguno'}."
                    )
            except (OSError, json.JSONDecodeError, AttributeError):
                pass

        pyproj_path = os.path.join(ruta, "pyproject.toml")
        if os.path.isfile(pyproj_path):
            try:
                texto = _leer_texto_seguro(pyproj_path, 1200)
                detalles.append(f"pyproject.toml (extracto):\n{texto.strip()}")
            except OSError:
                pass

        # 2. Recorrido ligero para Redes (Cisco), IoT (Node-RED) y Datos (SQL/Notebooks)
        for root, _dirs, files in self._recorrer(ruta):
            for f in sorted(files):
                if _es_ignorado(f):
                    continue
                f_low = f.lower()
                f_path = os.path.join(root, f)
                if f_low.endswith((".pkt", ".pka")):
                    archivos_pkt.append(f)
                elif f_low.endswith((".cfg", ".ios")) and len(detalles) < 6:
                    try:
                        extracto = _leer_texto_seguro(f_path, 600)
                        if extracto.strip():
                            detalles.append(f"Configuración de red ({f}):\n{extracto.strip()}")
                    except OSError:
                        pass
                elif f_low.endswith(".json") and any(
                    k in f_low for k in ("flow", "flujo", "nodered")
                ):
                    try:
                        flujo = json.loads(_leer_texto_seguro(f_path))
                        if isinstance(flujo, list):
                            for nodo in flujo[:120]:
                                if isinstance(nodo, dict) and nodo.get("type"):
                                    nodos_nodered.add(str(nodo["type"]))
                    except (OSError, json.JSONDecodeError):
                        pass
                elif f_low.endswith(".sql") and len(tablas_sql) < 15:
                    try:
                        sql = _leer_texto_seguro(f_path, 4000)
                        for m in _RE_CREATE_TABLE.findall(sql):
                            if m not in tablas_sql:
                                tablas_sql.append(m)
                    except OSError:
                        pass
                elif f_low.endswith(".ipynb") and len(titulos_nb) < 12:
                    try:
                        nb = json.loads(_leer_texto_seguro(f_path))
                        for celda in (nb.get("cells") or [])[:25]:
                            if celda.get("cell_type") == "markdown":
                                primera = "".join(celda.get("source") or []).strip().splitlines()
                                if primera and primera[0].startswith("#"):
                                    titulos_nb.append(primera[0].lstrip("# ").strip())
                    except (OSError, json.JSONDecodeError, AttributeError):
                        pass

        if archivos_pkt:
            detalles.append(f"Topologías Cisco Packet Tracer: {', '.join(archivos_pkt[:10])}")
        if nodos_nodered:
            detalles.append(f"Nodos Node-RED detectados: {', '.join(sorted(nodos_nodered)[:20])}")
        if tablas_sql:
            detalles.append(f"Tablas SQL detectadas: {', '.join(tablas_sql[:15])}")
        if titulos_nb:
            detalles.append(f"Secciones en notebooks (.ipynb): {', '.join(titulos_nb[:12])}")
        return detalles

    def extraer_contexto(self, ruta: str) -> str:
        if os.path.isfile(ruta):
            ext = os.path.splitext(ruta)[1].lower()
            if ext in EXTENSIONES_TEXTO:
                texto = self.lector_docs.extraer_texto(ruta)
                return (
                    texto[:MAX_CARACTERES_DOCUMENTO]
                    if texto
                    else "Documento de especificación sin texto extraíble."
                )
            return f"Archivo binario rector de proyecto ({ext})"

        lineas = [f"Árbol de directorios de {os.path.basename(ruta)}:"]
        for root, _dirs, files in self._recorrer(ruta):
            rel = os.path.relpath(root, ruta)
            sangria = "  " * (0 if rel == "." else rel.count(os.sep) + 1)
            if rel != ".":
                lineas.append(f"{sangria}📁 {os.path.basename(root)}/")
            lineas.extend(f"{sangria}  📄 {f}" for f in files[:8] if not _es_ignorado(f))
            if len(lineas) > MAX_LINEAS_ARBOL:
                lineas.append("  ... (demás archivos omitidos para brevedad)")
                break

        for nombre in ("README.md", "LEEME.md", "readme.txt"):
            r_path = os.path.join(ruta, nombre)
            if os.path.isfile(r_path):
                try:
                    with open(r_path, encoding="utf-8", errors="replace") as archivo:
                        primeras = [archivo.readline() for _ in range(30)]
                except OSError:
                    continue
                lineas.append(f"\nREADME detectado en el proyecto:\n{''.join(primeras)}")
                break

        detalles = self._extraer_detalles_especializados(ruta)
        if detalles:
            lineas.append("\nArtefactos y pistas técnicas detectadas:")
            lineas.extend(f"- {d}" for d in detalles)

        return "\n".join(lineas)


__all__ = ["CARPETAS_IGNORADAS_PROYECTO", "EXTENSIONES_DOCUMENTO", "InspectorProyectosLocal"]
