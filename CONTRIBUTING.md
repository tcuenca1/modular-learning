# Cómo contribuir

Gracias por tu interés. Este documento resume lo necesario para proponer un cambio.

## Antes de empezar

- Para un error o una idea, abre primero un issue: así se acuerda el enfoque antes de escribir código.
- Para una vulnerabilidad, **no abras un issue público**: sigue [SECURITY.md](SECURITY.md).
- Al contribuir aceptas que tu aporte se publique bajo la licencia del proyecto (AGPL-3.0-or-later).

## Preparar el entorno

Sigue la instalación del [README](README.md) (`pip install -e "./backend[all]"` y `npm ci` en `frontend/`). Para pruebas manuales usa una copia de `data/examples` y apunta `ML_DATA_DIR` a ella.

## Reglas de arquitectura (no negociables)

El proyecto usa arquitectura hexagonal y `import-linter` la hace cumplir:

- `core/` no hace I/O: nada de `open`, `os.walk`, `print` ni lectura de configuración. Si un caso de uso necesita disco o red, se añade un método a un puerto (`core/ports/`) y se implementa en un adaptador (`infrastructure/`).
- `core.domain` no importa `core.application`; `infrastructure` no importa `apps`, `bootstrap` ni `core.application`.
- Los servicios se construyen solo en `bootstrap.py`. La API los obtiene con `Depends(get_*_service)`.
- Un puerto nuevo, o un método nuevo de un puerto, implica actualizar su fake en `backend/tests/unit/application/fake_adapters.py`.
- Los prompts de la IA viven en `core/prompts/*.md`.

Más detalle en [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Estilo

- Código, identificadores, docstrings y mensajes en **español**.
- Python 3.10 o superior, líneas de hasta 100 caracteres, `from __future__ import annotations` y `__all__` explícito en cada módulo.
- Formato y lint con `ruff`; en el frontend, `oxlint`.

## Pruebas

- Casos de uso: tests unitarios con los fakes en memoria; nunca el disco ni la IA real.
- API: `create_app(bootstrap.build_container())` con `ML_DATA_DIR` en `tmp_path`.
- Adaptadores de disco: tests de integración con `tmp_path`.

Antes de abrir un pull request, todo esto debe pasar:

```bash
python -m pytest -q backend
python -m ruff check backend
python -m ruff format --check backend
lint-imports --config backend/pyproject.toml
cd frontend && npm run lint && npm test && npm run build
```

## Commits y pull requests

- Commits con [Conventional Commits](https://www.conventionalcommits.org/es/) en español y sin tildes: `feat(web): ...`, `fix(core): ...`, `docs: ...`.
- Un pull request por cambio, con una descripción de qué resuelve y cómo probarlo.
- Si cambias el comportamiento visible, actualiza el `CHANGELOG.md` y la documentación afectada.
