# Datos de ejemplo (`data/examples/`)

Datos sintéticos, sin información real de nadie, para probar la aplicación sin preparar nada.

## Contenido
- `config/materias.txt`: asignaturas de ejemplo.
- `config/registro_materiales.json`: registro de material ya procesado.
- `schedules/`: cronogramas por clases de dos asignaturas, con parte del semestre ya completado.
  Las demás asignaturas del catálogo aparecen vacías, listas para que subas un sílabo.
- `plugins/`: memoria de ejemplo de los plugins (Packet Tracer, Node-RED y proyectos web).

## Uso local
Copia los ejemplos a una carpeta de datos propia y apunta `ML_DATA_DIR` a ella en tu `.env`:

```bash
# Linux / macOS
cp -r data/examples mis_datos
```

```powershell
# Windows (PowerShell)
Copy-Item -Recurse data/examples mis_datos
```

```ini
ML_DATA_DIR=mis_datos
```

Con Docker no hace falta: la imagen carga estos ejemplos la primera vez que arranca.
