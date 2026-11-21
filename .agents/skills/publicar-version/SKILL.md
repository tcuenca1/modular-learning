---
name: publicar-version
description: Publicar una versión nueva (por ejemplo v1.1.0) con versionado semántico, CHANGELOG, tag anotado y GitHub Release. Solo cuando el autor lo pida.
---

# Publicar una versión

Solo con permiso explícito del autor: el tag y la Release son públicos.

1. Elige el número (semver): corrección = parche (1.1.1), funcionalidad = menor (1.2.0),
   cambio incompatible = mayor (2.0.0).
2. Actualiza la versión en los tres sitios: `backend/pyproject.toml`, `frontend/package.json`
   (y `npm install` para el lock) y `VERSION` en `backend/src/modular_learning/apps/api/main.py`.
3. En `CHANGELOG.md`, renombra «Sin publicar» a `## [X.Y.Z] - AAAA-MM-DD` y abre encima un
   «Sin publicar» vacío.
4. Skill `verificar-cambios` completa, commit `chore: version X.Y.Z` y push a `main`.
5. Espera al CI en verde (`gh run watch`).
6. Tag anotado y Release con las notas de esa versión del CHANGELOG:
   ```bash
   git tag -a vX.Y.Z -m "Modular Learning X.Y.Z"
   git push origin vX.Y.Z
   gh release create vX.Y.Z --title "vX.Y.Z" --notes-file notas.md
   ```
7. Si la versión afecta al despliegue (variables nuevas, volver a iniciar sesión…), dilo en las
   notas y avisa al autor de qué tocar en Render.
