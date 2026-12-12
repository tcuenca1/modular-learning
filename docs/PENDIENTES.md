# Pendientes técnicos

Trabajo técnico y de producto que queda en el repositorio, ordenado de **mayor a menor impacto**.
El autor lleva aparte (en su repositorio privado) notas personales y decisiones de despliegue. Al
terminar una tarea, bórrala de aquí (el detalle queda en el commit y en `CHANGELOG.md`); lo que
descubras fuera del alcance de tu tarea va a «Hallazgos».

Prioridad: **que lo que ya existe funcione al 100 % y sin errores** antes de añadir
funcionalidades. Lee `AGENTS.md`. Una tarea por commit, con su test. **Reproduce cada problema
antes de arreglarlo**; si no se reproduce, anótalo y no cambies nada.

## 1. Impacto crítico — Calidad, validación integral y lanzamiento seguro

- **Validación funcional completa con IA real (en local, con la clave del autor):** recorrer todos
  los flujos con Gemini real (asignaturas, sílabos `.pdf`/`.docx`/`.md` con parciales, material
  con tablas e imágenes, tutoría completa cambiando de pantalla a mitad de un paso, cuestionario,
  repaso, guía offline con «Descargar PDF», cuentas, CLI) y anotar cada fallo. Móvil (375 px) y
  tema oscuro en cada vista.
- **Calidad de la IA:** `python scripts/evaluar_ia.py`; si falla la lectura del sílabo (sobre
  todo los parciales), ajustar `core/prompts/04_extraccion_silabo.md`.
- **Auditoría planificada del sistema con subagentes especializados (CLI, Desktop y Web):**
  definir y ejecutar una ronda estructurada de subagentes especializados cubriendo las tres
  superficies:
  - *Web:* usuario novato, móvil (375 px), tema claro/oscuro, accesibilidad y seguridad HTTP.
  - *Desktop:* instalador Windows, auto-actualizador, arranque limpio y modo local-first.
  - *CLI:* comandos `ml`, flujos interactivos y coherencia con el núcleo.
- **Acceso público, login y enlace opcional de cuenta Web ↔ Desktop:**
  - Habilitar login obligatorio (`ML_REQUIERE_ACCESO=1`) y flujo de registro controlado al abrir
    la instancia web al público.
  - Permitir usar la App Desktop sin cuenta (local-first) o iniciar sesión contra la instancia
    web para sincronizar asignaturas, cronogramas, progreso, repaso y notas entre ordenador y
    navegador/móvil.

## 2. Impacto alto — Difusión y lanzamiento

- **Plan base de difusión y lanzamiento:** definir una estrategia reutilizable de lanzamiento
  (beta cerrada → publicación abierta, canales, mensaje orientado a problemas reales de estudio y
  material de presentación corto).

## 3. Impacto medio — Confianza y distribución

- **Firma de código open-source** para el instalador Windows (evaluar solicitud en SignPath
  Foundation para eliminar el aviso de Windows SmartScreen).

## 4. Impacto bajo — Deuda técnica interna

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
