# Auditoría técnica — ronda 3 (rama `pendientes-noche`)

Seguridad, concurrencia y robustez de los cambios de la rama. Solo figura como hallazgo lo que se
reprodujo con un script o se razonó con evidencia concreta (archivo:línea). Los scripts de prueba
están fuera del repositorio (scratchpad de la sesión, carpeta `auditoria/`); no se ha modificado
código ni tests.

## Resumen

- Suite del backend con PostgreSQL local: **631 passed** (`python -m pytest -q backend`, con
  `ML_TEST_DATABASE_URL`). Contratos de import-linter: **3 kept, 0 broken**. `ruff format`: limpio.
  `ruff check` marca un SIM102 en `backend/tests/unit/test_arquitectura.py`, que **no es de los
  19 commits auditados**: es de un commit posterior (`ba2fe3c`) y de cambios sin confirmar de otro
  agente en la copia de trabajo.
- **Sin hallazgos graves.**
- **6 medios:** la espera progresiva quita en la práctica el tope por cuenta (fuerza bruta
  distribuida unas 39 veces más rápida); el freno global deja que un solo origen bloquee el
  inicio de sesión de todos (ya pasaba antes, pero va contra el objetivo del cambio); el
  adaptador OpenAI reenvía la clave a otro host cuando el proveedor redirige; `sin_rutas` vuelve
  a enseñar nombres de carpeta de Windows con espacios (regresión); las tutorías guardadas no se
  borran nunca; un documento que no es UTF-8 ya no se puede ni sobrescribir (regresión).
- **7 leves:** carreras al persistir la tutoría, `:` en claves de Windows, `Retry-After`
  negativo/NaN y respuestas sin tope, la clave reflejada en los logs, `arranque.sh` no comprueba
  la bóveda, la incoherencia de `ML_EN_NUBE`, y un `except Exception` antiguo que llega al cliente.

## Alcance

Rama `pendientes-noche`, commits `d8508f4..0a0107b` (los 19 que había al empezar). Los tres
commits que llegaron durante la auditoría (`ba2fe3c`, `43aef40`, `c22a443`) no tocan los archivos
del foco y no se revisaron. Revisado:

1. `infrastructure/persistence/almacen.py` (validación de claves, `escribir_json` y respaldos,
   instantánea de PostgreSQL).
2. `apps/api/session_store.py` y `apps/api/generacion.py`, y el router de tutoría.
3. `core/application/autenticacion.py` y `core/domain/usuarios.py` (espera progresiva).
4. `apps/api/errores.py` (manejador central, `sin_rutas`).
5. `infrastructure/llm/openai_compatible.py`.
6. `Dockerfile` y `deploy/arranque.sh`.
7. `seguridad.en_nube` (`ML_EN_NUBE`).

Herramientas: FakeHasheador e InMemoryUsuariosRepo de los tests, servidores HTTP simulados en
127.0.0.1, la base `ml_test` (en un esquema temporal que se borra al terminar) y la imagen
`python:3.15-slim`, ya presente, con volúmenes temporales. No se llamó a ninguna IA real ni a
servicios externos.

## Hallazgos

