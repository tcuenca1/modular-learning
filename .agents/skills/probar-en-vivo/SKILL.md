---
name: probar-en-vivo
description: Arranca la web en local con una copia de los datos de ejemplo, sin tocar los datos reales ni gastar cuota de IA, para comprobar un cambio en el navegador (con o sin login, escritorio y móvil, tema claro y oscuro).
---

# Probar la web en vivo sin riesgo

Nunca uses `data/` ni `.env` del autor: son reales.

1. Copia los ejemplos a una carpeta temporal y arranca en un puerto libre (bash):
   ```bash
   D="$(mktemp -d)"; cp -r data/examples "$D/data"; cd "$D"
   export PYTHONPATH="<raíz del repo>/backend/src" ML_DATA_DIR="$D/data" GEMINI_API_KEY= WEB_PORT=8124
   python -c "from modular_learning.apps.api.main import run; run()"
   ```
   - Sin login: deja `ML_REQUIERE_ACCESO` vacío.
   - Con login: añade `ML_REQUIERE_ACCESO=1 ML_USUARIO=admin ML_CONTRASENA=clave-local-de-prueba-1`
     (y `ML_REGISTRO_ABIERTO=1` o `ML_CODIGO_REGISTRO=...` para probar el registro).
   - `GEMINI_API_KEY` vacía a propósito: lo que usa IA responde 503 con un aviso claro. Solo
     con permiso del autor se prueba con la IA real.
2. Abre `http://localhost:8124` (si el navegador del agente rechaza `127.0.0.1`, usa
   `localhost`). Con login, `/` es la portada y `/entrar` el acceso.
3. Comprueba: consola sin errores, la acción concreta del cambio, ancho de 375 px sin
   desplazamiento horizontal (`document.documentElement.scrollWidth <= innerWidth`) y tema oscuro.
4. Para simular una tutoría guardada sin IA, escribe en `sessionStorage` la clave
   `ml.tutoria.en_curso` (formato en `frontend/src/lib/tutoriaGuardada.ts`).
5. Al terminar, detén el servidor. En Windows (PowerShell):
   `Get-NetTCPConnection -LocalPort 8124 -State Listen | % { Stop-Process -Id $_.OwningProcess -Force }`.

Capturas de la portada (`frontend/public/portada/*.png`, en claro y oscuro): Chrome sin interfaz
controlado por CDP, emulando `prefers-color-scheme`, a 1280×800 y con los datos de ejemplo.
