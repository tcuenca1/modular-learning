"""Adaptador práctico para Redes, Conmutación y Cisco Packet Tracer."""

from __future__ import annotations

import os
import re

from modular_learning.core.ports.plugin_practico import PluginMetadatos, PluginPracticoBase
from modular_learning.infrastructure.persistence.almacen import DocumentoJson
from modular_learning.infrastructure.plugins.cisco_ios import (
    formatear_resumen_dispositivo,
    parsear_configuracion_ios,
)

METADATOS = PluginMetadatos(
    id="cisco",
    nombre="Cisco Packet Tracer",
    opcion_key="Cisco (Actividades)",
    categoria="Redes y Telecomunicaciones",
    descripcion=(
        "Extrae topologías, VLANs, interfaces y enrutamiento desde show running-config "
        "y comandos IOS."
    ),
    materia_defecto="tecnologias-de-conmutacion-i",
    claves_seleccion=("cisco", "redes"),
    tipos_archivo=("cisco", "redes"),
    palabras_clave=("redes", "conmutacion", "cisco", "routing", "packet tracer"),
    carpeta_convencional="Tecnologias de Conmutacion I",
    etiqueta="Cisco",
    titulo_sincronizacion="Sincronización de Redes y Packet Tracer",
    texto_sin_contexto="Sin actividades registradas.",
    limite_contexto=1000,
    orden_sincronizacion=1,
)


