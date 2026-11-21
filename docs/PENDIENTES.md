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

### F1. Cuestionario y repaso por asignatura y con número de preguntas
Está implementado en el parche `docs/parches/F1-cuestionario-y-repaso-por-asignatura.patch`
(traído de la carpeta antigua; aplica limpio con `git apply`):
`EvaluacionService.generar_quiz(materia, cantidad)`, `RepasoService.pendientes/
preguntas_pendientes/resumen(materia)`, parámetros `materia` y `cantidad` en los routers `quiz`
y `repaso`, selector en `QuizView.tsx` y tests. Aplicarlo, comprobar que pasa todo, borrar el
parche y corregir lo que encontró la revisión:
- Una `materia` no vacía cuyo slug queda vacío (`"???"`, `"日本語"`) no debe convertirse en
  «todas las asignaturas»: responder 422 / `ValueError`.
- Limitar `materia` a la longitud máxima de un nombre y validarla como en `NuevaMateria`.
- Un único helper de filtro en `core/domain/materias.py` (hoy el patrón se repetía en tres sitios).
- `QuizView`: cancelar la carga del resumen al cambiar rápido de asignatura y avisar si falla
  la carga del selector; no usar `URLSearchParams.size`.
- CLI: `ml quiz --materia --cantidad`.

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

### F4. Altas de clase concurrentes
La revisión antigua vio 20 altas de clase simultáneas con 20 respuestas 201 y ninguna guardada.
Comprobar con un test de hilos sobre `POST /api/materias/{materia}/clases`; si se reproduce,
usar `actualizar_cronograma` en el alta.

### F5. `apps/cli/commands/snapshot.py`
No está registrado en la CLI y lee el disco por su cuenta. Comprobar si `ml up` ya cubre lo
mismo: si sí, borrarlo; si no, integrarlo como `ml snapshot <carpeta>` con la lectura en un
adaptador.

## 2. Robustez de datos (verificar y, si aplica, corregir)

- **Claves del almacén con `..`:** `AlmacenArchivos._ruta` une la clave sin rechazar `..`,
  segmentos vacíos ni rutas absolutas. Hoy no hay un camino explotable (las claves salen de
  slugs validados), pero falta la defensa: rechazar esas claves en `_ruta` y en
  `AlmacenPorCuenta`, con un test de claves hostiles.
- **JSON corrupto:** `DocumentoJson.leer` devuelve el valor por defecto y la siguiente escritura
  destruye el original. Registrar el error y guardar una copia `.bak` antes de sobrescribir.
- **Caché de PostgreSQL:** la escritura muta el diccionario compartido sin candado mientras
  otro hilo puede estar listándolo. Reemplazo atómico o copia bajo el candado.
- **Bloqueo de cuenta por terceros:** quien conozca el correo de una cuenta puede mantenerla
  bloqueada con 20 fallos. Valorar espera progresiva por (origen, cuenta) en lugar de bloquear la
  cuenta entera.
- **`sin_rutas` recorta mensajes:** comprobar que un mensaje con una ruta en medio queda legible.
- **Tutoría al reiniciar el servidor:** la sesión vive en memoria y se pierde (Render duerme el
  servicio). Valorar guardarla en el almacén de la cuenta.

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

- **Proveedores de IA compatibles con OpenAI:** un adaptador que implemente `LLMPort` contra la
  API de chat de OpenAI (sirve para OpenAI, Groq, OpenRouter, DeepSeek, Ollama, LM Studio),
  elegido con variables de entorno (proveedor, URL base, clave, modelo y respaldo). Gemini sigue
  siendo el valor por defecto. Probar con un servidor simulado; el autor prueba con claves reales.
- **Partir `MaterialView` y `SilabosView`** en paneles y hooks, sin cambiar lo que se ve
  (los tests de vistas sirven de red; añadir los que falten antes de partir).
- **Tipos del dominio sin cambiar datos:** `TypedDict` para cronograma, clase, parcial y
  pregunta, usados en firmas de puertos y servicios. Lo guardado no cambia.
- **Manejador central de errores de dominio** (excepciones propias → 400/404/409/422).
- **Imagen Docker sin usuario root**, cuidando los permisos de los volúmenes de datos (el CI
  construye y arranca la imagen).
- **Ronda de agentes-usuario al terminar todo:** QA, auditoría técnica y arquitectura (sin
  navegador ni IA real), informes en `docs/revision_agentes/ronda3/`, corregir lo grave y
  anotar el resto aquí. La ronda de novato, móvil y accesibilidad se hace después, en local,
  con navegador y la clave de Gemini del autor (leída de su `.env`).

## 5. Aplazado por el autor

- Material desde la nube (modo híbrido u OneDrive).
- Modo demostración (retomar cuando el proyecto se haga público).
- Medir la caché de PostgreSQL en Render (necesita el despliegue).
- Modelos completos del dominio (clases propias en lugar de diccionarios).
- Pruebas con 3 a 5 compañeros reales con tareas fijas y el cuestionario SUS.

## Hallazgos

*(Anota aquí lo que encuentres fuera del alcance de tu tarea.)*

- `docs/ARCHITECTURE.md` está desfasado: habla de «once servicios» y «11 routers» y no
  describe `AutenticacionService`, `core/domain/usuarios.py`, la cuota de IA
  (`infrastructure/llm/cuota.py`), el registro de actividad (`apps/api/actividad.py`,
  `infrastructure/persistence/actividad.py`) ni la generación en segundo plano
  (`apps/api/generacion.py`).
- `ML_EN_NUBE` se lee con `os.getenv` en varios routers; centralizarlo.
- La auditoría de npm marca `picomatch` (dependencia de Vite y Vitest, solo de compilación):
  sin corrección publicada; revisar cuando Dependabot proponga una.
- Algunos archivos del backend crecen: `json_repositorios.py` (~520 líneas), `ingesta.py`,
  `plugins/web.py`, `plugins/cisco.py`.
