# Pendientes

Trabajo acordado o detectado que queda por hacer, en orden de prioridad. Al terminar una tarea
se borra de aquí (el detalle queda en el commit y en `CHANGELOG.md`). Lo que se descubra fuera
del alcance de una tarea va a «Hallazgos», al final.

Prioridad del autor: **que lo que ya existe funcione al 100 % y sin errores** antes de añadir
funcionalidades. El despliegue público y la difusión quedan aplazados; el servidor de Render
se comparte por ahora con pocas personas de confianza.

Reglas: lee `AGENTS.md`. Una tarea por commit, con su test. **Reproduce cada problema antes de
arreglarlo**: varios hallazgos vienen de revisiones hechas sobre una versión anterior y pueden
estar ya resueltos; si no se reproduce, anótalo y no cambies nada.

## 1. Funcionalidad (prioridad alta)

### F2. Prueba funcional completa con Gemini real
Nadie ha recorrido todos los flujos con la IA real desde la v1.0.0. Hacerlo en una copia de los
datos de ejemplo y anotar cada fallo aquí:
- Asignaturas: crear, renombrar, borrar; cronograma desde el nombre; editar clases y parciales.
- Sílabo `.pdf`, `.docx`, `.md`: clases, fechas y **parciales detectados**.
- Material `.pdf`, `.docx` (con tablas e imágenes), `.pptx` (con y sin LibreOffice), `.md`:
  nota generada y clase asignada.
- Tutoría completa: ruta, pasos, dudas, cambiar de pantalla a mitad de un paso y volver,
  terminar y guardar.
- Cuestionario, repaso espaciado (responder, volver otro día), guía offline (crear, generar
  clases, imprimir/PDF, registrar revisión, deshacer).
- Cuentas: registro con código, cuota de IA agotada, sesiones abiertas, actividad.
- CLI: `ml init`, `ml es`, `ml im`, `ml quiz`, `ml stats`, `ml up`.
- Móvil (375 px) y tema oscuro en cada vista.

### F3. Medir la calidad de la IA
Ejecutar `python scripts/evaluar_ia.py` (unas 8 consultas). Si falla la lectura del sílabo
(sobre todo los parciales), ajustar `core/prompts/04_extraccion_silabo.md` y repetir.

## 2. Robustez de datos (verificar y, si aplica, corregir)

*(Sin pendientes: lo de esta sección se hizo en la noche del 21-11-2026; ver CHANGELOG.)*

## 3. Antes de compartir con más gente (aplazado por decisión del autor)

- Hacer público el repositorio; activar el reporte privado de vulnerabilidades, una regla de
  protección de `main` y la aprobación de workflows de colaboradores externos.
- Activar GitHub Sponsors (el botón y el enlace del README ya apuntan ahí).
- Render: reconectar al repositorio nuevo, comprobar la IP real en Usuarios › Actividad
  (`ML_PROXIES_CONFIABLES`) y, si se abre el registro, usar código de invitación.
- Política de privacidad breve (el registro de actividad guarda IP y navegador de los accesos).
- Etiquetar la **v1.1.0** con lo que hay en «Sin publicar» del CHANGELOG (versión en
  `backend/pyproject.toml`, `frontend/package.json` y `apps/api/main.py`).
- Google Search Console y metadatos con la URL definitiva (la imagen de vista previa necesita
  URL absoluta).

## 4. Decidido por el autor (implementar)

- **Ronda de agentes-usuario con navegador e IA real** (novato, móvil y accesibilidad), en
  local con la clave de Gemini del autor. La ronda 3 sin navegador ya se hizo (ver Hallazgos).

## 5. Aplazado por el autor

- Material desde la nube (modo híbrido u OneDrive).
- Modo demostración (retomar cuando el proyecto se haga público).
- Medir la caché de PostgreSQL en Render (necesita el despliegue).
- Modelos completos del dominio (clases propias en lugar de diccionarios).
- Pruebas con 3 a 5 compañeros reales con tareas fijas y el cuestionario SUS.

## Hallazgos

*(Anota aquí lo que encuentres fuera del alcance de tu tarea.)*

- La auditoría de npm marca `picomatch` (dependencia de Vite y Vitest, solo de compilación):
  sin corrección publicada; revisar cuando Dependabot proponga una.
