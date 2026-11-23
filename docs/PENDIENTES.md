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

## 2. Diseño y mejoras acordadas

- **Diálogo de confirmación propio:** reemplazar los 7 `window.confirm(...)` nativos del navegador
  (`useMaterialesRegistrados`, `useProyectos`, `useVaciado`, `useCatalogoAsignaturas`,
  `useCronogramaAsignatura` y `RevisionGuiaView`) por un modal propio accesible (claro/oscuro,
  Escape, foco atrapado y botón destructivo).
- **Persistir y visualizar notas `.md` en la web:** guardar también el contenido `.md` generado en
  `AlmacenDocumentos` (evita perderlas en el disco efímero de Render) y añadir «Ver nota» /
  «Descargar `.md`» en la tabla de *Materiales convertidos en notas*.
- **Detectar material duplicado o muy similar (≥ 90 %):** guardar SHA-256 y huella ligera de texto
  normalizado en `registro_materiales.json` para avisar (`409`) antes de llamar a la IA, con
  opciones «Omitir» o «Subir de todas formas» (`forzar=true`).
- **Carpetas / colecciones y archivado de materias o cursos:** añadir `carpeta` y `archivada`
  opcionales en `Materia` para agrupar por semestre o cursos libres (generados con IA) y ocultar
  los archivados en *Hoy* y *Calendario* sin borrarlos.
- **Procesos largos que no se cancelan al cambiar de pestaña:** extender el soporte en segundo
  plano (hoy solo en Tutoría) a la subida múltiple de material, generación de guías offline,
  extracción de sílabos y cuestionarios, con indicador global en la interfaz.
- **Modelo separado para texto puro (`GEMINI_MODELO_TEXTO`):** permitir un modelo gratuito de alta
  cuota diaria (p. ej. `gemma-3-27b-it`) para tareas de texto (tutoría, cuestionarios, guías) y
  reservar Flash-Lite para PDFs e imágenes.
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
