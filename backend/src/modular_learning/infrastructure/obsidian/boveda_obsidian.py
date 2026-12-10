"""Adaptador concreto para la persistencia de notas y guías de estudio en Obsidian y almacén."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

from modular_learning.core.domain.materias import slug_materia
from modular_learning.core.ports.boveda import BovedaNotasPort
from modular_learning.core.ports.config import AjustesPort
from modular_learning.infrastructure.persistence.almacen import (
    AlmacenDocumentos,
    almacen_por_defecto,
)

CLAVE_INDICE_NOTAS = "notas/indice.json"
_CARACTERES_SEGUROS = re.compile(r"[^A-Za-z0-9._-]+")


def _segmento_seguro(texto: str, respaldo: str = "nota") -> str:
    limpio = _CARACTERES_SEGUROS.sub("_", texto.strip()).strip("._")
    return limpio or respaldo


def _tipo_de_subcarpeta(subcarpeta: str) -> str:
    s = subcarpeta.strip().lower()
    if s == "proyectos":
        return "proyecto"
    if s == "tutoria":
        return "tutoria"
    return "material"


def _entrada_publica(entrada: dict[str, Any]) -> dict[str, Any]:
    """Devuelve los metadatos de una nota sin exponer rutas absolutas del servidor."""
    return {
        "id": entrada.get("id", ""),
        "titulo": entrada.get("titulo", ""),
        "archivo": entrada.get("archivo", ""),
        "materia": entrada.get("materia", ""),
        "tipo": entrada.get("tipo", "material"),
        "fecha": entrada.get("fecha", ""),
    }


class BovedaObsidianAdapter(BovedaNotasPort):
    """Implementación del puerto BovedaNotasPort para Obsidian con respaldo en AlmacenDocumentos."""

    def __init__(
        self,
        ruta_boveda_defecto: str | None = None,
        ajustes: AjustesPort | None = None,
        almacen: Callable[[], AlmacenDocumentos] = almacen_por_defecto,
        escribir_en_disco: bool | Callable[[], bool] = True,
    ):
        self._ruta_boveda_defecto = ruta_boveda_defecto
        self._ajustes = ajustes
        self._almacen = almacen
        self._escribir_en_disco = escribir_en_disco

    def _debe_escribir_en_disco(self) -> bool:
        return bool(
            self._escribir_en_disco()
            if callable(self._escribir_en_disco)
            else self._escribir_en_disco
        )

    def _resolver_ruta_boveda(self, ruta_boveda: str | None) -> str:
        if ruta_boveda:
            return ruta_boveda
        if self._ruta_boveda_defecto:
            return self._ruta_boveda_defecto
        if self._ajustes:
            return self._ajustes.ruta_boveda()
        raise ValueError("No hay una ruta de bóveda de Obsidian configurada.")

    def _almacen_seguro(self) -> AlmacenDocumentos | None:
        try:
            return self._almacen()
        except PermissionError:
            return None

    def _leer_indice(self, almacen: AlmacenDocumentos) -> list[dict[str, Any]]:
        crudo = almacen.leer(CLAVE_INDICE_NOTAS)
        if not crudo:
            return []
        try:
            datos = json.loads(crudo)
        except json.JSONDecodeError:
            return []
        return [item for item in datos if isinstance(item, dict)] if isinstance(datos, list) else []

    def _guardar_en_almacen(
        self,
        *,
        materia: str,
        subcarpeta: str,
        nombre_base: str,
        titulo: str,
        contenido: str,
        ruta_disco: str,
    ) -> str:
        slug_mat = slug_materia(materia) or _segmento_seguro(materia, "general")
        sub = _segmento_seguro(subcarpeta.lower(), "material")
        nombre_archivo = f"{_segmento_seguro(nombre_base, 'nota')}.md"
        nota_id = f"{slug_mat}/{sub}/{nombre_archivo}"
        almacen = self._almacen_seguro()
        if almacen is None:
            return nota_id
        almacen.escribir(f"notas/{nota_id}", contenido)
        nueva = {
            "id": nota_id,
            "titulo": titulo or nombre_base,
            "archivo": f"{nombre_base}.md",
            "materia": materia,
            "tipo": _tipo_de_subcarpeta(subcarpeta),
            "ruta": ruta_disco,
            "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        with almacen.bloquear(CLAVE_INDICE_NOTAS):
            indice = [e for e in self._leer_indice(almacen) if e.get("id") != nota_id]
            indice.insert(0, nueva)
            almacen.escribir(CLAVE_INDICE_NOTAS, json.dumps(indice, ensure_ascii=False))
        return nota_id

    def guardar_nota(
        self,
        materia: str,
        subcarpeta: str,
        nombre_base: str,
        contenido: str,
        ruta_boveda: str | None = None,
    ) -> str:
        """Escribe la nota Markdown en el almacén y, en modo local, en <bóveda>/<materia>/<subcarpeta>/."""
        if not self._debe_escribir_en_disco():
            return self._guardar_en_almacen(
                materia=materia,
                subcarpeta=subcarpeta,
                nombre_base=nombre_base,
                titulo=nombre_base,
                contenido=contenido,
                ruta_disco="",
            )
        carpeta = os.path.join(self._resolver_ruta_boveda(ruta_boveda), materia, subcarpeta)
        os.makedirs(carpeta, exist_ok=True)
        ruta = os.path.join(carpeta, f"{nombre_base}.md")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(contenido)
        ruta_abs = os.path.abspath(ruta)
        self._guardar_en_almacen(
            materia=materia,
            subcarpeta=subcarpeta,
            nombre_base=nombre_base,
            titulo=nombre_base,
            contenido=contenido,
            ruta_disco=ruta_abs,
        )
        return ruta_abs

    def guardar_resumen(
        self, materia: str, tema: str, contenido: str, ruta_boveda: str | None = None
    ) -> bool:
        """Guarda el resumen de tutoría en el almacén y, en modo local, en la bóveda de Obsidian."""
        try:
            tema_sanitizado = (
                "".join(c if c.isalnum() or c in (" ", "_", "-") else "" for c in tema)
                .strip()
                .replace(" ", "_")
            )
            if not tema_sanitizado:
                tema_sanitizado = "resumen_sesion"

            fecha_actual = datetime.now().strftime("%Y-%m-%d")
            materia_sin_espacios = materia.lower().replace(" ", "_")

            frontmatter = f"""---
