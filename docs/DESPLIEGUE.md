# Despliegue

Modular Learning se puede usar de tres formas:

| Forma | Para qué | Datos |
|---|---|---|
| **Local** (`ml-web`) | Uso personal en tu equipo | Archivos en `data/` |
| **Docker Compose** | Probar la imagen de producción, o un servidor propio | PostgreSQL en un contenedor |
| **Render + Neon** | Tenerlo en la nube con planes gratuitos | PostgreSQL en Neon |

La instalación local está en el [README](../README.md). Aquí se explican las otras dos, las cuentas y lo que debes saber antes de abrir el servidor a otras personas.

## Antes de exponerlo a la red

`ml-web` solo escucha en tu equipo (`127.0.0.1`) por defecto. Si lo abres a tu red o a Internet:

- **Activa el acceso con cuentas:** `ML_REQUIERE_ACCESO=1`, `ML_USUARIO` y `ML_CONTRASENA` (mínimo 10 caracteres). Sin login, cualquiera que llegue al servidor puede leer las carpetas configuradas y gastar tu cuota de IA. Por eso el servidor **se niega a arrancar** en una dirección que no sea local si no hay login. `ML_ACEPTO_SIN_LOGIN=1` lo fuerza; no lo uses salvo en una red aislada.
- **Usa HTTPS** con un proxy inverso (Caddy, nginx, el de tu plataforma) que envíe `X-Forwarded-Proto: https`. La cookie de sesión se marca `Secure` cuando la petición llega cifrada.
- **Declara tu dominio** en `ML_HOSTS_PERMITIDOS` (separados por comas). Un `Host` distinto recibe 400, salvo `/api/salud`. Por defecto: `localhost,127.0.0.1`.
- **No publiques el puerto de PostgreSQL.** El `docker-compose.yml` lo deja solo en `127.0.0.1`.
- **Define `ML_EN_NUBE=1`** si el servidor no es tu propio equipo: añade HSTS y oculta el escaneo de carpetas locales, que en un servidor remoto no tiene sentido.

Protecciones que ya vienen activas: cabeceras de seguridad (CSP, `X-Frame-Options`, `nosniff`), rechazo de peticiones a la API desde otros sitios web, tope de tamaño de subida (`ML_MAX_SUBIDA_MB`, 25 MB por defecto) y documentación de la API (`/docs`) oculta cuando hay login o `ML_EN_NUBE=1`.

**IP real detrás de un proxy.** El bloqueo por intentos y el registro de actividad usan la IP del visitante. Cada proxy delante del servidor añade una dirección a `X-Forwarded-For`; `ML_PROXIES_CONFIABLES` dice cuántos son tuyos (por defecto 1 con `ML_EN_NUBE=1`, 0 en local). Para comprobarlo, entra desde dos redes distintas (por ejemplo wifi y datos del móvil) y mira **Usuarios › Actividad**: si los dos accesos muestran la misma dirección, sube el valor en 1. La web avisa si ve todos los accesos desde una sola dirección.

Límites conocidos: el bloqueo por intentos fallidos vive en memoria (se reinicia con el servidor). Está pensado para pocos usuarios de confianza, no para un servicio abierto al público.

## Docker Compose

`docker-compose.yml` levanta la imagen de producción y un PostgreSQL 16. El login está siempre activo y los puertos solo se publican en `127.0.0.1`.

1. Define en `.env` (cópialo de `.env.example` si no existe):

   ```ini
   POSTGRES_PASSWORD=una_contrasena_solo_con_letras_y_numeros
   ML_USUARIO=tu_usuario
   ML_CONTRASENA=una-contrasena-larga
   GEMINI_API_KEY=tu_clave
   ```

   Sin las tres primeras, `docker compose` se detiene con un mensaje que dice cuál falta.

2. Construye y arranca:

   ```bash
   docker compose up --build
   ```

3. Abre <http://localhost:8000> y entra con `ML_USUARIO` y `ML_CONTRASENA`. La primera vez, la cuenta de administrador recibe los datos de ejemplo.

