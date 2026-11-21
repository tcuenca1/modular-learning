# Registro de cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y
[Versionado Semántico](https://semver.org/lang/es/).

## [Sin publicar]

### Añadido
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
- Los módulos más largos del backend se parten por lo que hacen, sin cambiar su comportamiento:
  `json_repositorios.py` en un archivo por repositorio (`json_materias`, `json_cronogramas`,
  `json_materiales`, `json_plugins`, `json_proyectos`), el envío de cada tipo de documento a la
  IA sale de `ingesta.py` a `contenido_documento.py` y los plugins Web y Cisco separan su análisis
  (`web_analisis.py`, `cisco_ios.py`). Un test impide que un módulo pase de 500 líneas.
- El estado de la IA que muestra Ajustes (proveedor, si está configurada y cuota de hoy) lo da
  el contenedor (`EstadoIA`) con el mismo contador que descuenta las consultas, en lugar de que
  el router lea el entorno y cree otro contador. El `.env` se lee en un solo sitio
  (`settings.cargar_entorno()`), llamado por `ml-web`, `ml` y `scripts/evaluar_ia.py`.
- Tutorías en curso: se guardan con un puerto propio (`SesionesTutoriaRepo`, con su fake y su
  implementación en el almacén) que da el contenedor, en lugar de que `SessionStore` escriba los
  documentos. El historial que se reenvía a la IA tiene su tipo descrito en `LLMPort`
  (`MensajeHistorial`) y el documento guardado lleva versión (la 2). Cada explicación de un paso
  se guarda una sola vez: el paso apunta a su respuesta en el historial (antes el texto estaba
  también en `explicaciones`). Las tutorías guardadas con la versión anterior se retoman igual.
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
- Ronda 4 de revisión con navegador (resumen en `docs/revision_agentes/ronda4/resumen.md`):
  - «Subir un archivo suelto» parte de la asignatura elegida (antes proponía la primera del
    catálogo y la nota acababa en otra) y el aviso dice a qué asignatura fue.
  - Subir un sílabo sobre una asignatura que ya tiene clases pregunta antes de reemplazarlas.
  - Las fechas de clase imposibles (31/02) se rechazan con un mensaje claro (422) y la web ya no
    las muestra corridas al mes siguiente; una fecha ISO se guarda como dd/mm/aaaa.
  - El campo «Semana» de «Añadir clase» se guarda.
  - Los avisos siguen el tema oscuro.
  - Móvil: el cuestionario ya no se sale de la pantalla (medía 624 px en 320), ni el selector
    de fin de parcial, y los enlaces de la guía offline tienen objetivos táctiles de 44 px.
  - Accesibilidad: etiquetas asociadas en todos los formularios señalados, nombre en los botones
    de solo icono, foco visible en la zona de subida, opciones del repaso con `aria-pressed`, y
    contraste suficiente en el texto índigo oscuro y en los botones verde y ámbar.
- `scripts/evaluar_ia.py` quitaba `DATABASE_URL` para trabajar en una carpeta temporal, pero
  luego el `.env` se cargaba de paso al importar el adaptador de Gemini y la volvía a poner: con
  una base de datos en el `.env`, la evaluación habría escrito en ella. Ahora el `.env` se lee
  antes de quitarla (y no se lee con `--simulado`).
- Los tests ya no leen el `.env` ni ven la clave de IA de la terminal: antes, en el equipo del
  autor, importar el adaptador de Gemini cargaba su `GEMINI_API_KEY` durante los tests.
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
