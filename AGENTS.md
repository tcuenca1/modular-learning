# AGENTS.md — contexto para agentes de código

Instrucciones para cualquier agente (Antigravity, Claude Code, Codex…) que trabaje en este
repositorio. Léelas enteras antes de tocar nada. El trabajo técnico pendiente está en
[docs/PENDIENTES.md](docs/PENDIENTES.md) y las tareas repetibles, en `.agents/skills/`.

## Qué es

Modular Learning es un tutor académico autoalojado: lee el sílabo de una asignatura y lo
convierte en un cronograma por clases. De cada clase cuelga todo lo demás: material
procesado en Markdown, tutoría con IA por pasos, cuestionarios, repaso espaciado (SM-2) y guías
offline en PDF. Dos interfaces sobre el mismo núcleo: la web `ml-web` (FastAPI + React) y la
CLI `ml` (Typer). La IA es Google Gemini por defecto (o una API compatible con OpenAI).

- Repositorio público: `github.com/tcuenca1/modular-learning`, licencia **AGPL-3.0-or-later**
  (PyMuPDF, una dependencia, también es AGPL).
- Versión publicada: **1.0.0** (tag `v1.0.0`). Lo hecho después está en `CHANGELOG.md`, bajo
  «Sin publicar».
- Despliegue del autor: Render (imagen Docker) + Neon (PostgreSQL), con login y pocas cuentas
  de confianza. El autor decide cuándo publicitarlo; no lo abras al público por tu cuenta.
- Prioridad actual del autor: **que las funcionalidades existentes funcionen al 100 % y sin
  errores**, antes que añadir cosas nuevas.

## Reglas que no se negocian

1. **No leas, imprimas ni subas `.env`.** Contiene `GEMINI_API_KEY`. Tampoco cadenas de
   conexión de Neon ni contraseñas: si hacen falta, las pone el autor.
2. **`data/` son datos reales del autor** (salvo `data/examples/`). Para probar a mano, copia
   `data/examples` a una carpeta temporal y apunta `ML_DATA_DIR` a ella.
3. **La IA cuesta cuota real.** Tutoría, cuestionarios, guías, ingesta y lectura de sílabos
   llaman a Gemini. En tests usa siempre el `FakeLLM`; no hagas llamadas reales salvo que el
   autor lo pida (por ejemplo `scripts/evaluar_ia.py` sin `--simulado`).
4. **La ingesta y el cierre de una tutoría escriben notas** en la carpeta de Obsidian que
   tenga configurada la instancia. Nunca los ejecutes contra la configuración real del autor.
5. **Privacidad:** nada personal en el repositorio (correos, rutas de usuario, nombres reales,
   material de asignaturas). Los commits usan el correo *noreply* de GitHub del autor.
6. **No hagas push ni publiques una versión sin que el autor lo pida.** Trabaja en una rama si
   el autor lo prefiere; hasta ahora se ha trabajado directamente en `main` con su permiso.
7. **No toques la carpeta antigua `modular-learning`** (historial privado con datos
   personales). Su remoto apunta a `modular-learning-private`; este repositorio es el público.
8. **Lo personal va al repositorio privado**, nunca a este: bitácoras de sesión, capturas con
   datos, notas del autor y la versión completa de los pendientes (con sus decisiones y planes
   de despliegue). Van a `modular-learning-private`, carpeta `nube/`, en un PR propio. Aquí
   solo queda `docs/PENDIENTES.md` con lo técnico.

## Estructura

```text
backend/src/modular_learning/
├── core/                 núcleo: no hace I/O
│   ├── domain/           reglas puras (materias, cronograma, usuarios, repaso, guías, rutas…)
│   ├── ports/            interfaces abstractas (LLMPort, repositorios, LectorDocumentosPort…)
│   ├── application/      casos de uso (un servicio por área: tutoria, silabo, ingesta…)
│   └── prompts/          plantillas de prompt en Markdown (01_… a 08_…)
├── infrastructure/       adaptadores: Gemini, almacén (archivos o PostgreSQL), documentos,
│                         LibreOffice, PDF, plugins prácticos, scrypt
├── apps/api/             FastAPI: routers, middlewares de seguridad, sesión, actividad
├── apps/cli/             Typer: comandos `ml`
└── bootstrap.py          composition root: arma el contenedor de dependencias
frontend/src/             React 19 + TypeScript + Tailwind v4 + Vite (vistas en views/)
data/examples/            datos sintéticos de ejemplo
evaluacion_ia/            casos fijos para medir la calidad de la IA
scripts/                  evaluar_ia.py, migrar_datos.py, generar_manual.py
docs/                     ARCHITECTURE.md, DESPLIEGUE.md, manual/, PENDIENTES.md
```

## Arquitectura (hexagonal)