4. Para borrar todo, incluidos los volúmenes de datos:

   ```bash
   docker compose down -v
   ```

Las notas generadas quedan en el volumen `app_boveda`, y los datos de la aplicación en la base (`db_data`).

La imagen corre **sin root**, con el usuario `app` (uid y gid `10001`). Los volúmenes nuevos ya
nacen con ese dueño. Si tus volúmenes `app_data` o `app_boveda` vienen de una versión anterior
(que corría como root), el contenedor se detiene al arrancar con un mensaje que lo explica; pásalos
al usuario 10001 una sola vez:

```bash
docker compose run --rm --no-deps -u 0 --entrypoint chown app -R 10001:10001 /app/data /app/boveda
```

Si montas una carpeta del equipo (`-v ./datos:/app/data`) en lugar de un volumen, dale el mismo
dueño (`sudo chown -R 10001:10001 ./datos`) o arranca con `--user "$(id -u):$(id -g)"`.

## Render + Neon

La web corre en Render con el `Dockerfile` y los datos viven en PostgreSQL en Neon. El disco del plan gratuito de Render se borra en cada reinicio; por eso, cuando existe `DATABASE_URL`, el backend guarda todo en la tabla `documentos` en lugar de en archivos.

### 1. Base de datos en Neon

1. Crea una cuenta y un proyecto en <https://neon.tech>, en una región cercana a la de Render.
2. En **Connection Details**, copia la cadena de conexión (`postgresql://…?sslmode=require`). Trátala como una contraseña.

### 2. Servicio web en Render

1. Haz un *fork* de este repositorio en tu cuenta de GitHub.
2. En <https://render.com>, conecta tu GitHub y elige **New → Blueprint** con tu *fork*. Render lee `render.yaml`. Si el nombre del servicio (`modular-learning`) ya está ocupado, cámbialo en ese archivo.
3. Rellena las variables que pide:
   - `DATABASE_URL`: la cadena de Neon.
   - `GEMINI_API_KEY`: tu clave de Gemini.
   - `ML_USUARIO` y `ML_CONTRASENA`: la cuenta de administrador. Sin contraseña la API responde 503.
4. **Apply**. El primer build tarda unos minutos.

El blueprint define además `ML_EN_NUBE=1`, genera `ML_SECRETO_SESION` y activa `ML_SEMBRAR_EJEMPLOS=1` (carga los datos de ejemplo en la cuenta de administrador la primera vez; quítala cuando subas tus datos).

Cada push a la rama vuelve a desplegar. En el plan gratuito el servicio se duerme tras 15 minutos sin uso (la primera visita después tarda alrededor de un minuto) y Neon suspende su cómputo tras unos minutos sin consultas.

### 3. Subir tus datos locales a tu cuenta

Con el entorno virtual activo y la cadena de Neon en `DATABASE_URL`:

```powershell
# Windows (PowerShell)
$env:DATABASE_URL = 'postgresql://…'
$env:ML_REQUIERE_ACCESO = '1'
python deploy\subir_datos.py --usuario TU_USUARIO                        # simula
python deploy\subir_datos.py --usuario TU_USUARIO --reemplazar --subir   # sube
```

```bash
# Linux / macOS
export DATABASE_URL='postgresql://…' ML_REQUIERE_ACCESO=1
python deploy/subir_datos.py --usuario TU_USUARIO                        # simula
python deploy/subir_datos.py --usuario TU_USUARIO --reemplazar --subir   # sube
```

La cuenta debe existir (la de administrador se crea al arrancar el servidor). `--reemplazar` borra antes lo que tenga la cuenta, por ejemplo los datos de ejemplo. Los ajustes de carpetas se sustituyen por rutas del servidor.

### Qué cambia en la nube