| ID | Sev. | Hallazgo | Evidencia / reproducción | Propuesta |
|----|------|----------|--------------------------|-----------|
| AT-01 | media | **La espera progresiva elimina el tope por cuenta: la fuerza bruta distribuida es unas 39 veces más rápida.** Antes, 20 fallos por cuenta bloqueaban la cuenta 15 min desde cualquier origen. Ahora, con la cuenta «atacada», solo esperan los orígenes que *ya* fallaron con ella (`autenticacion.py:92-93`); uno nuevo no espera nada. Además la espera 2ⁿ nunca pasa de 16 s: el limitador origen+cuenta (5 fallos) bloquea antes, así que `ESPERA_MAXIMA_CUENTA_ATACADA = 900` (`autenticacion.py:35`) es código muerto y cada origen sigue haciendo 5 intentos cada 15 min con unos 30 s de espera en total. Con IPv6 (una /64 son 2⁶⁴ orígenes) o con `X-Forwarded-For` falsificable (AT-12), conseguir orígenes no cuesta nada. | Simulación con reloj falso y FakeHasheador, contra una cuenta durante 1 h (`p_fuerza_bruta.py`). **Rama:** 1 origen → 20, 20 → 400, 60 → 1200, 180 o más → **3116** contraseñas/h (el techo es el freno global de 60/min). **`main`** (con `git archive`): **80**/h con cualquier número de orígenes. Al día: unas 74 800 frente a 1 920. | Mantener un tope por cuenta para los orígenes *desconocidos* y dejar pasar a la dueña por otra vía: por ejemplo, una cookie firmada de «dispositivo conocido» que se emite al entrar bien y exime del tope de la cuenta (es el patrón de OWASP para el bloqueo de cuentas). Otra opción: que la espera 2ⁿ cuente los fallos de la **cuenta** (n − 20) y no los del origen. Agrupar IPv6 por /64 en `_origen`. Test: N orígenes nuevos contra una cuenta atacada no pasan de X intentos en 15 min. |
| AT-02 | media (antes ya pasaba) | **Un solo origen bloquea el inicio de sesión de todo el servidor.** El freno global se apunta *antes* que los demás (`autenticacion.py:89-90`), así que también cuentan los intentos que luego rechaza el freno por origen. Con 1 petición por segundo desde una IP, la dueña no entra desde la suya. Va contra lo que buscaba `025eb36` («un tercero no bloquea la cuenta»). | `p_global.py`: 60 intentos con correos inventados desde 203.0.113.9 y la dueña, con la contraseña correcta desde 198.51.100.1 → `Demasiados intentos. Espera 5 s.` En `main`: `Espera 1 min.` | Apuntar el intento global **después** de `limitador.comprobar` y `limitador_origen.comprobar` (sigue siendo antes del scrypt). Así un origen bloqueado no gasta el cupo global. Test: un origen bloqueado que insiste no impide entrar a otro. |
| AT-03 | media | **El adaptador OpenAI reenvía la clave a otro host si el proveedor redirige.** `urllib.request.urlopen` (`openai_compatible.py:115,134`) sigue las 301/302/303, convierte el POST en GET y **conserva `Authorization: Bearer`** aunque cambie el host. Basta un proveedor comprometido o mal configurado, o un `OPENAI_BASE_URL` en `http://` en la red local (Ollama o LM Studio) con alguien en medio. | `p_openai.py`: el servidor A (127.0.0.1) responde 302 hacia el servidor B (localhost, en otro puerto). B recibe `Authorization: Bearer sk-PRUEBA-FALSA-123` por GET y la llamada termina «bien», con el texto de B. | Un opener propio cuyo `HTTPRedirectHandler.redirect_request` devuelva `None` (o lance un error): una API de chat no tiene por qué redirigir. Si no, quitar `Authorization` cuando cambie el host. Test con dos servidores locales, como el script. |
| AT-04 | media (regresión) | **`sin_rutas` enseña de nuevo nombres de carpeta de Windows con varios espacios.** El patrón nuevo (`errores.py:27-31`) solo alarga la ruta por un trozo tras un espacio si ese trozo trae `\`. En `C:\Users\Nombre Segundo Apellido\Desktop\x.pdf`, «Segundo» no lo trae y el resto queda a la vista. En `main` el patrón de Windows llegaba hasta el salto de línea y lo tapaba todo. Pasa también entre comillas (el `str()` de un `OSError` de Windows). Las rutas UNC (`\\servidor\recurso\…`) no se tapan nunca, ni antes ni ahora. Las URL quedan destrozadas (`https://x/a/b` → `http<ruta>`, porque `s:/` cuenta como unidad), aunque eso ya pasaba en `main`. | `p_sin_rutas*.py` (36 casos y comparación con el patrón de `main`): `No se pudo leer C:\Users\Nombre Segundo Apellido\Desktop\x.pdf` → `<ruta> Segundo Apellido\Desktop\x.pdf` (en `main`: `<ruta>`). `[Errno 2] …: 'C:\\Users\\Nombre Segundo Apellido\\…'` → lo mismo. `C:\Program Files (x86)\App\x.exe` → `<ruta> Files (x86)\App\x.exe`. En POSIX, `/home/Nombre Segundo Apellido/datos/x.json` deja `Segundo Apellido/datos/x.json`, igual que en `main`. | 1) Una ruta que empieza justo después de `'` o `"` se tapa hasta la comilla de cierre (es el caso de todos los `OSError`). 2) Sin comillas, seguir alargando por trozos mientras quede algún separador más adelante en la misma «frase», o volver al comportamiento de `main` para Windows (hasta el final de la línea): es más seguro que legible. 3) Añadir UNC (`\\\\[^\\\s]+\\`). 4) No tratar como unidad una letra precedida de otra letra (`(?<![A-Za-z])[A-Za-z]:`), lo que arregla las URL. Tests con los casos de arriba. |
| AT-05 | media | **Las tutorías guardadas no caducan de verdad: se acumulan para siempre.** La caducidad de 7 días solo se mira al cargar *ese* id (`session_store.py:82-84`), y ningún código lista ni barre `tutoria/sesiones/` (solo aparece en `session_store.py`). No hay endpoint para borrar una tutoría (solo `finalizar`, `routers/tutoria.py:135-147`), así que «Descartar» o empezar otra deja el documento en el almacén. En PostgreSQL además vive en RAM, porque la instantánea carga la tabla entera (`almacen.py:235`), con historiales que llevan los prompts completos. El techo es la cuota de IA (unas 100 tutorías al día por cuenta). Lo que hay en memoria (`_sesiones`, `RegistroGeneraciones`) tampoco se libera; eso ya pasaba antes. | `p_sesiones.py` (2): 30 días después, al crear otra tutoría, `listar` sigue devolviendo `abc123.json` (la caducada) junto a la nueva. `docs/DESPLIEGUE.md` dice «Una tutoría sin actividad en 7 días caduca». | Barrido de los documentos caducados de la cuenta en `guardar_sesion` (o una vez al día). Tope por cuenta (por ejemplo, las 10 más recientes). Un `DELETE /api/tutoria/{id}` que llame la web al descartar. Expulsar de `_sesiones` y de `generaciones` lo que no se use en N horas. Test con un reloj falso. |
| AT-06 | media (regresión) | **Un documento que no es UTF-8 bloquea también las escrituras.** `escribir_json` lee el documento actual antes de escribir (`almacen.py:394`). `AlmacenArchivos.leer` solo atrapa `OSError` (`almacen.py:132-136`), y un `UnicodeDecodeError` sale tal cual. Antes, `DocumentoJson.escribir` no leía nada y una escritura lo reparaba; ahora cada guardado falla para siempre y no se hace respaldo. Es fácil llegar ahí editando el JSON a mano con un editor que guarda en ANSI o Latin-1. | Script en línea: `repaso/tarjetas.json` con el byte `\xff` → `leer` lanza `UnicodeDecodeError` (también en `main`), `escribir` lanza `UnicodeDecodeError` (en `main` sobrescribía) y `respaldos/` queda vacío. Como es un `ValueError`, en los routers con `except ValueError` llega al cliente como 400 con el texto del códec. | En `leer`, tratar un `UnicodeDecodeError` como contenido corrupto: devolver el texto decodificado con `errors="surrogateescape"` o `"replace"` para que `escribir_json` lo respalde (o un método `leer_bytes` para copiar los bytes intactos) y luego sobrescribir. Test: documento con `\xff` → hay respaldo y la escritura funciona. |
| AT-07 | leve | **Carreras al persistir la tutoría.** (a) `persistir_sesion` serializa (`a_dict`) **fuera** del candado del documento (`session_store.py:61`; el candado solo envuelve la escritura, `almacen.py:393`). Si el hilo de un paso y una duda, o dos pasos, persisten a la vez, el estado más viejo puede escribirse el último y perder una explicación. (b) `a_dict` recorre `explicaciones` y `pasos_completados` mientras otro hilo los cambia (`tutoria.py:51-53`, `264-267`): sale `RuntimeError: dictionary changed size during iteration`, se registra y esa persistencia se pierde (`session_store.py:62`). (c) Tras un reinicio, dos peticiones simultáneas hacen dos `_cargar` y crean dos objetos. La generación muta uno, pero `persistir_sesion` guarda el que quedó en `_sesiones` (`session_store.py:69-71`, `routers/tutoria.py:93-98`). El efecto en todos los casos: tras reiniciar se vuelve a pedir a la IA un paso ya generado (cuota) o queda un historial a medias. | `p_sesiones.py` (3): con la primera escritura retrasada 0,3 s (latencia de Neon), en memoria hay `[0, 1]` y en el almacén `['0']`. (4): `a_dict` concurrente → `dictionary changed size during iteration`. (c) se razona con las líneas citadas. | Un `threading.Lock` por sesión (en `SessionStore`) que envuelva a la vez la mutación del servicio y `a_dict` + escritura, o serializar y escribir dentro de `documento.bloqueo()`. En `obtener_sesion`, usar `setdefault` bajo un candado para que dos cargas devuelvan el mismo objeto. |
| AT-08 | leve | **`validar_clave` deja pasar `:` fuera del primer segmento: en Windows sale de la carpeta.** La comprobación de unidad solo mira `clave[1]` (`almacen.py:64`). `ntpath.join(raiz, "a", "C:x")` da `C:x`: relativo al directorio actual de la unidad C, fuera de `ML_DATA_DIR`. Con login ocurre igual dentro de `cuentas/<id>/…`. También pasan flujos alternativos de NTFS (`x.json:flujo`), nombres reservados (`CON`, `NUL.json`) y segmentos que acaban en espacio o punto (`.. `, `b.`), que Windows normaliza. Hoy las claves salen de slugs: es defensa en profundidad, y en Linux no hay salida. | `p_claves.py` (con `ntpath`): `a/C:x` → `C:x`; `a/C:..` → `C:..`. Rechazadas como debe: `../x`, `a/../b`, `/a`, `\`, NUL, vacíos, `C:/x`, `//srv/x`. `%2e%2e` y los puntos Unicode (`‥`, `．．`) se aceptan, pero el sistema no los interpreta: son nombres literales. | Rechazar `:` y caracteres de control (`< 0x20`) en cualquier segmento, los segmentos que acaben en `.` o en espacio, y los nombres reservados de Windows (`CON`, `PRN`, `AUX`, `NUL`, `COM1-9`, `LPT1-9`, con o sin extensión). Test parametrizado. |
| AT-09 | leve | **`Retry-After` hostil y respuestas sin límite en el adaptador OpenAI.** `float("-5")` o `float("nan")` llegan a `time.sleep` (`openai_compatible.py:145,170`) y lanzan `ValueError`. Los routers con `except ValueError` (por ejemplo `routers/tutoria.py:44`) lo devuelven como 400 con el texto «sleep length must be non-negative». El 429 con `Retry-After: 60` bloquea un hilo de trabajo hasta 3 × 60 s × 2 modelos = 6 min. `TIEMPO_MAXIMO_SEGUNDOS` es el tiempo de espera de cada operación del socket, no del total: un servidor que gotea mantiene la petición viva sin límite. `respuesta.read()` y la lectura del SSE por líneas (`200`, `287`) no tienen tope de tamaño. | `p_openai.py`: `neg -> ValueError sleep length must be non-negative`, `nan -> ValueError Invalid value NaN`. Lo demás se razona con las líneas citadas. El proveedor lo elige el administrador, por eso es leve. | `espera = max(0.0, min(espera, 60.0))` con `math.isfinite`. Un plazo total por llamada (por ejemplo 180 s, comprobando el reloj en `_leer_sse`). `read(LIMITE)` de unos pocos MB y error si se supera. |
| AT-10 | leve | **La clave puede acabar en los logs si el proveedor la refleja.** El mensaje de error del proveedor (hasta 300 caracteres) va dentro de `RuntimeError` (`openai_compatible.py:138,188`), y `error_interno` lo registra completo (`errores.py:115`). Al cliente le llega el 500 genérico, así que no sale de los logs. | `p_openai.py` (`eco`): `RuntimeError El proveedor de IA rechazó la petición: HTTP 401: Invalid key Bearer sk-PRUEBA-FALSA-123`. OpenAI enmascara la clave, pero otros servidores compatibles no tienen por qué. | Sustituir `self._clave` por `***` en `mensaje` antes de crear `_ErrorHTTP` (y en el `str(detalle)` de reserva). Test con el servidor que refleja la clave. |
| AT-11 | leve | **`arranque.sh` solo comprueba la carpeta raíz de datos.** Mira `-w "$DATOS"` y crea dos subcarpetas (`deploy/arranque.sh:13`), pero no revisa la bóveda (`/app/boveda`, volumen `app_boveda` en `docker-compose.yml:43`, citado en `DESPLIEGUE.md`) ni las subcarpetas o archivos que ya existían y son de root. El contenedor arranca y luego falla con el «error confuso» que se quería evitar. | Contenedor `python:3.15-slim` con `-u 10001`, volúmenes creados por root y solo la raíz de datos pasada a 10001 (`docker/prueba.sh`): el script no avisa (salida 0) y luego `boveda NO escribible` y `schedules NO escribible`. | Comprobar también `${RUTA_OBSIDIAN:-/app/boveda}` y buscar algún archivo ajeno: `find "$DATOS" "$BOVEDA" ! -user "$(id -u)" -print -quit`. Si sale algo, el mismo mensaje con la orden `chown`. |
| AT-12 | leve | **`ML_EN_NUBE` acepta `yes` y `ML_REQUIERE_ACCESO` no.** El docstring dice que acepta los mismos valores (`seguridad.py:57,64`), pero `cuentas_activas` no incluye `yes` (`almacen.py:315`). Con `yes` en las dos variables, la nube se activa y el login no (la protección de arranque lo para si se escucha en 0.0.0.0). Además, `true`, `si` o `yes` activan ahora `ML_PROXIES_CONFIABLES=1` por defecto (`seguridad.py:118`). Sin un proxy delante, `X-Forwarded-For` lo controla el cliente y cada petición estrena un «origen», lo que empeora AT-01. Antes eso solo pasaba con `=1`. Las cookies `Secure` también se activan con esos valores: el login deja de funcionar en un `http://` de la red local. | `ML_EN_NUBE=yes ML_REQUIERE_ACCESO=yes` → `nube True login False`. Con cualquier valor «sí»: `ip_cliente('6.6.6.6', '10.0.0.1')` → `6.6.6.6`. | Una sola función `es_si(valor)` para todas las variables booleanas. Al arrancar en nube sin `ML_PROXIES_CONFIABLES` explícito, avisar en el log si llega una petición sin `X-Forwarded-For` (eso indica que no hay proxy). |
| AT-13 | leve (antes ya pasaba) | **Algunos routers devuelven al cliente el texto de cualquier excepción.** `agregar_clase`, `editar_clase` y `guardar_parciales` hacen `except Exception → error_cliente(e)` (`routers/materias.py:110,126,174`): un fallo de infraestructura (PostgreSQL caído, disco lleno, `UnicodeDecodeError`) sale como 400 con su mensaje. `sin_rutas` tapa las rutas, pero no los hosts ni los puertos (por ejemplo, `connection to server at "<host>", port 5432 failed`). | Razonado con las líneas citadas; en `main` está igual (`routers/materias.py:126`). | Con el manejador central ya no hace falta: `except ErrorDominio: raise` y que el resto suba como `error_interno` (500 genérico). |

