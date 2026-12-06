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

## 2. Producto y mejoras acordadas (v2.2.0)

- **Enlace opcional de cuenta Web ↔ Desktop:** permitir usar la App Desktop sin cuenta
  (local-first) o iniciar sesión contra la instancia web para sincronizar asignaturas,
  cronogramas, progreso, repaso y notas entre ordenador y navegador/móvil.
- **Editor de notas `.md` integrado** directamente en el visor web y desktop (hoy solo se leen y
  descargan).
- **Página de Privacidad y Términos** para la web pública en Render antes de abrir el registro a
  terceros (datos almacenados, envío al proveedor de IA y borrado de cuenta).
- **Firma de código open-source** para el instalador Windows (evaluar solicitud en SignPath
  Foundation para eliminar el aviso de Windows SmartScreen).

## 3. Deuda técnica interna

- `SessionStore` usa `DocumentoJson` directamente: un puerto `SesionesTutoriaRepo` inyectado
  desde `bootstrap` (con fake) dejaría la persistencia de tutorías en un solo sitio.
- El formato del historial de tutoría (`role`/`parts`) se guarda sin estar descrito en
  `LLMPort`: describirlo con un `TypedDict` y versionar el documento.
- `routers/config.py` decide el proveedor por el entorno y crea `ContadorUsoIA` por su cuenta;
  `load_dotenv()` se llama en tres sitios.
- Cada explicación de un paso se guarda dos veces en la sesión de tutoría (historial y
  `explicaciones`).

## Hallazgos

*(Anota aquí lo que encuentres fuera del alcance de tu tarea.)*

- La auditoría de npm marca `picomatch` (dependencia de Vite y Vitest, solo de compilación):
  sin corrección publicada; revisar cuando Dependabot proponga una.
- Algunos archivos del backend crecen: `json_repositorios.py` (~520 líneas), `ingesta.py`,
  `plugins/web.py`, `plugins/cisco.py`.