- `core` no importa `infrastructure` ni `apps`. Lo comprueban **3 contratos de
  import-linter** en `backend/pyproject.toml`; deben seguir en verde.
- En `core/` no puede haber `open`, `os.walk`, `os.listdir`, `os.remove`, `os.stat`,
  `os.path.isdir/isfile/exists`, `print` ni `settings`. `os.path.join/splitext/basename` sí.
  Si el núcleo necesita el disco: método nuevo en un puerto, implementación en
  `infrastructure/` y la misma en el fake de `backend/tests/unit/application/fake_adapters.py`.
- Todo dato persistente pasa por `AlmacenDocumentos` (`infrastructure/persistence/almacen.py`):
  archivos en `ML_DATA_DIR` o la tabla `documentos` de PostgreSQL si hay `DATABASE_URL`. Con
  login, `AlmacenPorCuenta` antepone `cuentas/<id>/` a cada clave: cada cuenta ve solo lo suyo.
  Para documentos JSON usa `DocumentoJson` y su `bloqueo()`.
- Leer-modificar-escribir de un cronograma: usa `CronogramaRepo.actualizar_cronograma(materia,
  funcion)`, que es atómico. No hagas `obtener_cronograma` + `guardar_cronograma` si entre medias
  hay una llamada lenta (IA): decide sobre una copia y aplica después.
- El contenedor (`bootstrap.build_container`) es el único sitio que instancia adaptadores.
  El LLM va envuelto en `LLMConCuota` (cuota diaria por cuenta).
- Estado en memoria del proceso (asume **un solo proceso**): sesiones de tutoría
  (`SessionStore`, que además las guarda con el puerto `SesionesTutoriaRepo` para sobrevivir a un
  reinicio), generaciones de pasos en segundo plano (`apps/api/generacion.py`),
  limitadores de intentos de login y la caché de PostgreSQL (30 s).

## Convenciones

- **Idioma:** código, identificadores, docstrings, mensajes y commits en **español**. La
  interfaz y la documentación, en español; el README tiene un resumen en inglés.
- **Commits:** Conventional Commits en español y **sin tildes** (`fix(web): ...`,
  `feat(cuentas): ...`). Cuerpo con el porqué y el nombre del test que lo cubre. Un commit por
  cambio lógico.
- **Python:** ≥ 3.10, líneas de 100, `from __future__ import annotations`, `__all__` explícito,
  `ruff` (lint y formato). Los errores previstos del núcleo heredan de una familia de
  `core/domain/errores.py` (`DatoInvalido` 422, `NoEncontrado` 404, `Conflicto` 409,
  `NoPermitido` 403, `DemasiadasSolicitudes` 429) y el manejador central los traduce: no hace
  falta capturarlos en el router. El resto se traduce con `error_cliente` / `error_interno`
  (`apps/api/errores.py`), que no filtran rutas del servidor.
- **Frontend:** componentes de función, Tailwind, iconos de `lucide-react`, avisos con
  `sonner`. Animaciones solo con `transform`/`opacity` y dentro de
  `@media (prefers-reduced-motion: no-preference)` (lo comprueba `lib/movimiento.test.ts`).
  Accesibilidad: etiquetas en todos los campos, objetivos táctiles ≥ 44 px, foco visible.
- **Documentación:** si un cambio altera algo descrito en `README.md`, `docs/DESPLIEGUE.md` o
  el manual, actualiza ese párrafo en el mismo commit. Anota el cambio en `CHANGELOG.md` bajo
  «Sin publicar» (Añadido / Cambiado / Corregido / Eliminado).
- **Cada cambio trae su test.** Los unitarios usan los fakes, nunca el LLM real.

## Comandos

Desde la raíz, con el entorno virtual activo (`venv`):

```bash
pip install -e "./backend[all]"                       # instalar
python -m pytest -q backend                           # tests del backend
python -m ruff check backend && python -m ruff format --check backend
lint-imports --config backend/pyproject.toml          # contratos de arquitectura
cd frontend && npm ci && npm run lint && npm test && npm run build && cd ..
ml-web                                                # web en http://127.0.0.1:8000
```

Particularidades en Windows:
- `lint-imports.exe` puede fallar en silencio; usa
  `python -c "import sys; from importlinter.cli import lint_imports_command; sys.argv=['lint-imports','--config','backend/pyproject.toml']; lint_imports_command()"`.
- Redirige la salida de pytest a un archivo si es larga.
- Los menús interactivos de la CLI no funcionan en Git Bash (usa PowerShell o Windows Terminal).
- El CI instala la **última** versión de ruff: actualiza la local (`pip install -U ruff`) si el
  CI marca reglas que tú no ves.

El CI (`.github/workflows/ci.yml`) ejecuta: Python 3.10/3.12/3.15 (ruff, formato, contratos,
pytest con PostgreSQL), frontend (lint, tests, build), construye y arranca la imagen Docker, y
una auditoría de dependencias informativa (hoy solo marca `picomatch`, de las herramientas de
compilación, sin corrección publicada).