## Verificado sin hallazgos

- **Claves del almacén en Linux:** rechaza `..`, `.`, segmentos vacíos, rutas absolutas, `\`,
  NUL, `C:` al principio y `//srv`. `%2e%2e` y los puntos Unicode quedan como nombres literales y
  no suben de carpeta. `AlmacenPorCuenta` valida la clave relativa antes de anteponer
  `cuentas/<id>/`, y `cuenta_id` tiene que ser alfanumérico.
- **Respaldos:** se guardan con la clave relativa del almacén de la cuenta, así que quedan
  dentro de `cuentas/<id>/respaldos/`. Se hace uno por cada vez que el documento se corrompe: tras
  el respaldo se escribe JSON válido y la siguiente escritura ya no copia nada, así que no crecen
  sin límite. Tampoco aparecen en los listados por prefijo de los repositorios (`schedules/`…).
- **Instantánea de PostgreSQL:** prueba de estrés contra `ml_test` en un esquema propio, con
  8 hilos, 1200 escrituras, listados y borrados, y la caché caducando cada 2 ms para forzar
  recargas. En 3 ejecuciones: 0 errores y 0 diferencias entre la instantánea y la tabla. Las
  escrituras al mismo documento van serializadas por `bloquear` en `escribir_json` y en la cuota.
  La copia que se hace al escribir cuesta 0,05 ms con 10 000 claves y 1,4 ms con 100 000:
  despreciable frente al viaje a Neon. La recarga no pierde escrituras, porque `_aplicar` espera
  al candado de carga. Lo único que sigue sin cubrir es la escritura desde otro proceso
  (`subir_datos.py`), que ya estaba documentada.
