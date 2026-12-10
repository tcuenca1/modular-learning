# Modular Learning

[![Licencia: AGPL-3.0](https://img.shields.io/badge/Licencia-AGPL--3.0-blue.svg?style=flat)](./LICENSE)
[![Python >= 3.10](https://img.shields.io/badge/Python-%3E%3D3.10-3776AB.svg?style=flat)](https://www.python.org/)
[![React 19](https://img.shields.io/badge/React-19-61DAFB.svg?style=flat)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.x-3178C6.svg?style=flat)](https://www.typescriptlang.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg?style=flat)](https://www.docker.com/)

> **Tu semestre dividido en clases, con tutoría y repaso de cada una.**
>
> *Self-hosted study organizer: it turns your syllabus into a class-by-class plan and adds AI tutoring, quizzes, offline study guides and spaced repetition for each class. Interface and docs are in Spanish.*

Modular Learning lee el sílabo de tu asignatura y lo convierte en un cronograma por clases. Cada clase tiene fecha, objetivo y estado, y de ella cuelga todo lo demás: el material que subes, la tutoría con IA, los cuestionarios, la guía para estudiar sin conexión y el repaso espaciado. La IA explica con el contexto de lo que ya viste en clase, no en el vacío.

Tiene dos interfaces sobre el mismo núcleo: una **web** (`ml-web`) y una **línea de comandos** (`ml`).

**Aplicación web:** [modular-learning.onrender.com](https://modular-learning.onrender.com/) *(portada pública; el acceso requiere cuenta o código de invitación)*.

---

## Características principales

- **Plan por clases:** extrae las sesiones de un sílabo `.pdf` o `.docx`, o genera una asignatura desde su nombre. Puedes editar clases y definir los cortes de parcial.
- **Material alineado:** procesa `.pdf`, `.docx`, `.pptx`, `.txt` y `.md`, genera apuntes en Markdown y los asocia a la clase que corresponde.
- **Tutoría por pasos:** explicaciones guiadas de cada clase, con preguntas y resumen final.
- **Guías offline:** cuadernos de estudio en PDF (A5) para una o varias clases.
- **Cuestionarios y repaso espaciado (SM-2):** preguntas sobre lo ya visto y tarjetas programadas.
- **Notas en Markdown:** se guardan en una carpeta que puedes abrir con [Obsidian](https://obsidian.md/). Obsidian es opcional: son archivos Markdown normales.
- **Plugins de contexto práctico (ejemplos):** leen laboratorios de Cisco Packet Tracer, flujos de Node-RED y proyectos web para dar contexto a la tutoría. Se pueden escribir otros implementando `PluginPracticoBase`.

---

## Puesta en marcha

### Requisitos

- **Python** 3.10 o superior.
- **Node.js** 22 o superior y **npm** (para compilar la web).
- **Clave de API de Google Gemini.** Se obtiene en [Google AI Studio](https://aistudio.google.com/), que ofrece un nivel gratuito con límites de uso. Sin clave la aplicación arranca y puedes ver asignaturas, cronogramas y progreso, pero la tutoría, los cuestionarios, la ingesta de material y la lectura de sílabos no funcionan (la web lo avisa en Ajustes).
- **LibreOffice o Microsoft Office** (opcional): convierte presentaciones `.pptx` y documentos `.docx` a PDF antes de enviarlos a la IA (en Windows detecta Microsoft PowerPoint y Word automáticamente si no hay LibreOffice). Sin ellos se extrae el texto y hasta 6 imágenes incrustadas.

Gemini es el proveedor por defecto. También puedes usar cualquier API compatible con la de OpenAI (OpenAI, Groq, OpenRouter, DeepSeek o un modelo local con Ollama o LM Studio) con `ML_PROVEEDOR_IA=openai`; ver [docs/DESPLIEGUE.md](docs/DESPLIEGUE.md#proveedor-de-ia). Esa vía está probada contra un servidor simulado; la calidad de las respuestas depende del modelo que elijas.

### Instalación y ejecución

### 1. Clonar y crear el entorno virtual

```bash
git clone https://github.com/tcuenca1/modular-learning.git
cd modular-learning
python -m venv venv
```

Activa el entorno (hay que hacerlo en cada terminal nueva; `ml` y `ml-web` solo existen con él activo):

```powershell
# Windows (PowerShell)
.\venv\Scripts\Activate.ps1
```

```bash
# Linux / macOS
source venv/bin/activate
```

### 2. Configurar

Copia la plantilla y pon tu clave de Gemini en `GEMINI_API_KEY`:

```powershell
# Windows (PowerShell)
Copy-Item .env.example .env
```

```bash
# Linux / macOS
cp .env.example .env
```

### 3. Instalar y compilar

```bash
pip install -e "./backend[all]"
```

```bash
cd frontend && npm ci && npm run build && cd ..
```

La instalación de Python puede tardar varios minutos sin mostrar avance.

### 4. (Opcional) Cargar los datos de ejemplo

Para ver la aplicación con contenido antes de subir tu sílabo, copia `data/examples` a una carpeta propia y apunta `ML_DATA_DIR` a ella en `.env`. Los pasos están en [data/examples/README.md](data/examples/README.md).

### 5. Arrancar

```bash
ml-web
```

Abre <http://127.0.0.1:8000>. En **Asignaturas** creas una asignatura, subes su sílabo (o generas el cronograma con IA) y subes tu material de clase. Tus notas se guardan en la app y puedes exportarlas en `.zip` desde **Material** o **Ajustes**.

---

## Uso

### Web (`ml-web`) — interfaz principal

`ml-web` es la interfaz recomendada y autocontenida: subes archivos desde el navegador, estudias con tutoría, cuestionarios, repaso espaciado y guías PDF, y descargas tus notas en `.md` o `.zip` sin configurar carpetas locales. Por defecto solo escucha en tu equipo (`127.0.0.1:8000`). Para desarrollar el frontend con recarga en caliente: `cd frontend && npm run dev` (puerto 5173, con proxy a la API).

### App de escritorio (`ml-desktop`) — integración local y Obsidian

Si prefieres una aplicación instalada en tu ordenador con acceso directo a tu carpeta de material, proyectos locales y bóveda de Obsidian (sin editar `.env` ni abrir consola):

- **Instalador Windows (`.exe`):** descárgalo desde la sección de [Releases](https://github.com/tcuenca1/modular-learning/releases/latest).
- **Desde el código fuente:** instala el extra `[desktop]` (`pip install -e "./backend[web,desktop]"`) y ejecuta `ml-desktop`.
- **Empaquetar en Windows:** `python scripts/build_desktop.py --con-instalador`.

### Línea de comandos (`ml`) — herramienta local opcional

`ml` es una interfaz opcional de terminal (extra `[cli]`) enfocada en flujos locales sobre tu disco y tu bóveda de Obsidian. No busca replicar las vistas visuales de la web (calendario, guías PDF, repaso SM-2 ni cuentas):

| Capacidad | Web (`ml-web`) | Desktop (`ml-desktop`) | CLI (`ml`) |
| :--- | :---: | :---: | :---: |
| Asignaturas, calendario, guías PDF y repaso SM-2 | Sí | Sí | — |
| Cuentas multiusuario y despliegue en la nube | Sí | — | — |
| Subida de sílabos/material, notas Markdown y `.zip` | Sí | Sí | — |
| Clave de IA y selector nativo de carpetas desde UI | — | Sí | — |
| Integración directa con carpetas locales, Obsidian y plugins | Solo con `ML_MODO_LOCAL=1` | Sí (por defecto) | Sí (por defecto) |
| Flujos rápidos en terminal (sílabos, tutoría, quiz, stats) | — | — | Sí |

```bash
ml --version          # versión instalada
ml --help             # lista todos los subcomandos
ml config             # ver o configurar rutas locales (--material, --obsidian)
ml silabo             # extrae las clases de un sílabo (alias: ml es)
ml ingestar           # ingesta material hacia tu bóveda de Obsidian (alias: ml im)
ml tutoria            # tutoría guiada en la terminal (alias: ml init)
ml quiz               # cuestionario sobre temas completados (--materia, --cantidad)
ml stats              # progreso por asignatura y plugins activos
ml plugins            # actualiza un plugin práctico local (--carpeta) (alias: ml up)
```

En Windows usa PowerShell, cmd o Windows Terminal: los menús interactivos no funcionan en Git Bash.

### Con Docker

```bash
docker compose up --build
```

Requiere definir antes `POSTGRES_PASSWORD`, `ML_USUARIO` y `ML_CONTRASENA` en `.env`. Los detalles, el despliegue en la nube (Render + Neon) y lo que debes saber antes de exponerlo a Internet están en [docs/DESPLIEGUE.md](docs/DESPLIEGUE.md).

---

## Seguridad

`ml-web` está pensado para uso local. Si lo vas a abrir a otros equipos o a Internet, activa el acceso con cuentas (`ML_REQUIERE_ACCESO=1`) y ponlo detrás de HTTPS: el servidor se niega a escuchar fuera de tu equipo sin login. Lee [docs/DESPLIEGUE.md](docs/DESPLIEGUE.md) y, para reportar una vulnerabilidad, [SECURITY.md](SECURITY.md).

---

## Documentación

- [Manual funcional](docs/manual/MANUAL_FUNCIONAL.md) ([PDF](docs/manual/MANUAL_FUNCIONAL.pdf)): casos de uso y flujos.
- [Arquitectura](docs/ARCHITECTURE.md): capas hexagonales, puertos y adaptadores.
- [Despliegue](docs/DESPLIEGUE.md): Docker, Render + Neon y cuentas.
- [Registro de cambios](CHANGELOG.md).

---

## Arquitectura y estructura del proyecto

Arquitectura hexagonal (puertos y adaptadores): el núcleo (`core/`) no hace I/O y solo conoce interfaces; la IA, el almacenamiento y las interfaces de entrada son adaptadores intercambiables. Tres contratos de `import-linter` lo comprueban en cada cambio.

```text
modular-learning/
├── backend/     Python: núcleo, adaptadores, CLI `ml` y API `ml-web` (y sus tests)
├── frontend/    React 19 + TypeScript + Tailwind CSS v4 + Vite
├── data/        Datos locales; `data/examples` trae datos de ejemplo
├── deploy/      Arranque del contenedor y subida de datos a PostgreSQL
├── scripts/     Migración de datos y generación del manual en PDF
└── docs/        Manual, arquitectura y despliegue
```

---

## Pruebas

Con el entorno virtual activo, desde la raíz:

```bash
python -m pytest -q backend
```

```bash
python -m ruff check backend
```

```bash
lint-imports --config backend/pyproject.toml
```

```bash
cd frontend && npm run lint && npm test && npm run build && cd ..
```

Para medir la calidad de las respuestas de la IA (consume cuota de Gemini), ver [evaluacion_ia/README.md](evaluacion_ia/README.md).

---

## Contribuir

Las contribuciones son bienvenidas. Lee [CONTRIBUTING.md](CONTRIBUTING.md) y el [código de conducta](CODE_OF_CONDUCT.md). Para errores e ideas, abre un issue.

---

## Apoyar el proyecto

El uso es gratuito. Si te resulta útil y quieres apoyarlo, puedes hacerlo con [GitHub Sponsors](https://github.com/sponsors/tcuenca1). Es solo un agradecimiento: no da acceso a nada adicional.

---

## Licencia y autoría

Distribuido bajo licencia **GNU AGPL-3.0-or-later**. Consulta el archivo [LICENSE](./LICENSE) para más detalles. Puedes usarlo, modificarlo y redistribuirlo; si ofreces una versión modificada como servicio web, debes publicar el código de tus cambios bajo la misma licencia *(una de sus dependencias, PyMuPDF, también es AGPL-3.0)*.

Desarrollado por **Terry Cuenca** ([@tcuenca1](https://github.com/tcuenca1)).
