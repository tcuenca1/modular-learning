"""Lectura de configuraciones de Cisco IOS (`show running-config`) y su resumen por dispositivo.
Lo usa `CiscoPlugin`."""

from __future__ import annotations

import re
from typing import Any


def parsear_configuracion_ios(texto: str) -> dict[str, Any]:
    """
    Parsea una configuración Cisco IOS ('show running-config') o un registro de comandos CLI.
    Extrae hostname, VLANs, interfaces (IP, descripción, modo, vlan), enrutamiento y ACLs.
    """
    lineas = texto.splitlines()
    hostname: str | None = None
    interfaces: list[dict[str, Any]] = []
    vlans: list[dict[str, str]] = []
    enrutamiento: list[str] = []
    acls: list[str] = []
    comandos_cli: list[str] = []

    interfaz_actual: dict[str, Any] | None = None
    vlan_actual: dict[str, str] | None = None
    enrutador_actual: dict[str, Any] | None = None

    for linea_raw in lineas:
        linea = linea_raw.strip()
        if not linea or linea.startswith(("!", "Building configuration")):
            continue

        # Detección de comandos en prompts interactivos (Router# o SW(config)#)
        prompt_match = re.search(
            r"^([A-Za-z0-9_-]+)(?:\([a-z0-9-]+\))?[#>]+\s*(.*)$", linea, re.IGNORECASE
        )
        if prompt_match:
            host_detectado, cmd = prompt_match.groups()
            if not hostname and host_detectado.lower() not in ["router", "switch"]:
                hostname = host_detectado
            if cmd:
                comandos_cli.append(cmd.strip())
                linea = cmd.strip()

        # 1. Hostname
        host_match = re.match(r"^hostname\s+([^\s!]+)", linea, re.IGNORECASE)
        if host_match:
            hostname = host_match.group(1).strip()
            continue

        # 2. VLANs (vlan 10, name Sistemas)
        vlan_match = re.match(r"^vlan\s+(\d+)", linea, re.IGNORECASE)
        if vlan_match:
            if vlan_actual:
                vlans.append(vlan_actual)
            vlan_actual = {"id": vlan_match.group(1), "nombre": f"VLAN {vlan_match.group(1)}"}
            continue
        if vlan_actual and linea.lower().startswith("name "):
            vlan_actual["nombre"] = linea[5:].strip()
            vlans.append(vlan_actual)
            vlan_actual = None
            continue

        # 3. Interfaces
        int_match = re.match(r"^interface\s+([A-Za-z0-9/.-]+)", linea, re.IGNORECASE)
        if int_match:
            if interfaz_actual:
                interfaces.append(interfaz_actual)
            interfaz_actual = {
                "nombre": int_match.group(1),
                "ip": None,
                "descripcion": None,
                "modo": None,
                "vlan": None,
                "trunk_vlans": None,
                "shutdown": False,
            }
            continue

        if interfaz_actual:
            if linea.lower().startswith("ip address "):
                partes = linea.split()
                if len(partes) >= 4:
                    interfaz_actual["ip"] = f"{partes[2]} {partes[3]}"
                elif len(partes) >= 3:
                    interfaz_actual["ip"] = partes[2]
            elif linea.lower().startswith("description "):
                interfaz_actual["descripcion"] = linea[12:].strip()
            elif "switchport mode" in linea.lower():
                modo = "trunk" if "trunk" in linea.lower() else "access"
                interfaz_actual["modo"] = modo
            elif "switchport access vlan" in linea.lower():
                vlan_id = linea.split()[-1]
                interfaz_actual["vlan"] = vlan_id
            elif "switchport trunk allowed vlan" in linea.lower():
                interfaz_actual["trunk_vlans"] = linea.split()[-1]
            elif linea.lower() == "shutdown":
                interfaz_actual["shutdown"] = True
            elif linea.lower() == "no shutdown":
                interfaz_actual["shutdown"] = False
            elif not linea_raw.startswith(" ") and not linea_raw.startswith("\t"):
                # Salida del bloque de interfaz
                interfaces.append(interfaz_actual)
                interfaz_actual = None

        # 4. Enrutamiento
        router_match = re.match(r"^router\s+([A-Za-z0-9_-]+)(?:\s+(\d+))?", linea, re.IGNORECASE)
        if router_match:
            proto, proceso = router_match.groups()
            enrutador_actual = {"proto": proto.upper(), "proceso": proceso or "", "redes": []}
            continue

        if enrutador_actual:
            if linea.lower().startswith("network "):
                enrutador_actual["redes"].append(linea[8:].strip())
            elif linea.lower().startswith("version "):
                enrutador_actual["version"] = linea[8:].strip()
            elif not linea_raw.startswith(" ") and not linea_raw.startswith("\t"):
                redes_str = (
                    ", ".join(enrutador_actual["redes"])
                    if enrutador_actual["redes"]
                    else "sin redes definidas"
                )
                id_str = (
                    f" proceso {enrutador_actual['proceso']}" if enrutador_actual["proceso"] else ""
                )
                enrutamiento.append(f"{enrutador_actual['proto']}{id_str} (redes: {redes_str})")
                enrutador_actual = None

        if linea.lower().startswith("ip route "):
            enrutamiento.append(f"Ruta estática: {linea[9:].strip()}")

        # 5. ACLs
        if linea.lower().startswith("access-list ") or linea.lower().startswith("ip access-list "):
            acls.append(linea)

    # Limpiezas finales de bloques abiertos
    if vlan_actual:
        vlans.append(vlan_actual)
    if interfaz_actual:
        interfaces.append(interfaz_actual)
    if enrutador_actual:
        redes_str = (
            ", ".join(enrutador_actual["redes"])
            if enrutador_actual["redes"]
            else "sin redes definidas"
        )
        id_str = f" proceso {enrutador_actual['proceso']}" if enrutador_actual["proceso"] else ""
        enrutamiento.append(f"{enrutador_actual['proto']}{id_str} (redes: {redes_str})")

    return {
        "hostname": hostname or "Equipo Cisco",
        "vlans": vlans,
        "interfaces": interfaces,
        "enrutamiento": enrutamiento,
        "acls": acls,
        "comandos_cli": comandos_cli[:15],
    }