- **Aislamiento de las tutorías:** con login, la cuenta B no ve la sesión de A, ni en memoria ni
  tras un «reinicio» (la clave lleva la cuenta y el documento va bajo `cuentas/<id>/`). El hilo de
  generación hereda la cuenta con `contextvars.copy_context()` (`generacion.py:29-31`). Los ids
  hostiles (`../cuentaA/abc123`, `a/b`, `abc123.json`, más de 64 caracteres, vacío, `%2e%2e`)
  devuelven `None`. Terminar una tutoría mientras se genera un paso no resucita el documento
  (`persistir_sesion` no encuentra la sesión en `_sesiones`).
- **Datos guardados de la tutoría:** materia, tema, pasos, prompts e historial. No hay
  credenciales ni datos de otras cuentas. Las dudas no tienen `max_length`, pero el cuerpo tiene un
  tope de 2 MB y la cuota de IA limita cuántas se envían; solo afecta a la propia cuenta.
- **Memoria de los limitadores:** como mucho 10 000 claves cada uno, con poda de las caducadas.
  El freno global (60/min) impide registrar más de unos 900 fallos en 15 min, así que ese tope
  nunca se alcanza.
- **Manejador central:** cada familia se traduce a su código (404, 409, 422, 403, 429), el 429
  lleva `Retry-After`, `error_cliente` sin código usa el de la familia o 400, y `error_interno`
  responde con un 500 genérico. Lo que sí tapa `sin_rutas` (además de lo de AT-04): las rutas
  POSIX entre comillas, con varios niveles y tras `=`, `:` o tabulador, las de Windows con
  `/`, y una sola carpeta con espacios (`C:\Users\ana lopez\x.pdf`). Las fechas `12/05/2025` y las
  rutas relativas no se tocan.
