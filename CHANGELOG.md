# Registro de cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y
[Versionado Semántico](https://semver.org/lang/es/).

## [1.0.0] - 2026-11-16

Primera versión pública.

### Incluye
- Núcleo hexagonal con dos interfaces: CLI `ml` (Typer) y web `ml-web` (FastAPI + React).
- Ingesta de sílabos y alineación del material de clase con el cronograma.
- Tutoría por clase, quiz, repaso y guía offline en PDF.
- Generación de una materia a partir de solo su nombre.
- Publicación de notas en una bóveda de Obsidian.
- Login por cuentas, almacenamiento en disco o PostgreSQL y despliegue en Render + Neon.
- Reintentos ante 503/429 de Gemini.

### Licencia
- Distribuido bajo AGPL-3.0-or-later.
