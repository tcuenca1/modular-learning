"""Mide la calidad de las respuestas de la IA con casos fijos (`evaluacion_ia/casos.json`).

Sirve para saber si un cambio de prompt o de modelo mejora o empeora el resultado. Cada caso
comprueba cosas objetivas (número de clases, parciales detectados, temas presentes…) y el
informe dice cuáles pasan.

Uso, desde la raíz con el entorno virtual activo:

    python scripts/evaluar_ia.py              # usa Gemini: consume cuota (unas 8 consultas)
    python scripts/evaluar_ia.py --simulado   # sin IA, para comprobar que el script funciona
    python scripts/evaluar_ia.py --json informe.json

No toca tus datos: trabaja en una carpeta temporal. Sale con código 1 si falla alguna
comprobación.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_CASOS = RAIZ / "evaluacion_ia"


@dataclass
class Comprobacion:
    nombre: str
    ok: bool
    detalle: str = ""


@dataclass
class ResultadoCaso:
    caso: str
    comprobaciones: list[Comprobacion] = field(default_factory=list)
    segundos: float = 0.0
    error: str = ""

    @property
    def ok(self) -> bool:
        return not self.error and all(c.ok for c in self.comprobaciones)

    def comprobar(self, nombre: str, ok: bool, detalle: str = "") -> None:
        self.comprobaciones.append(Comprobacion(nombre, bool(ok), detalle))


def _contiene(texto: str, palabras: list[str]) -> list[str]:
    bajo = texto.lower()
    return [p for p in palabras if p.lower() in bajo]


# ----------------------------------------------------------------------------- casos
def caso_silabo(contenedor: Any, datos: dict[str, Any]) -> ResultadoCaso:
    r = ResultadoCaso("Lectura de sílabo")
    servicio = contenedor.silabo_service
    cronograma = servicio.extraer_cronograma(str(CARPETA_CASOS / datos["archivo"]), datos["materia"])
    clases = [c for c in cronograma["clases"] if isinstance(c, dict)]
    temas = [str(c.get("tema", "")) for c in clases]

    n = len(clases)
    r.comprobar(
        f"Entre {datos['clases_minimas']} y {datos['clases_maximas']} clases",
        datos["clases_minimas"] <= n <= datos["clases_maximas"],
        f"{n} clases",
    )
    todos = " | ".join(temas)
    faltan = [t for t in datos["temas_obligatorios"] if t.lower() not in todos.lower()]
    r.comprobar("Están los temas clave", not faltan, f"faltan: {', '.join(faltan)}" if faltan else "")
    sobran = _contiene(todos, datos["temas_prohibidos"])
    r.comprobar(
        "Las filas que solo son examen no son clases",
        not sobran,
        f"aparecen: {', '.join(sobran)}" if sobran else "",
    )
    primera = str(clases[0].get("fecha", "")) if clases else ""
    r.comprobar("Fecha de la primera clase", primera == datos["primera_fecha"], primera)

    cortes = servicio.separar_parciales(copy.deepcopy(clases))
    esperados = datos["parciales"]
    r.comprobar(
        f"Detecta {len(esperados)} parciales",
        len(cortes) == len(esperados),
        ", ".join(nombre for _, nombre in cortes) or "ninguno",
    )
    for esperado, (indice, nombre) in zip(esperados, cortes, strict=False):
        tema = temas[indice] if indice < len(temas) else ""
        r.comprobar(
            f"«{nombre}» termina en la clase correcta",
            esperado["nombre_contiene"].lower() in nombre.lower()
            and esperado["ultima_clase_contiene"].lower() in tema.lower(),
            f"última clase: {tema}",
        )
    return r


def caso_cronograma(contenedor: Any, datos: dict[str, Any]) -> ResultadoCaso:
    r = ResultadoCaso("Cronograma desde el nombre")
    borrador = contenedor.silabo_service.generar_cronograma(
        datos["materia"], datos["clases"], datos["nivel"]
    )
    clases = borrador["clases"]
    temas = [c["tema"] for c in clases]
    r.comprobar(f"Exactamente {datos['clases']} clases", len(clases) == datos["clases"], str(len(clases)))
    r.comprobar(
        "Temas sin repetir",
        len({t.lower() for t in temas}) == len(temas),
        "" if len(set(temas)) == len(temas) else "hay temas repetidos",
    )
    r.comprobar(
        "Cada clase tiene objetivo",
        all(c.get("objetivo") for c in clases),
        f"{sum(1 for c in clases if not c.get('objetivo'))} sin objetivo",
    )
    encontradas = _contiene(" ".join(temas + [c.get("contenido", "") for c in clases]), datos["alguna_palabra"])
    r.comprobar("Habla de la materia", bool(encontradas), ", ".join(encontradas))
    return r


def caso_tutoria(contenedor: Any, datos: dict[str, Any]) -> ResultadoCaso:
    r = ResultadoCaso("Tutoría: ruta y primera explicación")
    servicio = contenedor.tutoria_service
    sesion = servicio.iniciar_sesion(
        sesion_id="evaluacion", materia=datos["materia"], tema=datos["tema"], nivel_profundidad="INTERMEDIO"
    )
    n = len(sesion.pasos)
    r.comprobar(
        f"Ruta de {datos['pasos_minimos']} a {datos['pasos_maximos']} pasos",
        datos["pasos_minimos"] <= n <= datos["pasos_maximos"],
        f"{n} pasos",
    )
    r.comprobar(
        "Cada paso tiene título",
        all(str(p.get("titulo", "")).strip() for p in sesion.pasos),
    )
    explicacion = servicio.explicar_paso(sesion, 0)
    r.comprobar(
        f"Explicación de al menos {datos['caracteres_minimos']} caracteres",
        len(explicacion) >= datos["caracteres_minimos"],
        f"{len(explicacion)} caracteres",
    )
    encontradas = _contiene(explicacion, datos["alguna_palabra"])
    r.comprobar("Explica el tema pedido", bool(encontradas), ", ".join(encontradas))
    return r


CASOS = {"silabo": caso_silabo, "cronograma": caso_cronograma, "tutoria": caso_tutoria}


# ----------------------------------------------------------------------------- IA simulada
class IASimulada:
    """Respuestas fijas y correctas: comprueban el script, no la calidad de la IA."""

    def generar_json_estructurado(self, prompt: str) -> Any:
        if "Sección del Sílabo" in prompt:
            temas = [
                ("03/03/2027", "Modelo OSI y arquitectura TCP/IP", ""),
                ("10/03/2027", "Direccionamiento IPv4", ""),
                ("17/03/2027", "Subredes y VLSM", ""),
                ("24/03/2027", "Conmutación Ethernet", ""),
                ("31/03/2027", "VLAN y enlaces troncales", "Parcial 1"),
                ("14/04/2027", "Enrutamiento estático", ""),
                ("21/04/2027", "Enrutamiento dinámico y OSPF", ""),
                ("28/04/2027", "Listas de control de acceso", ""),
                ("05/05/2027", "NAT y DHCP", ""),
                ("12/05/2027", "IPv6", ""),
                ("19/05/2027", "Seguridad en redes", "Examen final"),
            ]
            return [
                {"fecha": f, "tema": t, "objetivo": "o", "contenido": "c", "estado": "pendiente", "fin_parcial": p}
                for f, t, p in temas
            ]
        if "clases de introducción" in prompt or "Diseña" in prompt or "num_clases" in prompt or "Bases de Datos" in prompt:
            temas = ["Modelo relacional", "SQL básico", "Consultas con JOIN", "Normalización",
                     "Índices", "Transacciones", "Procedimientos", "Seguridad de datos"]
            return [{"tema": t, "objetivo": "o", "contenido": "c"} for t in temas]
        return {"pasos": [{"titulo": f"Paso {i}", "descripcion": "d"} for i in range(1, 5)]}

    def generar_texto(self, prompt: str, contexto_previo: Any = None, **_: Any) -> str:
        return "La máscara de subred /24 (255.255.255.0) separa la parte de red de la de host. " * 8

    def generar_texto_con_archivo(self, archivo_inline: dict, prompt: str) -> str:
        return self.generar_texto(prompt)

    def generar_respuesta_stream(self, prompt: str, contexto_previo: Any = None):
        yield self.generar_texto(prompt)


# ----------------------------------------------------------------------------- ejecución
def preparar(simulado: bool) -> Any:
    sys.path.insert(0, str(RAIZ / "backend" / "src"))
    from modular_learning import settings

    if not simulado:
        settings.cargar_entorno()  # la clave de IA; antes de quitar lo de abajo, no después
    # Datos en una carpeta temporal y sin cuentas: no se toca nada del usuario (ni su base de
    # datos, aunque el `.env` tenga DATABASE_URL)
    os.environ["ML_DATA_DIR"] = tempfile.mkdtemp(prefix="ml_evaluacion_")
    os.environ.pop("ML_REQUIERE_ACCESO", None)
    os.environ.pop("DATABASE_URL", None)
    from modular_learning import bootstrap

    contenedor = bootstrap.build_container()
    if simulado:
        ia = IASimulada()
        for servicio in (contenedor.silabo_service, contenedor.tutoria_service):
            servicio.llm = ia
    return contenedor


def ejecutar(simulado: bool, solo: list[str] | None = None) -> list[ResultadoCaso]:
    casos = json.loads((CARPETA_CASOS / "casos.json").read_text(encoding="utf-8"))
    contenedor = preparar(simulado)
    resultados: list[ResultadoCaso] = []
    for clave, funcion in CASOS.items():
        if solo and clave not in solo:
            continue
        inicio = time.perf_counter()
        try:
            resultado = funcion(contenedor, casos[clave])
        except Exception as e:  # un caso roto no detiene los demás
            resultado = ResultadoCaso(clave, error=f"{type(e).__name__}: {e}")
        resultado.segundos = round(time.perf_counter() - inicio, 1)
        resultados.append(resultado)
    return resultados


def imprimir(resultados: list[ResultadoCaso]) -> None:
    for r in resultados:
        estado = "OK " if r.ok else "MAL"
        print(f"\n[{estado}] {r.caso} ({r.segundos} s)")
        if r.error:
            print(f"   ✗ error: {r.error}")
        for c in r.comprobaciones:
            marca = "✓" if c.ok else "✗"
            print(f"   {marca} {c.nombre}" + (f" — {c.detalle}" if c.detalle else ""))
    total = sum(len(r.comprobaciones) for r in resultados)
    bien = sum(c.ok for r in resultados for c in r.comprobaciones)
    print(f"\n{bien}/{total} comprobaciones correctas en {len(resultados)} casos")


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--simulado", action="store_true", help="sin IA real (no consume cuota)")
    parser.add_argument("--caso", action="append", choices=list(CASOS), help="solo estos casos")
    parser.add_argument("--json", help="guarda el informe en este archivo")
    args = parser.parse_args(argumentos)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    resultados = ejecutar(args.simulado, args.caso)
    imprimir(resultados)
    if args.json:
        informe = [
            {**asdict(r), "ok": r.ok, "modelo": os.getenv("GEMINI_MODEL", "") if not args.simulado else "simulado"}
            for r in resultados
        ]
        Path(args.json).write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if all(r.ok for r in resultados) else 1


if __name__ == "__main__":
    raise SystemExit(main())