- **F4 no se reproduce** (noche del 21-11-2026): 20 altas de clase simultáneas por la API
  quedan todas guardadas, con y sin cronograma previo, en archivos y en PostgreSQL
  (`test_concurrencia_clases.py`). El alta ya usaba `actualizar_cronograma`; no se cambió código.
- **Ronda 3 de agentes (sin navegador ni IA real), 21-11-2026.** Informes en
  `docs/revision_agentes/ronda3/` (`qa.md`, `auditoria_tecnica.md`, `arquitectura.md`;
  resumen en `resumen.md`). Corregidos en esta rama: AR-01, AR-02, AR-07, AR-08, AT-01 (=QA-04),
  AT-03, AT-04, AT-05 (=QA-10), AT-06, AT-12, QA-01, QA-03, QA-14. Quedan, por prioridad:
  - *Medios:*
    - QA-02: tras renombrar una asignatura, el repaso filtrado por el nombre nuevo no ve las
      tarjetas anteriores (comparan con el nombre guardado en la tarjeta, no por el catálogo;
      `core/application/repaso.py`). Necesita que `RepasoService` resuelva por el catálogo.
    - AT-02: unos 60 intentos/min desde una sola IP agotan el freno global y nadie entra
      (ya pasaba en `main`). Valorar un freno global por origen antes del global.
    - AR-03: `SessionStore` usa `DocumentoJson` directamente; un puerto `SesionesTutoriaRepo`
      inyectado desde `bootstrap` (con fake) dejaría la persistencia en un solo sitio.
    - AR-04: el formato del historial de tutoría (`role`/`parts`, el de Gemini) se guarda en el
      almacén sin estar descrito en `LLMPort`: describirlo (`TypedDict`) y versionar el documento.
    - AR-05/AR-06/AT-13: quedan `ValueError`/`FileNotFoundError` genéricos en evaluacion,
      proyectos, guias, silabo y tutoria (p. ej. «No encuentro la asignatura» da 400 y en
      `materias` 404; `routers/proyectos.py` traduce cualquier `ValueError` a 404) y
      `except Exception: error_cliente(e)` en `routers/materias.py` devuelve el texto de errores
      inesperados como 400 sin traza. Pasar esos errores a las familias de `errores.py`.
    - AR-13: `useSilabos` reparte ~75 claves con `{...s}`; partirlo en `useCatalogoAsignaturas`
      y `useSubidaSilabo` y pasar acciones en lugar de setters.
  - *Leves:* AT-07 (al persistir la tutoría, una escritura vieja puede pisar una nueva si el
    paso y una duda terminan a la vez), AT-08 (en Windows, una clave con `:` en un segmento
    intermedio; no probado en Windows real), AT-09 (`Retry-After` negativo o NaN; sin tope de
    tamaño ni plazo total en las respuestas del proveedor OpenAI), AT-10 (la clave podría ir al
    log si el proveedor la repite en su mensaje de error), AT-11 (`arranque.sh` no comprueba
    `/app/boveda` ni subcarpetas de root), QA-05 (no se recortan las preguntas que sobran
    sobre `cantidad`), QA-06 (preguntas sin `materia` no crean tarjeta), QA-07 (asignatura
    inexistente: 400/200/404 según el endpoint), QA-08 (`ml up --carpeta` con una carpeta
    inexistente analiza otra en silencio), QA-09 (servidor de IA caído se anuncia como
    «saturado»), QA-11 (JSON corrupto: no se avisa al usuario), QA-12 y QA-13 (ya en `main`:
    dos asignaturas con el mismo nombre tras renombrar; parciales que apuntan a una clase
    inexistente), AR-09 (copias muertas del slug, p. ej. `SilaboService.slug_materia`), AR-10
    (`routers/config.py` decide el proveedor por el entorno y crea `ContadorUsoIA` por su
    cuenta; `load_dotenv()` en tres sitios), AR-11 (`formato_json` no está en `LLMPort`),
    AR-12 (huecos en `tipos.py` y nada comprueba los tipos), AR-14 (estado compartido que queda
    en `MaterialView`), AR-15 (cinco inexactitudes menores de `ARCHITECTURE.md`), AR-16 (cada
    explicación se guarda dos veces en la sesión de tutoría).
- Algunos archivos del backend crecen: `json_repositorios.py` (~520 líneas), `ingesta.py`,
  `plugins/web.py`, `plugins/cisco.py`.