- **Carpetas locales:** el escaneo y la ingesta desde carpetas no existen; el material se sube archivo a archivo desde la web.
- **Documentos `.docx`:** sin LibreOffice se envía el texto con sus tablas y la IA describe cada imagen por separado (hasta 6 por documento; cada una cuenta como una consulta).
- **Presentaciones `.pptx`:** la imagen no incluye LibreOffice, así que se extrae el texto, las tablas, las notas del orador y la IA describe las imágenes incrustadas (hasta 6 por presentación; los diagramas vectoriales/SmartArt pueden omitirse).
- **Notas en Markdown:** se escriben en el disco temporal del contenedor y se pierden al reiniciar en el plan gratuito. Las clases y las tarjetas de repaso sí quedan en la base.
- **Tutoría en curso:** se guarda en la base de la cuenta (`tutoria/sesiones/`) tras cada paso y cada duda; si el servicio se duerme o reinicia, se retoma donde estaba y los pasos ya explicados no vuelven a consultar a la IA. Una tutoría sin actividad en 7 días caduca y se borra al empezar la siguiente. Lo que estuviera generándose justo en el reinicio se pide de nuevo.

## Cuentas y login

Con `ML_REQUIERE_ACCESO=1` (lo fijan el `Dockerfile` y el `docker-compose.yml`) la web pide iniciar sesión.

- **Cuentas:** correo o usuario y contraseña de 10 a 128 caracteres, guardada con hash `scrypt`. El administrador crea las cuentas en **Ajustes › Cuenta** y puede desactivarlas o restablecer su contraseña.
- **Registro (desactivado por defecto):** para que cada persona cree su cuenta desde la pantalla de acceso, define `ML_CODIGO_REGISTRO` (solo quien tenga ese código de invitación) o `ML_REGISTRO_ABIERTO=1` (cualquiera que llegue al servidor). Las cuentas nuevas no son administradoras. Se aceptan 5 intentos por hora desde un mismo origen y `ML_MAX_CUENTAS` cuentas en total (50 por defecto). Toda cuenta usa tu clave de IA: en un servidor abierto a Internet, prefiere el código de invitación.
- **Cuota de IA:** cada cuenta de usuario puede hacer 100 consultas de IA al día (`ML_CUOTA_IA_DIARIA`; `0` la desactiva) y las cuentas administradoras 500 (`ML_CUOTA_IA_ADMIN`). El administrador puede ajustar ambos límites desde **Usuarios** sin reiniciar, hasta el tope de seguridad (`ML_CUOTA_IA_MAXIMA`, 2000 por defecto). Una consulta es una explicación, una duda, un cuestionario o un archivo procesado. Al agotarla la API responde 429 hasta el día siguiente (UTC). El uso del día se ve en **Ajustes**. En modo local sin login no hay cuota.
- **Administrador:** se crea al arrancar con `ML_USUARIO` (por defecto `estudiante`) y `ML_CONTRASENA`. La contraseña que cambies en la web se conserva entre reinicios. Si la olvidas, pon un valor distinto en `ML_CONTRASENA` y reinicia: se restablece y se cierran las sesiones anteriores.
- **Portada:** sin sesión, `/` muestra una página de bienvenida y el acceso está en `/entrar`; cualquier otra ruta lleva al acceso y vuelve a ella tras entrar. En modo local sin login no hay portada.
- **Sesión:** cookie `HttpOnly`, `SameSite=Lax`, firmada y válida 14 días; `Secure` por HTTPS. Cada sesión queda registrada en el servidor: **Salir** la anula aunque alguien haya copiado la cookie, y en **Ajustes › Cuenta** se ven las sesiones abiertas para cerrarlas una a una o todas las demás. Cambiar o restablecer la contraseña, o desactivar la cuenta, cierra las demás sesiones. Al actualizar desde la 1.0.0 hay que volver a iniciar sesión una vez. `ML_SECRETO_SESION` firma las sesiones; si falta, el servidor genera un secreto aleatorio y lo guarda.
- **Bloqueo:** cinco fallos por origen y usuario, o 20 por origen, bloquean 15 minutos. Con 20 fallos en una cuenta desde varios orígenes, la cuenta no se bloquea para todos (quien conozca el correo podría dejarla inutilizable): desde los orígenes donde la cuenta ya entró se sigue entrando sin esperar; los demás comparten un intento cada 45 s (unos 80 por hora, como el bloqueo anterior, por muchas direcciones que use el atacante), y cada origen que ya falló espera además 2ⁿ segundos. Los orígenes conocidos se recuerdan en memoria y se olvidan al reiniciar. Cada origen puede hacer como mucho 15 intentos por minuto, y eso se mira antes del tope global: una sola dirección no puede agotarlo y dejar sin acceso a los demás. Además, el servidor acepta como mucho 60 intentos de inicio de sesión por minuto en total, y los rechaza antes de calcular el hash de la contraseña: una avalancha de intentos no agota la CPU.
- **Actividad (administrador):** **Usuarios** muestra los últimos 7 días: inicios de sesión, intentos fallidos y salidas (con hora, navegador y dirección IP), qué hizo cada cuenta en resumen (tutorías, guías, cuestionarios, consultas de IA…) y cuántas visitas sin sesión recibió la web. De las visitas solo se cuenta el número. Se guarda 30 días. Si lo publicas para otras personas, avísalo en tu política de privacidad.
- **Datos por cuenta:** cada cuenta ve solo sus asignaturas, cronogramas, repasos, guías y notas.
- **Sin `ML_REQUIERE_ACCESO`:** no hay login y todo se guarda en `data/`. Es el modo local.

