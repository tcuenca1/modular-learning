# Pendientes técnicos

Trabajo técnico que queda en el código, en orden de prioridad. El autor lleva aparte (en su
repositorio privado) la versión completa, con sus decisiones y planes de despliegue. Al terminar
una tarea, bórrala de aquí (el detalle queda en el commit y en `CHANGELOG.md`); lo que
descubras fuera del alcance de tu tarea va a «Hallazgos».

Prioridad: **que lo que ya existe funcione al 100 % y sin errores** antes de añadir
funcionalidades. Lee `AGENTS.md`. Una tarea por commit, con su test. **Reproduce cada problema
antes de arreglarlo**; si no se reproduce, anótalo y no cambies nada.

## 1. Con IA real y navegador (en local, con la clave del autor)

- **Prueba funcional completa:** recorrer todos los flujos con Gemini real (asignaturas,
  sílabos `.pdf`/`.docx`/`.md` con parciales, material con tablas e imágenes, tutoría completa
  cambiando de pantalla a mitad de un paso, cuestionario, repaso, guía offline con «Descargar
  PDF», cuentas, CLI) y anotar cada fallo. Móvil (375 px) y tema oscuro en cada vista.
- **Calidad de la IA:** `python scripts/evaluar_ia.py`; si falla la lectura del sílabo (sobre
  todo los parciales), ajustar `core/prompts/04_extraccion_silabo.md`.
- **Ronda de agentes con navegador** (novato, móvil y accesibilidad).

## 2. Diseño (mejoras, no fallos)

- `SessionStore` usa `DocumentoJson` directamente: un puerto `SesionesTutoriaRepo` inyectado
  desde `bootstrap` (con fake) dejaría la persistencia de tutorías en un solo sitio.
- El formato del historial de tutoría (`role`/`parts`) se guarda sin estar descrito en
  `LLMPort`: describirlo con un `TypedDict` y versionar el documento.
- `useSilabos` reparte ~75 claves con `{...s}`: partirlo en `useCatalogoAsignaturas` y
  `useSubidaSilabo` y pasar acciones en lugar de setters. `MaterialView` aún comparte estado
  de escaneo y vaciado entre hooks.
- `routers/config.py` decide el proveedor por el entorno y crea `ContadorUsoIA` por su cuenta;
  `load_dotenv()` se llama en tres sitios.
- Cada explicación de un paso se guarda dos veces en la sesión de tutoría (historial y
  `explicaciones`).
- Con un JSON corrupto se guarda el `.bak`, pero el usuario no recibe ningún aviso.

## Hallazgos

*(Anota aquí lo que encuentres fuera del alcance de tu tarea.)*

- La auditoría de npm marca `picomatch` (dependencia de Vite y Vitest, solo de compilación):
  sin corrección publicada; revisar cuando Dependabot proponga una.
- Algunos archivos del backend crecen: `json_repositorios.py` (~520 líneas), `ingesta.py`,
  `plugins/web.py`, `plugins/cisco.py`.
