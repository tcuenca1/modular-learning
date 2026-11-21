---
name: verificar-cambios
description: Ejecuta todas las comprobaciones del proyecto (tests del backend y del frontend, ruff, contratos de arquitectura, build) antes de dar un cambio por terminado o de hacer commit. Úsala siempre al acabar una tarea.
---

# Verificar un cambio

Desde la raíz del repositorio, con el entorno virtual activo. Ejecuta todo; un paso en rojo
significa que el cambio no está terminado.

1. Backend:
   ```bash
   python -m pytest -q backend > pytest.log 2>&1; tail -5 pytest.log
   python -m ruff check backend
   python -m ruff format --check backend
   python -c "import sys; from importlinter.cli import lint_imports_command; sys.argv=['lint-imports','--config','backend/pyproject.toml']; lint_imports_command()"
   ```
   Los 3 contratos deben salir `KEPT`. Si el CI marca una regla de ruff que en local no sale,
   actualiza ruff (`pip install -U ruff`): el CI usa la última versión.
2. Frontend:
   ```bash
   cd frontend && npm run lint && npm test && npm run build && cd ..
   ```
3. Si el cambio se ve en la web, pruébalo en vivo (skill `probar-en-vivo`).
4. Comprueba que `CHANGELOG.md` («Sin publicar») y, si aplica, `README.md`,
   `docs/DESPLIEGUE.md` y `docs/PENDIENTES.md` reflejan el cambio.
5. Informa con la salida real: número de tests, qué probaste a mano y qué **no** verificaste.
   Si algo falla, cita las líneas `FAILED` / `E ` de `pytest.log`.