class CiscoPlugin(PluginPracticoBase):
    """Adaptador práctico para Redes, Conmutación y Cisco Packet Tracer."""

    @property
    def metadatos(self) -> PluginMetadatos:
        return METADATOS

    def __init__(self, memoria: DocumentoJson | None = None):
        self._memoria = memoria or DocumentoJson("plugins/cisco_memoria.json")

    def guardar_contexto_extraido(self, metadatos: str) -> None:
        metadatos = metadatos.strip()
        if not metadatos:
            return

        historial = self._memoria.leer([])
        if not isinstance(historial, list):
            historial = []

        historial.append(metadatos)
        historial = historial[-5:]

        try:
            self._memoria.escribir(historial, sangria=4)
        except Exception as e:
            print(f"⚠️ No se pudo guardar la memoria del plugin Cisco: {e}")

    def cargar_contexto_reciente(self) -> str:
        try:
            historial = self._memoria.leer(None)
            if historial is None:
                self._sincronizar_desde_vault()
                historial = self._memoria.leer([])
            if isinstance(historial, list) and historial:
                return "\n\n".join(historial)
        except Exception:
            pass
        return ""

    def analizar_archivo(self, ruta_archivo: str) -> str:
        """Lee un archivo de configuración Cisco IOS o de comandos y extrae su estructura."""
        if not os.path.isfile(ruta_archivo):
            return f"⚠️ Archivo no encontrado: {ruta_archivo}"
        try:
            with open(ruta_archivo, "r", encoding="utf-8", errors="replace") as f:
                contenido = f.read()
        except Exception as e:
            return f"⚠️ Error leyendo {ruta_archivo}: {e}"

        datos = parsear_configuracion_ios(contenido)
        return formatear_resumen_dispositivo(datos)

    def analizar_carpeta(self, ruta_carpeta: str) -> str:
        """
        Escanea la carpeta de actividades de Cisco buscando archivos de configuración (.txt, .cfg, .ios, .log, .md).
        Extrae y resume la topología real de los equipos para el tutor.
        """
        if not os.path.isdir(ruta_carpeta):
            return f"⚠️ La carpeta configurada para Cisco no existe: {ruta_carpeta}"

        archivos_encontrados: list[str] = []
        extensiones_validas = {".txt", ".cfg", ".ios", ".log", ".md", ".conf"}

        for root, _, files in os.walk(ruta_carpeta):
            for file in files:
                if any(file.lower().endswith(ext) for ext in extensiones_validas):
                    archivos_encontrados.append(os.path.join(root, file))

        if not archivos_encontrados:
            return f"⚠️ No se encontraron archivos de configuración Cisco (.cfg, .txt, .ios, .log) en {ruta_carpeta}"

        resumenes: list[str] = []
        equipos_detectados: list[str] = []

        for ruta in archivos_encontrados[:8]:  # Limitar a 8 archivos de configuración
            resumen = self.analizar_archivo(ruta)
            if "Equipo:" in resumen:
                resumenes.append(f"**Archivo:** `{os.path.basename(ruta)}`\n{resumen}")
                # Buscar hostname
                m = re.search(r"Equipo:\s+([^\n\r]+)", resumen)
                if m:
                    equipos_detectados.append(m.group(1).strip())

        if not resumenes:
            return f"⚠️ Los archivos encontrados en {ruta_carpeta} no contenían configuraciones Cisco IOS válidas."

        texto_final = (
            f"### 🌐 Topología y Configuraciones Cisco IOS Detectadas\n"
            f"- **Carpeta analizada:** `{ruta_carpeta}`\n"
            f"- **Equipos detectados ({len(equipos_detectados)}):** {', '.join(equipos_detectados) or 'Varios'}\n\n"
            + "\n\n".join(resumenes)
        )
        self.guardar_contexto_extraido(texto_final)
        return texto_final

    def _sincronizar_desde_vault(self) -> None:
        """Lee el contexto actual almacenado en el Vault de Obsidian para Tecnologias de Conmutacion I."""
        vault_materia = os.path.join("obsidian_vault", "Tecnologias de Conmutacion I")
        if not os.path.exists(vault_materia):
            return

        elementos_tecnicos = []
        keywords_redes = [
            "switch",
            "router",
            "cli",
            "vlan",
            "stp",
            "ospf",
            "mac",
            "ip",
            "packet tracer",
            "ethernet",
            "interfaz",
            "puerto",
            "puente",
        ]

        try:
            for root, _, files in os.walk(vault_materia):
                for file in files:
                    if file.endswith(".md"):
                        ruta_md = os.path.join(root, file)
                        try:
                            with open(ruta_md, "r", encoding="utf-8") as md_file:
                                lineas = md_file.readlines()
                            for linea in lineas:
                                linea_clean = linea.strip()
                                if (
                                    any(kw in linea_clean.lower() for kw in keywords_redes)
                                    and len(linea_clean) > 20
                                    and not linea_clean.startswith("#")
                                ):
                                    limpia = linea_clean.lstrip("-*# >").strip()
                                    if limpia and limpia not in elementos_tecnicos:
                                        elementos_tecnicos.append(limpia)
                        except Exception:
                            pass

            if elementos_tecnicos:
                resumen_inicial = elementos_tecnicos[:5]
                self.guardar_contexto_extraido(" | ".join(resumen_inicial))
        except Exception as e:
            print(f"⚠️ Error al sincronizar memoria de Cisco desde el Vault: {e}")

    def obtener_instrucciones_ia(self) -> str:
        contexto_extra = self.cargar_contexto_reciente()
        instrucciones = (
            "[ADAPTADOR PRÁCTICO: CISCO PACKET TRACER / REDES]\n"
            "Reglas estrictas de mentoría:\n"
            "1. Enfócate en la configuración real de equipos mediante la CLI de Cisco IOS.\n"
            "2. Detalla paso a paso los modos de comando (User EXEC '>', Privileged EXEC '#', Global Configuration '(config)#', Interface '(config-if)#').\n"
            "3. Explica los protocolos de red involucrados (OSPF, VLANs, STP, ACLs, etc.) con topologías lógicas claras.\n"
            "4. Proporciona comandos exactos y funcionales adaptados para simulaciones en Cisco Packet Tracer.\n"
        )
        if contexto_extra:
            instrucciones += (
                f"\n[TOPOLOGÍA Y CONFIGURACIÓN REAL DE TUS PRÁCTICAS EN PACKET TRACER]:\n{contexto_extra}\n"
                "DIRECTIVA: Utiliza preferentemente los nombres de los equipos reales, sus interfaces y sus subredes detectadas arriba.\n"
            )
        return instrucciones

    def generar_ejercicio_base(self, tema: str) -> str:
        return (
            f"### 🌐 Ejercicio Práctico de Redes (Cisco Packet Tracer)\n"
            f"- **Tema:** {tema}\n"
            f"- **Topología sugerida:** 2 Routers, 2 Switches y PCs en subredes distintas.\n"
            f"- **Boilerplate de configuración inicial (Router 0):**\n"
            f"```text\n"
            f"enable\n"
            f"configure terminal\n"
            f"hostname R1\n"
            f"interface GigabitEthernet0/0\n"
            f" ip address 192.168.1.1 255.255.255.0\n"
            f" no shutdown\n"
            f"```\n"
        )


__all__ = ["METADATOS", "CiscoPlugin"]
