# Registro de cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y
[Versionado Semántico](https://semver.org/lang/es/).

## [Sin publicar]

## [2.3.0] - 2026-12-14

### Añadido
- **Sincronización opcional Web ↔ Desktop:** nuevos endpoints `/api/sync/exportar` y `/api/sync/importar` aislados por cuenta (lista blanca estricta de datos académicos; excluye claves de IA y rutas locales), cliente local `ClienteSyncNube` con respaldo automático previo, sincronización silenciosa al abrir y cerrar la App Desktop, tarjeta **«Cuenta web y sincronización»** en Ajustes (Desktop/local) y tarjeta **«Conectar con la App Desktop»** (copiar URL en 1 clic) en *Ajustes → Cuenta*.
- Entrada rápida **«Estudiar ya sin sílabo»** en Hoy y soporte de **«Estudio libre»** automático en Tutoría para estudiar cualquier tema al instante sin configurar asignaturas ni cronogramas previos.
- **Modo «Exprés (10 min)»** en Tutoría (`modo_expres` en backend y selector de ritmo Normal vs. Exprés en interfaz) que genera 3 pasos cortos al grano y una verificación rápida.
- Botón de 1 clic **«Probar con una asignatura de ejemplo»** (`POST /api/materias/ejemplo`) en Hoy cuando el catálogo está vacío, sin consumir cuota de IA.
- **Panel de Ayuda (`?`)** accesible desde la barra lateral con 3 pestañas (*Guía rápida*, *Atajos de teclado* y *Manual completo* en Markdown con descarga de `MANUAL_FUNCIONAL.pdf` maquetado con la tipografía del sistema e imágenes de interfaz).
- Botón **«Comprobar respuesta»** pregunta por pregunta en el Quiz (`POST /api/quiz/comprobar`) para recibir corrección y explicación inmediata sin esperar al final del cuestionario.
- Notificaciones clickeables («Tu guía está lista», «Tu quiz está listo», sílabos y material) que llevan al apartado exacto, junto a un punto pulsante indicador en la barra lateral y las pestañas de `Estudiar` respetando `prefers-reduced-motion`.
- **Atajos de teclado globales** (`?` Ayuda, `Esc` cerrar diálogos, `Alt+1..5` navegación entre vistas, `Ctrl+Enter` enviar duda en Tutoría), desactivados automáticamente al escribir en campos de texto.
- Páginas públicas de **Política de privacidad** (`/privacidad`) y **Términos de uso** (`/terminos`) accesibles con y sin sesión iniciada, enlazadas desde la portada, el acceso `/entrar` y Ajustes.
- Tarjeta social Open Graph dedicada (`frontend/public/portada/og-social.png`, `1200×630`) y script reproducible `scripts/generar_og.py`.

### Cambiado
- Título de pestaña simplificado a `Modular Learning` en `frontend/index.html`, manteniendo los títulos y descripciones extendidos únicamente en las etiquetas Open Graph y Twitter.
- Generación del icono `.ico` de escritorio (`scripts/build_desktop.py`) con escalado dinámico exacto a `256×256` independiente del `viewBox` del SVG.

### Corregido
- **Endurecimiento pre-release (Ronda 4):** fusión a 3 bandas con hashes SHA-256 en sincronización Web ↔ Desktop (preserva avances locales al cerrar Desktop), exclusión mutua (`_LOCK_SYNC`) y cierre ordenado de FastAPI antes de sincronizar; bloqueo de redirecciones HTTP, HTTPS obligatorio en servidores remotos, tope de 500 documentos en `/api/sync/importar` y tope de lectura HTTP (4 MB); importación diferida y aislamiento de `DATABASE_URL`/`.env` en Desktop; lista blanca de extensiones en `PuenteEscritorio.abrir_archivo()`, descarga nativa del Manual PDF en `PanelAyuda`, `CloseApplications=force` en Inno Setup; y casos borde en `evaluacion.py`, `tutoria.py` y `materias.py`.

## [2.2.1] - 2026-12-10

### Corregido
- Descargas directas a la carpeta **Descargas** en la aplicación de escritorio (`PuenteEscritorio.guardar_en_descargas` + botón **Abrir archivo** en las notificaciones vía `abrir_archivo`) para guías offline `.pdf`, exportaciones de notas `.zip` y descargas individuales `.md`, evitando colisiones de nombre.
- Botón **Descargar PDF** de las guías offline: descarga directa del archivo `Guia <Materia> <YYYY-MM-DD>.pdf` en formato **A4** (Web y Desktop) sin abrir el diálogo «Guardar como PDF», rediseñando `ExportadorPdfPyMuPDF` con fuentes embebidas (`IBM Plex Sans`, `IBM Plex Mono`, `Lora`), paleta cálida «Cuaderno», renderizado de fórmulas LaTeX (`$$...$$` / `$...$`), «Dudas habituales» uniformes con barra amarilla y prevención de títulos huérfanos; además se corrigió `@media print` en A4 para impresión desde navegador.
- Visor de notas (`VisorNota`): montado en `document.body` mediante `createPortal` con bloqueo de scroll del fondo para abrir siempre centrado, y limpieza del frontmatter YAML en `<Markdown>` (manteniéndolo intacto al editar o descargar).
- Tabla «Materiales convertidos en notas» sin desborde horizontal: columnas simplificadas, clic directo en el archivo para abrir la nota y acciones **Ver / Eliminar** siempre visibles.

## [2.2.0] - 2026-12-09

### Añadido
- Conversión nativa a PDF en Windows mediante Microsoft Office COM (`ConversorOfficeWindows` para
  PowerPoint `.pptx`/`.ppt` y Word `.docx`/`.doc`) como respaldo automático de LibreOffice
  (`ConversorPdfCompuesto`), sin abrir ventanas ni consolas visibles y respetando documentos ya
  abiertos por el usuario.
- Extracción y descripción con IA de imágenes incrustadas en presentaciones `.pptx` (hasta 6,
  igual que en `.docx`) cuando no hay LibreOffice ni Microsoft PowerPoint disponibles.
- Alineación curricular multi-clase y de asignatura completa: muestreo estructurado del documento
  completo (índice de encabezados + inicio, medio y final), alcances `clase`, `varias_clases` y
  `toda_la_asignatura`, selector rápido de **Alcance** (`Automático (IA)` vs `Toda la asignatura`)
  en la subida de material, e integración en las tutorías y guías offline de todas las clases
  vinculadas.
- Actualizador integrado para la aplicación de escritorio vía GitHub Releases: comprobación en
  segundo plano (`GET /api/config/actualizacion`), banner discreto con botón **Actualizar ahora**,
  descarga con verificación estricta SHA-256 contra `SHA256SUMS.txt` (`POST /api/config/actualizacion/instalar`),
  lanzamiento del instalador con cierre limpio de la app y botón manual **Buscar actualizaciones**
  en Configuración.
- Editor de notas Markdown integrado en `VisorNota` (`PUT /api/material/notas`) con pestañas
  **Escribir / Vista previa**, atajo `Ctrl+S`/`Cmd+S`, aviso de cambios sin guardar y sincronización
  con el almacén y la bóveda de Obsidian en modo escritorio.
- Importación de notas Markdown (`.md` individuales y paquetes `.zip` de respaldo) sin consumir
  cuota de IA (`POST /api/material/notas/importar`), con protección contra rutas inseguras, omisión
  de duplicados por defecto y botones en Material y Configuración.

### Cambiado
- `ConversorLibreOffice` añade `CREATE_NO_WINDOW` en Windows para evitar parpadeos de consola en
  la aplicación de escritorio.

## [2.1.0] - 2026-12-06

### Añadido
- Descarga directa del instalador Windows desde la portada web (`BienvenidaView`) apuntando al
  activo estable `ModularLearning-Setup.exe` en GitHub Releases (sin tráfico en Render) y enlace
  secundario a la versión portable y otras versiones.
- Unificación de contexto práctico en **Asignaturas › Proyectos**: nuevo endpoint
  `POST /api/proyectos/vincular` y formulario **Vincular carpeta de proyecto** (cualquier carpeta
  del equipo con selector nativo «Examinar…» en Desktop), extractores automáticos para **Redes /
  Cisco**, **IoT / Node-RED**, **Datos / SQL / Notebooks**, **Software / Código** y **Documental**,
  e inyección automática de sus fichas en **Tutoría** y **Cuestionarios**.

### Cambiado
- Retirada la pestaña separada **Plugins** de **Ajustes** (`AjustesView`), consolidando todo el
  contexto práctico en **Asignaturas › Proyectos**.

## [2.0.0] - 2026-12-06

### Añadido
- Aplicación de escritorio (`ml-desktop`, extra `[desktop]` con `pywebview`) que envuelve la
  interfaz web y el servidor local FastAPI en una ventana nativa con `ML_MODO_LOCAL=1`, datos
  persistentes en la carpeta estándar del SO (`%APPDATA%\ModularLearning` en Windows), selector
  nativo de carpetas («Examinar…») en Configuración y Plugins, apertura de enlaces externos en el
  navegador del sistema y cierre limpio del servidor.
- Endpoint `POST /api/config/ia` (solo en modo local/escritorio) y tarjeta **Inteligencia
  Artificial** en **Ajustes › Configuración** para configurar el proveedor y la clave de API sin
  editar `.env` manualmente.
- Bloque de descarga de la App de escritorio en la portada pública (`BienvenidaView`), script de
  empaquetado `scripts/build_desktop.py` (PyInstaller `--onedir`) y script de instalador Windows
  `deploy/desktop/installer.iss` (Inno Setup).

## [1.2.0] - 2026-12-06

### Añadido
- Comandos descriptivos en español en la CLI (`ml tutoria`, `ml silabo`, `ml ingestar`,
  `ml plugins`, manteniendo `init`, `es`, `im`, `up` como alias), opción `ml --version` y nuevo
  comando `ml config` (`--material`, `--obsidian`) para gestionar rutas locales desde terminal.
- Capacidad explícita `ML_MODO_LOCAL` (desactivada por defecto en `ml-web` y bloqueada siempre
  con `ML_EN_NUBE=1` o cuentas activas) para separar la experiencia web autocontenida de las
  funciones de disco local (carpetas de material, bóveda de Obsidian, proyectos y plugins).
- Endpoint `GET /api/material/notas/exportar` y botones **Exportar notas (.zip)** en
  **Asignaturas › Material** (por asignatura o todas) y en **Ajustes › Configuración** para
  descargar todas las notas Markdown organizadas por asignatura.
- Endpoints dinámicos `/robots.txt` (incluyendo la directiva `Sitemap:`) y `/sitemap.xml` que
  resuelven el origen público de la instancia (`RENDER_EXTERNAL_URL` o `X-Forwarded-Proto` +
  `Host`) para facilitar la indexación en buscadores.

### Cambiado
- La CLI (`ml`) reemplaza `halo` por `rich.console.status` (elimina una dependencia abandonada y
  los `DeprecationWarning` en Python 3.12+/3.15) y queda documentada como herramienta local
  opcional para terminal y Obsidian, separada de `ml-web`.
- En modo web puro (`ML_MODO_LOCAL` desactivado), las notas Markdown se persisten únicamente en
  `AlmacenDocumentos` sin tocar rutas externas de disco, se ocultan las pestañas **Proyectos**
  y **Plugins** y el formulario de rutas locales en **Configuración**, se bloquean con `403`
  los endpoints de disco local y se limpia el lenguaje de la interfaz (hablando de «notas» en
  lugar de «Obsidian»). La CLI (`ml`) mantiene el modo local intacto.

## [1.1.0] - 2026-11-23

### Añadido
- Gestor global de tareas en segundo plano (`TareasSegundoPlanoProvider` y
  `BarraTareasSegundoPlano`) para que la subida múltiple de material, la generación de guías
  offline, la lectura/generación de sílabos y la generación de cuestionarios sigan corriendo al
  cambiar de pestaña o sección sin perder el resultado, con aviso global de progreso y enlace
  directo para volver.
- Variable opcional `GEMINI_MODELO_TEXTO` (p. ej. `gemma-3-27b-it`) para enrutar las tareas de
  solo texto (tutoría, dudas, cuestionarios, guías y generación de cronogramas) a un modelo con
  mayor cuota gratuita diaria, reservando `GEMINI_MODEL` (Flash-Lite) para PDFs e imágenes y
  manteniendo respaldo automático si se satura.
- Carpetas/colecciones y archivado para asignaturas y cursos: cada materia puede agruparse en una
  carpeta (p. ej. «6.º Semestre» o «Cursos IA») y archivarse individualmente o por carpeta entera
  (`PATCH /api/materias/{slug}`, `POST /api/materias/carpetas/archivar`); lo archivado se oculta
  y pausa automáticamente en Hoy, Calendario, Telemetría y Repaso sin borrar nada.
- Detección de material duplicado (SHA-256) o con similitud textual ≥ 90 % dentro de la misma
  asignatura antes de llamar a la IA (`409 Conflict` sin gastar cuota), con botones «Subir de
  todas formas» (`forzar=true`) y «Omitir» en la cola de subida.
- Persistencia de las notas `.md` generadas (materiales convertidos y cierres de tutoría) en
  `AlmacenDocumentos` por cuenta (sobreviven a reinicios en Render/Neon), endpoints
  `GET /api/material/notas` y `GET /api/material/notas/ver`, visor Markdown en la web con
  descarga `.md` y sección **Notas de tutoría** en Asignaturas › Material.
- Cuota diaria de IA diferenciada para administradores (`500` por defecto, `ML_CUOTA_IA_ADMIN`)
  y editable desde el panel **Usuarios** del administrador (`GET`/`PUT /api/auth/cuotas`), con
  tope máximo de seguridad (`2000` por defecto, `ML_CUOTA_IA_MAXIMA`).
- Aviso en la web cuando un archivo de datos está dañado: qué se dañó (con un nombre
  legible), que se guardó una copia en `respaldos/` y qué hacer; desaparece con «Entendido».
  La copia se guarda ya al leer el archivo (una sola vez por contenido), no solo al
  sobrescribirlo.
- Pantallas de error claras para los casos comunes (sin conexión o servidor dormido, sesión
  terminada, sin permiso, página o elemento no encontrado, cuota de IA agotada, demasiados
  intentos, IA no disponible, servidor lento o con fallo), con su icono, qué ha pasado y qué
  hacer. Una dirección que no existe ya no lleva a Hoy sin avisar y un fallo al dibujar una vista
  muestra esa pantalla en lugar de dejarla en blanco. Los avisos cambian los mensajes genéricos
  («Error 502», «Failed to fetch», error interno) por una explicación.
- Test de arquitectura que comprueba que `core/` no hace E/S (`open`, `print`, `os.walk`…,
  `settings`); la documentación ya lo daba por hecho.
- Proveedor de IA compatible con OpenAI (OpenAI, Groq, OpenRouter, DeepSeek, Ollama, LM Studio)
  con `ML_PROVEEDOR_IA=openai` y `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL` y
  `OPENAI_MODELO_RESPALDO`. Gemini sigue siendo el valor por defecto; un valor desconocido en
  `ML_PROVEEDOR_IA` detiene el arranque con el motivo. No sigue redirecciones, para no reenviar
  la clave a otro host.
- Registro de cuenta desde la pantalla de acceso, desactivado por defecto: con código de
  invitación (`ML_CODIGO_REGISTRO`) o abierto (`ML_REGISTRO_ABIERTO=1`), con límite de intentos
  por origen y tope de cuentas (`ML_MAX_CUENTAS`).

- Portada pública de bienvenida en `/` cuando el servidor pide iniciar sesión; el acceso pasa a
  `/entrar` y, tras entrar, se vuelve a la página que se quería abrir.

- Entrada «Usuarios» en el menú del administrador, con el estado del registro.
- La portada muestra capturas de la aplicación y tiene animaciones (respetan «reducir movimiento»).
- Los datos de ejemplo traen dos asignaturas con un semestre a medias.
- Cuota diaria de IA por cuenta (`ML_CUOTA_IA_DIARIA`, 100 por defecto), visible en Ajustes.
- Metadatos para buscadores y redes, y `robots.txt`.
- La lectura del sílabo detecta los parciales y crea sus cortes; también acepta sílabos `.docx`.
- Los `.docx` se procesan con sus tablas y sus imágenes (como PDF si hay LibreOffice; si no, la
  IA describe cada imagen, hasta 6 por documento).
- Sesiones revocables: «Salir» anula la sesión en el servidor y en Ajustes › Cuenta se ven las
  sesiones abiertas para cerrarlas.
- Panel de actividad del administrador (accesos, acciones por cuenta y visitas; 30 días).
- Evaluación de la calidad de la IA con casos fijos: `scripts/evaluar_ia.py` (ver
  `evaluacion_ia/README.md`).
- Tests de las vistas del frontend (Testing Library y jsdom): acceso, registro, portada,
  sesiones abiertas y tutoría retomada.
- `ML_PROXIES_CONFIABLES` para obtener la IP real del visitante detrás de proxies.
- Límite global de intentos de inicio de sesión (antes de calcular el hash) y por origen.
- Cuestionario y repaso por asignatura y con número de preguntas (3, 5 o 10) en Estudiar ›
  Repaso; en la CLI, `ml quiz --materia "Redes I" --cantidad 5`. Una asignatura escrita solo
  con símbolos responde 422 en vez de tomarse como «todas»; los nombres del catálogo con «–»,
  «/» o comillas se aceptan.

### Cambiado
- Diálogo de confirmación propio y accesible (`ConfirmacionProvider` / `useConfirmar`) en lugar de
  los `window.confirm` nativos del navegador al eliminar materiales, proyectos, clases, asignaturas,
  vaciar el cronograma o deshacer una revisión de guía.
- En Asignaturas › Material, la subida de archivos pasa a la parte superior de la pestaña, admite
  varios archivos a la vez (arrastrar y soltar o selección múltiple, con cola, progreso y reintento
  de fallidos) y usa directamente la asignatura elegida en el selector único superior, eliminando
  el selector duplicado.
- Cronogramas y sílabos: el estado de la vista se reparte en tres hooks
  (`useCatalogoAsignaturas`, `useCronogramaAsignatura` y `useSubidaSilabo`) y cada panel recibe
  su grupo de estado o acciones con nombre en lugar de unas 75 claves con `{...s}`. En
  «Material», la revisión de carpetas y el vaciado pasan a `useEscaneo` y `useVaciado`. La
  pantalla se ve igual: se comparó el HTML de la vista antigua y la nueva, paso a paso.
- «Descargar PDF» de una guía abre la vista de impresión y su diálogo: el PDF sale con el mismo
  diseño que la vista previa (el PDF sencillo del servidor queda como alternativa). Al imprimir
  ya no salen la fecha, la URL ni los números de página del navegador y los fondos se imprimen
  sin activar «Gráficos de fondo».
- `ML_EN_NUBE` se lee en un solo sitio (`seguridad.en_nube`) y acepta `1`, `true` o `si`.
- `docs/ARCHITECTURE.md` al día: doce servicios, doce routers, cuentas, cuota, actividad,
  generación en segundo plano, tutoría persistente, proveedor OpenAI y vistas partidas.
- La imagen Docker corre sin root (usuario `app`, uid 10001). Un volumen creado por una versión
  anterior se pasa a ese usuario una vez; ver `docs/DESPLIEGUE.md`.
- `MaterialView` y `SilabosView` (unas 1300 líneas cada una) se parten en paneles y hooks
  (`views/material/`, `views/silabos/`) sin cambiar lo que se ve; ambas tienen tests de vista.
- Tipos del dominio (`core/domain/tipos.py`: `Clase`, `Cronograma`, `Parcial`, `Pregunta`)
  en las firmas del puerto de cronogramas y de los servicios de materias, cuestionario y
  repaso. Son `TypedDict`: lo guardado no cambia.
- Manejador central de errores del dominio (`core/domain/errores.py`): cada familia
  (dato inválido, no encontrado, conflicto, no permitido, demasiadas solicitudes) se traduce a
  422/404/409/403/429 en un solo sitio; los routers ya no repiten esos `try/except`.
- La tutoría en curso se guarda en el almacén de la cuenta y sobrevive a un reinicio del
  servidor (Render lo duerme); los pasos ya explicados se reenvían sin consultar a la IA. Las
  abandonadas caducan a los 7 días y se borran al empezar otra.
- Un tercero que conozca el correo ya no bloquea la cuenta con 20 fallos: con la cuenta atacada,
  la dueña entra desde un origen donde ya había entrado; los orígenes desconocidos comparten un
  intento cada 45 s (el mismo ritmo máximo que antes) y los que fallaron esperan 2ⁿ segundos.
- Las fuentes se sirven desde la propia app: la web ya no pide nada a Google.
- En el menú móvil el foco del teclado no sale del menú mientras está abierto.
- La CLI valida los nombres de asignatura nuevos con las mismas reglas que la web.
- En la nube, plugins y proyectos muestran solo el nombre de la carpeta, no la ruta del servidor.
- La tutoría en curso se conserva al cambiar de pantalla o recargar la página. El paso que se
  estaba explicando termina de generarse en el servidor y al volver se recibe sin otra consulta
  a la IA. La tutoría se guarda en el
  navegador (por pestaña y por cuenta) y se puede retomar o descartar.

### Corregido
- Cronograma dentro de una asignatura: al cambiar de asignatura se cierran los formularios
  abiertos (editar o añadir clase, parciales) y se muestra «Cargando…» hasta que llegan sus
  clases; antes la edición de una clase de la asignatura anterior seguía abierta.
- El almacén también rechaza claves con `:` (en Windows, `a/C:x` saldría a la unidad `C:`).
- Docker: el arranque también comprueba que se puede escribir en la carpeta de notas
  (`RUTA_OBSIDIAN`) y en las subcarpetas de datos, y avisa con la orden para arreglarlo.
- `ml up --carpeta` con una carpeta que no existe lo dice y no analiza otra; una ruta relativa
  se toma desde el directorio actual.
- El cuestionario devuelve como mucho las preguntas pedidas, y una pregunta sin asignatura la
  toma de su clase (antes no creaba tarjeta de repaso).
- Un parcial que termina en una clase que no está en el cronograma, o sin nombre, se rechaza
  con 422 (los cortes antiguos guardados con fecha se siguen aceptando).
- Proveedor compatible con OpenAI: un `Retry-After` raro (negativo, NaN) ya no rompe la
  llamada; la clave se borra de los mensajes de error aunque el proveedor la repita; un
  servidor de IA apagado se anuncia como «No se puede conectar…» y no como «saturado», y las
  respuestas tienen un tope de 20 MB.
- El mismo error da el mismo código en toda la API: «no existe» es 404 (también una asignatura
  inexistente en el cuestionario, un proyecto, una clase de guía o un paso de tutoría), una guía
  ya confirmada o sin terminar es 409 y los datos que no valen, 422. Un fallo inesperado al
  editar clases o parciales ya no devuelve el texto de la excepción.
- Una sola dirección con unos 60 intentos de acceso por minuto ya no deja sin entrar a todos:
  cada origen tiene un tope de 15 por minuto que se mira antes del freno global.
- Tras renombrar una asignatura, el repaso y el cuestionario filtrados por el nombre nuevo
  vuelven a ver las tarjetas y clases guardadas con el nombre antiguo.
- Ya no se puede crear o renombrar una asignatura con el nombre que usa otra renombrada (había
  dos «Física» con slugs distintos).
- Móvil: en Tutoría y Repaso el contenido de la IA (bloques de código, tablas, fórmulas,
  direcciones o palabras largas) ensanchaba la página. Ahora las palabras se parten y tablas,
  código y fórmulas se desplazan dentro de su caja (al imprimir se ven enteras).
- Los tests de plugins escribían su memoria en `data/plugins/` del repositorio (los datos
  reales en el equipo del autor). Ahora cada test usa una carpeta de datos temporal y la
  sesión falla si alguno escribe en `data/` fuera de `examples/`.
- `GET /api/repaso/historial?materia=!!!` devolvía todo el historial; ahora responde 422, y
  `materia` y `tema` tienen longitud máxima.
- En Asignaturas › Material y › Proyectos, el filtro por asignatura no encontraba nada en las
  asignaturas de varias palabras (el registro guarda el slug y la vista comparaba el nombre).
- Los mensajes de error con una ruta en medio quedan legibles y la ruta se tapa entera: llega
  hasta la última palabra con separador de la línea (o hasta la comilla), así que una carpeta
  con espacios («Nombre Segundo Apellido») no queda a la vista. También se tapan las rutas UNC y
  las URL (`https://…`) ya no se rompen.
- PostgreSQL: escribir mientras otro hilo lista ya no rompe con «dictionary changed size during
  iteration»; la instantánea en memoria se reemplaza entera en vez de modificarse.
- Un documento JSON corrupto ya no se pierde: se registra el error y, antes de sobrescribirlo,
  se guarda una copia en `respaldos/<clave>.<fecha>.bak` (en la cuenta, si hay login). Uno que
  ni siquiera es texto UTF-8 se sobrescribe (sin copia) en lugar de bloquear el guardado.
- El almacén rechaza claves con `..`, segmentos vacíos, rutas absolutas o `\` (antes una clave
  `../x` leía fuera de la carpeta de datos); con login, una cuenta no puede salir de la suya.
- Actualizar KaTeX a 0.19.1 en todo el árbol corrige GHSA-238p-pmpm-9mq7.
- Procesar un material ya no pisa una edición del cronograma hecha mientras responde la IA.
- Las estadísticas ya no cuentan cronogramas de asignaturas borradas o renombradas.

### Eliminado
- `sincronizador.py`, que no se usaba.
- `apps/cli/commands/snapshot.py`, que no estaba registrado en la CLI y volcaba el código
  completo de un proyecto (sin excluir `.env`). Lo sustituye `ml up --carpeta <ruta>`.

## [1.0.0] - 2026-11-16

Primera versión pública.

### Incluye
- Núcleo hexagonal con dos interfaces: CLI `ml` (Typer) y web `ml-web` (FastAPI + React).
- Lectura de sílabos y alineación del material de clase con el cronograma.
- Generación de una asignatura a partir de solo su nombre.
- Tutoría por clase, cuestionarios, repaso espaciado y guía offline en PDF.
- Notas en Markdown en una carpeta compatible con Obsidian.
- Acceso con cuentas, almacenamiento en archivos o PostgreSQL y despliegue en Render + Neon.
- Reintentos ante la saturación de Gemini y aviso claro cuando falta la clave de la IA.

### Seguridad
- El servidor no arranca en una dirección de red sin acceso con cuentas.
- Rechazo de peticiones a la API desde otros sitios web y tope de tamaño de subida.
- Cookie de sesión `Secure` por HTTPS y documentación de la API oculta cuando hay login.
- `docker-compose.yml` con login obligatorio y puertos publicados solo en el equipo local.

### Licencia
- Distribuido bajo AGPL-3.0-or-later.