## Tests

- **Backend:** `backend/tests/unit` (servicios con fakes) e `integration` (API con
  `TestClient`, adaptadores reales en `tmp_path`). Para la API con login, define
  `ML_REQUIERE_ACCESO=1`, `ML_USUARIO`, `ML_CONTRASENA` y `ML_DATA_DIR` con `monkeypatch`.
- **Frontend:** lógica pura en `src/lib/*.test.ts`. Vistas con Testing Library + jsdom: el
  archivo empieza con `// @vitest-environment jsdom` e importa `@/test/preparar`; la API se
  simula con `vi.mock('@/api/client', ...)`.
  - Trampa conocida: un `vi.fn` que **lanza** o se rechaza marca el test como fallido aunque la
    vista capture el error. Sustituye el método por una función `async` propia y restáuralo
    con `onTestFinished` (ver `LoginView.test.tsx`).
- **Calidad de la IA:** `python scripts/evaluar_ia.py --simulado` (sin cuota, lo ejecutan los
  tests) o sin `--simulado` (usa Gemini). Ver `evaluacion_ia/README.md`.
- **Prueba en vivo:** copia `data/examples` a una carpeta temporal, arranca
  `python -c "from modular_learning.apps.api.main import run; run()"` con `ML_DATA_DIR` y
  `WEB_PORT` propios, y sin `GEMINI_API_KEY`. Detalles en la skill `probar-en-vivo`.

## Seguridad (lo que ya existe; no lo debilites)

- `ml-web` escucha en `127.0.0.1`; se niega a arrancar en otra dirección sin login
  (`comprobar_arranque`). `ML_ACEPTO_SIN_LOGIN=1` lo fuerza.
- Middlewares (`apps/api/seguridad.py`): hosts permitidos, mismo origen para `/api/`, tope de
  cuerpo (2 MB JSON, `ML_MAX_SUBIDA_MB` en subidas), CSP sin dominios externos, HSTS en la nube.
- Cuentas: scrypt; sesiones firmadas **y registradas en el servidor** (se pueden cerrar una a
  una); 15 intentos/min por origen y freno global de 60/min, ambos antes del hash, 5 por origen+usuario; con 20 fallos en una cuenta, un intento cada 45 s para orígenes
  desconocidos (los conocidos entran) y espera progresiva por origen,
  20 por origen. IP real con `ML_PROXIES_CONFIABLES`.
- Registro propio desactivado por defecto (`ML_CODIGO_REGISTRO` o `ML_REGISTRO_ABIERTO`),
  `ML_MAX_CUENTAS`, cuota diaria de IA por cuenta (`ML_CUOTA_IA_DIARIA`, 100).
- En la nube no se devuelven rutas del servidor (`sin_rutas_del_servidor`, `sin_rutas`).
- Registro de actividad para el administrador (30 días): accesos con IP y navegador, acciones
  por cuenta y visitas sin sesión (solo el número).

Todas las variables de entorno están en la tabla de `docs/DESPLIEGUE.md` y en `.env.example`.

## Decisiones tomadas (no las reabras sin preguntar)

- AGPL-3.0-or-later; donaciones solo como agradecimiento (GitHub Sponsors en `FUNDING.yml`).
- Repositorio público nacido de una instantánea limpia (sin el historial antiguo).
- Web y CLI en el mismo repositorio; versión semántica con tags anotados y GitHub Releases.
- Fuentes servidas desde la app (`@fontsource`), sin peticiones a Google.
- Portada pública en `/` cuando hay login y no hay sesión; acceso en `/entrar`.
- KaTeX forzado a una sola versión con `overrides` en `package.json` (seguridad).
- `MaterialView` y `SilabosView` ya están partidas en paneles y hooks (`views/material/`,
  `views/silabos/`); el dominio se tipa con los `TypedDict` de `core/domain/tipos.py`.
- Gemini es el proveedor de IA por defecto; el segundo modelo es `GEMINI_MODELO_RESPALDO` (se
  usa si el principal sigue saturado). Con `ML_PROVEEDOR_IA=openai` se usa
  `infrastructure/llm/openai_compatible.py` (cualquier API compatible con la de OpenAI).

## Cómo trabajar con el autor

- Responde en español, claro y sin jerga innecesaria; explica el porqué de las decisiones.
- Antes de cambios grandes o de diseño, propón el plan y espera su visto bueno.
- Al terminar: qué cambió, cómo lo verificaste (con la salida real), qué **no** verificaste
  y qué queda pendiente. No digas que algo funciona si no lo probaste.
- Mantén `docs/PENDIENTES.md` al día: borra lo terminado y anota lo que descubras fuera del
  alcance de la tarea en «Hallazgos».