materia: {materia}
fecha: {fecha_actual}
estado: pendiente_repaso
tags: [{materia_sin_espacios}, repaso, tutor_ia]
---

# Sesión de Estudio: {tema}
> **Asignatura principal:** [[{materia}]]

---

"""
            contenido_final = (
                frontmatter
                + contenido
                + f"\n\n---\n*Nota generada por Modular Learning.*\nConexión raíz: [[{materia}]]\n"
            )

            if not self._debe_escribir_en_disco():
                self._guardar_en_almacen(
                    materia=materia,
                    subcarpeta="tutoria",
                    nombre_base=tema_sanitizado,
                    titulo=tema,
                    contenido=contenido_final,
                    ruta_disco="",
                )
                return True

            vault = self._resolver_ruta_boveda(ruta_boveda)
            carpeta_materia = os.path.join(vault, materia)
            os.makedirs(carpeta_materia, exist_ok=True)

            nombre_archivo = f"{tema_sanitizado}.md"
            ruta_archivo = os.path.join(carpeta_materia, nombre_archivo)

            with open(ruta_archivo, "w", encoding="utf-8") as archivo:
                archivo.write(contenido_final)

            self._guardar_en_almacen(
                materia=materia,
                subcarpeta="tutoria",
                nombre_base=tema_sanitizado,
                titulo=tema,
                contenido=contenido_final,
                ruta_disco=os.path.abspath(ruta_archivo),
            )

            self.actualizar_indice_materia(materia, tema_sanitizado, vault)
            return True

        except Exception as e:
            print(f"❌ Error al guardar el resumen de tutoría: {e}")
            return False

    def actualizar_indice_materia(
        self, materia: str, tema_sanitizado: str, ruta_boveda: str | None = None
    ) -> bool:
        """Actualiza o crea el archivo índice de la asignatura con un enlace a la nota."""
        if not self._debe_escribir_en_disco():
            return True
        try:
            vault = self._resolver_ruta_boveda(ruta_boveda)
            materia_sin_espacios = materia.lower().replace(" ", "_")
            ruta_indice = os.path.join(vault, f"{materia}.md")
            link_tag = f"[[{tema_sanitizado}]]"

            if not os.path.exists(ruta_indice):
                with open(ruta_indice, "w", encoding="utf-8") as idx_file:
                    idx_file.write(
                        f"---\nmateria: {materia}\ntipo: indice_asignatura\ntags: [{materia_sin_espacios}, indice]\n---\n# 📚 Asignatura: {materia}\n\n## 🕸️ Grafo de Constelación de Temas\n- {link_tag}\n"
                    )
            else:
                with open(ruta_indice, "r", encoding="utf-8") as idx_file:
                    idx_content = idx_file.read()
                if link_tag not in idx_content:
                    with open(ruta_indice, "w", encoding="utf-8") as idx_file:
                        idx_file.write(idx_content + f"\n- {link_tag}")
            return True
        except Exception as e:
            print(f"⚠️ Error al actualizar el índice de Obsidian para {materia}: {e}")
            return False

    def eliminar_nota(self, ruta: str, ruta_boveda: str | None = None) -> bool:
        """Borra la nota del almacén y, en modo local, de la bóveda si es un .md dentro de ella."""
        borrada_disco = False
        if self._debe_escribir_en_disco():
            try:
                boveda = os.path.realpath(self._resolver_ruta_boveda(ruta_boveda))
                destino = os.path.realpath(ruta)
                dentro = os.path.commonpath([boveda, destino]) == boveda and destino != boveda
                if dentro and destino.lower().endswith(".md") and os.path.isfile(destino):
                    os.remove(destino)
                    borrada_disco = True
            except ValueError:
                pass

        borrada_almacen = False
        almacen = self._almacen_seguro()
        if almacen is not None:
            ruta_abs = os.path.abspath(ruta) if ruta else ""
            with almacen.bloquear(CLAVE_INDICE_NOTAS):
                indice = self._leer_indice(almacen)
                restantes: list[dict[str, Any]] = []
                for entrada in indice:
                    coincide = (
                        entrada.get("id") == ruta
                        or entrada.get("ruta") == ruta
                        or (ruta_abs and entrada.get("ruta") == ruta_abs)
                    )
                    if coincide:
                        borrada_almacen = True
                        if entrada.get("id"):
                            almacen.eliminar(f"notas/{entrada['id']}")
                    else:
                        restantes.append(entrada)
                if borrada_almacen:
                    almacen.escribir(CLAVE_INDICE_NOTAS, json.dumps(restantes, ensure_ascii=False))
        return borrada_disco or borrada_almacen

    def listar_notas(
        self, materia: str | None = None, tipo: str | None = None
    ) -> list[dict[str, Any]]:
        """Lista las notas persistidas en el almacén (más recientes primero)."""
        almacen = self._almacen_seguro()
        if almacen is None:
            return []
        slug_filtro = slug_materia(materia) if materia and materia != "__todas__" else ""
        tipo_filtro = (tipo or "").strip().lower()
        salida: list[dict[str, Any]] = []
        for entrada in self._leer_indice(almacen):
            if slug_filtro and slug_materia(str(entrada.get("materia", ""))) != slug_filtro:
                continue
            if tipo_filtro and str(entrada.get("tipo", "")).lower() != tipo_filtro:
                continue
            salida.append(_entrada_publica(entrada))
        return salida

    def leer_nota(
        self, nota_id: str | None = None, ruta: str | None = None
    ) -> dict[str, Any] | None:
        """Lee el contenido Markdown de una nota por `nota_id` o `ruta`."""
        almacen = self._almacen_seguro()
        entrada_encontrada: dict[str, Any] | None = None
        if almacen is not None:
            ruta_abs = os.path.abspath(ruta) if ruta else ""
            nombre_ruta = os.path.basename(ruta) if ruta else ""
            for entrada in self._leer_indice(almacen):
                if nota_id and entrada.get("id") == nota_id:
                    entrada_encontrada = entrada
                    break
                if ruta and (
                    entrada.get("id") == ruta
                    or entrada.get("ruta") == ruta
                    or (ruta_abs and entrada.get("ruta") == ruta_abs)
                    or (nombre_ruta and entrada.get("archivo") == nombre_ruta)
                ):
                    entrada_encontrada = entrada
                    break
            if entrada_encontrada and entrada_encontrada.get("id"):
                contenido = almacen.leer(f"notas/{entrada_encontrada['id']}")
                if contenido is not None:
                    return {**_entrada_publica(entrada_encontrada), "contenido": contenido}

        if not self._debe_escribir_en_disco():
            return None

        # Respaldo para notas antiguas en disco local (siempre dentro de la bóveda)
        ruta_disco = (entrada_encontrada or {}).get("ruta") or ruta
        if ruta_disco:
            try:
                boveda = os.path.realpath(self._resolver_ruta_boveda(None))
                destino = os.path.realpath(ruta_disco)
                dentro = os.path.commonpath([boveda, destino]) == boveda and destino != boveda
                if dentro and destino.lower().endswith(".md") and os.path.isfile(destino):
                    with open(destino, encoding="utf-8") as f:
                        contenido = f.read()
                    base = os.path.basename(destino)
                    meta = (
                        _entrada_publica(entrada_encontrada)
                        if entrada_encontrada
                        else {
                            "id": base,
                            "titulo": os.path.splitext(base)[0],
                            "archivo": base,
                            "materia": "",
                            "tipo": "material",
                            "fecha": "",
                        }
                    )
                    return {**meta, "contenido": contenido}
            except (ValueError, OSError):
                pass
        return None

    def actualizar_nota(self, nota_id: str, contenido: str) -> dict[str, Any] | None:
        """Actualiza el contenido Markdown de una nota en el almacén y, en modo local, en disco."""
        almacen = self._almacen_seguro()
        if almacen is None or not nota_id:
            return None

        entrada_actualizada: dict[str, Any] | None = None
        with almacen.bloquear(CLAVE_INDICE_NOTAS):
            indice = self._leer_indice(almacen)
            for entrada in indice:
                if entrada.get("id") == nota_id:
                    entrada["fecha"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                    entrada_actualizada = dict(entrada)
                    break
            if entrada_actualizada is None:
                return None
            almacen.escribir(f"notas/{nota_id}", contenido)
            almacen.escribir(CLAVE_INDICE_NOTAS, json.dumps(indice, ensure_ascii=False))

        if self._debe_escribir_en_disco():
            ruta_disco = str(entrada_actualizada.get("ruta") or "")
            if ruta_disco:
                try:
                    boveda = os.path.realpath(self._resolver_ruta_boveda(None))
                    destino = os.path.realpath(ruta_disco)
                    dentro = os.path.commonpath([boveda, destino]) == boveda and destino != boveda
                    if dentro and destino.lower().endswith(".md"):
                        os.makedirs(os.path.dirname(destino), exist_ok=True)
                        with open(destino, "w", encoding="utf-8") as f:
                            f.write(contenido)
                except (ValueError, OSError):
                    pass

        return {**_entrada_publica(entrada_actualizada), "contenido": contenido}


__all__ = ["BovedaObsidianAdapter"]