## Variables de entorno

| Variable | Para qué |
|---|---|
| `ML_PROVEEDOR_IA` | `gemini` (por defecto) u `openai` (cualquier API compatible con la de OpenAI); otro valor detiene el arranque |
| `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_MODELO_TEXTO`, `GEMINI_MODELO_RESPALDO` | Clave y modelos de Gemini (`GEMINI_MODELO_TEXTO` opcional para solo texto, p. ej. `gemma-3-27b-it`) |
| `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_MODELO_RESPALDO` | URL base, clave y modelos del proveedor compatible con OpenAI (solo con `ML_PROVEEDOR_IA=openai`) |
| `ML_DATA_DIR` | Carpeta de datos (modo archivos) |
| `RUTA_MATERIAL`, `RUTA_OBSIDIAN` | Carpetas de material y de notas |
| `WEB_HOST`, `WEB_PORT` | Dirección y puerto de `ml-web` |
| `DATABASE_URL` | Usa PostgreSQL en lugar de archivos |
| `ML_REQUIERE_ACCESO`, `ML_USUARIO`, `ML_CONTRASENA`, `ML_SECRETO_SESION` | Acceso con cuentas |
| `ML_REGISTRO_ABIERTO`, `ML_CODIGO_REGISTRO`, `ML_MAX_CUENTAS` | Registro de cuentas por la propia persona |
| `ML_CUOTA_IA_DIARIA`, `ML_CUOTA_IA_ADMIN`, `ML_CUOTA_IA_MAXIMA` | Consultas de IA por día: usuarios (100; `0` sin límite), admin (500) y tope de seguridad (2000) |
| `ML_PROXIES_CONFIABLES` | Proxies propios delante del servidor, para ver la IP real (1 en la nube) |
| `ML_HOSTS_PERMITIDOS` | Hosts aceptados |
| `ML_EN_NUBE` | Modo servidor remoto (HSTS, cookies `Secure`, `/docs` oculto); `1`, `true` o `si` |
| `ML_MODO_LOCAL` | Activa carpetas locales, Obsidian, proyectos y plugins en `ml-web` (`false` por defecto; se ignora con nube o cuentas) |
| `ML_MAX_SUBIDA_MB` | Tamaño máximo de un archivo subido (25) |
| `ML_SEMBRAR_EJEMPLOS` | Carga los datos de ejemplo en el administrador |
| `ML_ACEPTO_SIN_LOGIN` | Permite escuchar en la red sin login (no recomendado) |
| `ML_CACHE_SEGUNDOS`, `ML_UMBRAL_LENTA_MS` | Caché de PostgreSQL y umbral del aviso de petición lenta |