- **Adaptador OpenAI:** la clave solo va en la cabecera y no aparece en los mensajes al cliente
  (500 o 503 genéricos). `OPENAI_BASE_URL` solo se puede poner en el entorno: ningún router permite
  cambiarla, así que el SSRF queda en manos del administrador. Hay un tiempo de espera de 120 s
  por operación del socket.
- **Dockerfile:** `USER 10001:10001` numérico. El código y los ejemplos son de root y la app no
  puede cambiarlos. `/app/data` y `/app/boveda` son de `app`, y el home `/home/app` existe. La
  semilla se copia con `cp -rn`, sin pisar nada. Un volumen de root se detecta y el mensaje de
  error trae la orden exacta (falta lo de AT-11).
- **`ML_EN_NUBE`:** todos los sitios que lo leían usan ya `en_nube()` (búsqueda en `apps/`,
  `deploy/`, `Dockerfile` y `render.yaml`). Aceptar más valores solo activa más protecciones
  (HSTS, ocultar la documentación y las rutas), salvo lo que se cuenta en AT-12.

## No verificado

- No se construyó la imagen Docker completa: hace falta red para `npm ci` y `pip`. El
  comportamiento de `arranque.sh` se probó por separado con la imagen base.
- No se comprobó en un Windows real si los segmentos `.. ` o `... ` suben de carpeta. AT-08 se
  basa en `ntpath`, que modela `os.path` en Windows.
- No se probó contra proveedores reales (OpenAI, Groq…) si reflejan la clave o si redirigen.