def formatear_resumen_dispositivo(datos: dict[str, Any]) -> str:
    """Convierte los datos parseados de un equipo en un resumen Markdown conciso."""
    lineas = [f"#### 📟 Equipo: {datos['hostname']}"]

    if datos["vlans"]:
        vlan_items = [f"VLAN {v['id']} ({v['nombre']})" for v in datos["vlans"]]
        lineas.append(f"- **VLANs configuradas:** {', '.join(vlan_items)}")

    if datos["interfaces"]:
        lineas.append("- **Interfaces activas:**")
        for iface in datos["interfaces"]:
            detalles = []
            if iface["ip"]:
                detalles.append(f"IP {iface['ip']}")
            if iface["modo"]:
                detalles.append(f"Modo {iface['modo']}")
            if iface["vlan"]:
                detalles.append(f"VLAN {iface['vlan']}")
            if iface["trunk_vlans"]:
                detalles.append(f"VLANs troncal: {iface['trunk_vlans']}")
            if iface["descripcion"]:
                detalles.append(f"'{iface['descripcion']}'")
            if iface["shutdown"]:
                detalles.append("⚠️ Administrativamente apagada")

            detalle_str = f" ({', '.join(detalles)})" if detalles else ""
            lineas.append(f"  - `{iface['nombre']}`{detalle_str}")

    if datos["enrutamiento"]:
        lineas.append("- **Protocolos de enrutamiento y rutas:**")
        for r in datos["enrutamiento"]:
            lineas.append(f"  - {r}")

    if datos["acls"]:
        lineas.append(
            f"- **Listas de control de acceso (ACLs):** {len(datos['acls'])} reglas detectadas"
        )
        for acl in datos["acls"][:3]:
            lineas.append(f"  - `{acl}`")

    if datos["comandos_cli"]:
        lineas.append(
            f"- **Historial reciente de comandos ejecutados:** {len(datos['comandos_cli'])} comandos"
        )
        for cmd in datos["comandos_cli"][:5]:
            lineas.append(f"  - `{cmd}`")

    return "\n".join(lineas)


__all__ = [
    "formatear_resumen_dispositivo",
    "parsear_configuracion_ios",
]