## Rendimiento

Con PostgreSQL, el servidor carga la tabla `documentos` en memoria y atiende las lecturas desde ahí; la copia caduca a los 30 segundos (`ML_CACHE_SEGUNDOS`). Está pensado para un solo proceso y pocos datos. Cada respuesta lleva `Server-Timing`, y las peticiones de más de 700 ms (`ML_UMBRAL_LENTA_MS`) quedan en el log como `Petición lenta`.

## Proveedor de IA

Por defecto la IA es Google Gemini (`GEMINI_API_KEY`). Para usar otra API compatible con la de
OpenAI (`POST /chat/completions`), define:

```bash
ML_PROVEEDOR_IA=openai
OPENAI_BASE_URL=https://api.openai.com/v1   # por defecto
OPENAI_API_KEY=tu_clave
OPENAI_MODEL=gpt-4o-mini                    # por defecto
# OPENAI_MODELO_RESPALDO=otro-modelo        # si el principal sigue saturado
```

| Proveedor | `OPENAI_BASE_URL` | Clave |
|---|---|---|
| OpenAI | `https://api.openai.com/v1` | sí |
| Groq | `https://api.groq.com/openai/v1` | sí |
| OpenRouter | `https://openrouter.ai/api/v1` | sí |
| DeepSeek | `https://api.deepseek.com/v1` | sí |
| Ollama (local) | `http://localhost:11434/v1` | no |
| LM Studio (local) | `http://localhost:1234/v1` | no |

Igual que con Gemini: los fallos pasajeros (5xx, red) se reintentan con espera creciente, un 429
respeta `Retry-After`, después se prueba el modelo de respaldo y, si nada responde, la web muestra
«El servicio de IA está saturado». La cuota diaria por cuenta (`ML_CUOTA_IA_DIARIA`) se aplica
igual. Diferencias:

- **Imágenes** (figuras de un `.docx`, material con fotos): el modelo debe admitir visión.
- **PDF:** se envía su texto (no todos los proveedores aceptan archivos), así que un PDF
  escaneado sin capa de texto llega vacío.
- **JSON:** se pide `response_format: json_object`; algunos modelos locales lo ignoran, pero la
  respuesta se interpreta igual si trae el JSON en un bloque de código.

Este adaptador está probado contra un servidor simulado, no contra cada proveedor real.

## Acceso público y sincronización con la App Desktop

Cuando decidas abrir tu instancia web (por ejemplo en Render + Neon) a otros usuarios:

1. **Activa el acceso por cuentas:** define `ML_REQUIERE_ACCESO=1`, `ML_USUARIO` y `ML_CONTRASENA` (cuenta administradora inicial), junto con `DATABASE_URL` y `ML_HOSTS_PERMITIDOS`.
2. **Controla el registro por etapas:**
   - *Beta cerrada:* define `ML_CODIGO_REGISTRO=<tu-codigo>` (el formulario `/entrar?crear=1` pedirá el código de invitación).
   - *Registro abierto:* elimina `ML_CODIGO_REGISTRO` y define `ML_REGISTRO_ABIERTO=1` (ajusta `ML_MAX_CUENTAS` y `ML_CUOTA_IA_DIARIA` según tu presupuesto de IA).
3. **Páginas legales y tarjeta social:** `/privacidad`, `/terminos` y `/portada/og-social.png` se sirven automáticamente sin exigir sesión.
4. **Enlace opcional Web ↔ Desktop:** cualquier usuario con cuenta puede copiar la URL de la instancia desde **Ajustes → Cuenta → Conectar con la App Desktop** y pegarla en **Ajustes → Cuenta web y sincronización** dentro de la App Desktop. Desktop sigue siendo local-first sin conexión y sincroniza automáticamente al abrir y al cerrar (además de manualmente cuando el usuario quiera), excluyendo siempre claves de API y rutas locales.
