# Revisión de QA — rama `pendientes-noche` (ronda 3)

## Resumen

Recorrí como usuario, por la API (TestClient y servidor real en local) y por la CLI, los flujos
que cambian los 19 commits de la rama sobre `main`. **No encontré fallos graves**: no se pierden
datos, no hay fallos de seguridad nuevos que abran acceso, y los códigos HTTP de error son
idénticos a los de `main` en las 57 peticiones que comparé.

Hallazgos **medios** (4):

- **QA-01**: el cuestionario y el repaso por asignatura responden 422 para asignaturas que ya
  están en el catálogo con un nombre que no pasa las reglas actuales (por ejemplo `Inglés B1 –
  Intermedio` o `Física/Química I`). Esos nombres se pueden crear hoy guardando un sílabo. Para
  esas asignaturas, el filtro de Estudiar › Repaso no funciona.
- **QA-02**: si se renombra una asignatura, el repaso filtrado por su nombre nuevo deja de contar
  las tarjetas creadas antes del cambio de nombre.
- **QA-03**: un valor no válido en `ML_PROVEEDOR_IA` (`claude`, una errata) no impide el
  arranque, pero luego **toda** la API responde 500, incluidas las pantallas que no usan IA.
- **QA-04** (seguridad, decisión consciente): la espera progresiva quita el tope de 20 fallos
  por cuenta. Contra una cuenta, un atacante con muchas IP solo choca con el freno global de
  60 intentos por minuto: en `main` hacía 20 intentos y luego recibía 429, en la rama hace 55 de
  55. La espera 2ⁿ nunca pasa de 16 s.

El resto son leves (QA-05 a QA-14). La suite completa de backend y frontend pasa.

## Metodología

- Entorno: el `venv` del repositorio y Node con `node_modules` ya instalados. Datos: copias de
  `data/examples` en una carpeta temporal (nunca `data/` ni `.env`). La bóveda de Obsidian y la
  carpeta de material apuntaban a carpetas temporales (`RUTA_OBSIDIAN` y `RUTA_MATERIAL`).
- **Ninguna llamada a una IA real.** Usé dos dobles de prueba:
  - En proceso: `FakeLLM` de `backend/tests/unit/application/fake_adapters.py`, inyectado en el
    contenedor y probado con `TestClient`.
  - Servidor real en local (`python -c "from modular_learning.apps.api.main import run; run()"`
    con `ML_DATA_DIR`, `WEB_PORT` y `GEMINI_API_KEY` vacía): usé `ML_PROVEEDOR_IA=openai` y
    `OPENAI_BASE_URL=http://127.0.0.1:8199`. En ese puerto corría un servidor falso en Python,
    escuchando solo en `127.0.0.1`, que imita `/chat/completions` (también en *streaming*) y
    anota cada petición. Así recorrí el adaptador nuevo y la tutoría de principio a fin y conté
    las consultas «a la IA».
- Comparación con `main`: extraje `git archive main backend` a una carpeta temporal y ejecuté
  los mismos guiones con `PYTHONPATH` apuntando a cada versión.
- CLI: `ml quiz` y `ml up` con una pseudoterminal (`script`) para manejar los menús de
  `questionary`.
- Sin navegador: el frontend lo revisé con `npx vitest run`, `npm run lint`, `npm run build` y
  leyendo el código.
- Aviso: mientras yo probaba, otro agente modificó en el árbol de trabajo
  `openai_compatible.py`, `gemini_adapter.py` y `core/domain/json_llm.py`. Casi todas mis
  pruebas son anteriores a esos cambios. Al terminar, `git status` solo mostraba
  `docs/revision_agentes/`.

### Resultado de las suites

| Comando | Resultado |
|---|---|
| `python -m pytest -q backend` | 626 passed, 5 skipped (los de PostgreSQL) |
| `ruff check backend` | All checks passed |
| `lint-imports --config backend/pyproject.toml` | 3 kept, 0 broken |
| `npx vitest run` (frontend) | 20 archivos, 151 tests passed |
| `npm run lint` / `npm run build` | sin errores |

## Hallazgos

| Id | Severidad | Pasos para reproducir | Esperado | Obtenido | Archivo:línea probable |
|---|---|---|---|---|---|
| QA-01 | media | 1. `POST /api/silabo/guardar` con `{"materia":"Inglés B1 – Intermedio","datos":{"clases":[{"clase":1,"tema":"Tema uno","estado":"completado"}]}}` (también vale `Física/Química I` o `Cálculo «avanzado»`). La asignatura entra en el catálogo y `GET /api/materias` la lista. 2. `GET /api/quiz/generar?materia=Inglés B1 – Intermedio`, `GET /api/repaso/resumen?materia=…` y `GET /api/repaso/pendientes?materia=…`. 3. Lo mismo en la CLI: `ml quiz -m "Inglés B1 – Intermedio"`. | Una asignatura que ya está en el catálogo se puede filtrar tal cual, como hace `validar_materia_recibida` para la tutoría, que sí responde 200. | 422 «El nombre de la asignatura solo admite letras, números…» en los tres endpoints y error en la CLI. En la web, el desplegable de Repaso ofrece la asignatura, pero el resumen falla (`resumen=null`) y el cuestionario da error. | `core/domain/materias.py:97` (`slug_de_filtro` valida con `validar_nombre_materia` sin buscar antes en el catálogo). El origen está en `apps/api/routers/silabo.py:76` y `core/application/silabo.py:210-225`: `guardar_cronograma` añade el nombre sin validarlo. También pasaría con nombres anteriores a las reglas. |
| QA-02 | media | 1. Con `FakeLLM` devolviendo preguntas con `materia: "Redes y Comunicaciones"`: `GET /api/quiz/generar?materia=Redes y Comunicaciones` y luego `POST /api/quiz/evaluar` (se crean 3 tarjetas). 2. `PUT /api/materias/redes-y-comunicaciones` con `{"nombre":"Redes I"}`. 3. `GET /api/repaso/resumen?materia=Redes I`. | `total: 3`: las tarjetas son de esa asignatura, cuyo slug no cambió. | `total: 0`. Con el nombre viejo sí salen 3, pero la web ya solo ofrece «Redes I». `pendientes?materia=Redes I` respondería 404 «No tienes preguntas pendientes…». El cuestionario nuevo sí filtra bien, porque resuelve el cronograma a través del catálogo. | `core/application/repaso.py:127` y `:164`: `filtro_materia` compara el slug del nombre escrito con el slug de `t.materia` (el nombre guardado en la tarjeta). Habría que resolver ambos a través del catálogo, por slug estable. |
| QA-03 | media | Arrancar el servidor con `ML_PROVEEDOR_IA=claude` (o cualquier errata). | Que no arranque y diga claramente qué variable está mal, o que arranque con la IA desactivada y el aviso de siempre. | Arranca. `GET /` responde 200, pero `GET /api/config`, `/api/materias`, `/api/stats`… responden **500 Internal Server Error**. El motivo (`ValueError: ML_PROVEEDOR_IA='claude' no es válido`) solo aparece en el registro del servidor. Toda la web queda inutilizable, no solo la IA. | `infrastructure/llm/gestor_llm.py:19-20` (`proveedor_ia` lanza). Lo llaman `bootstrap.py:144`, que construye el contenedor en la primera petición, y `routers/config.py`. |
| QA-04 | media (seguridad; decisión documentada) | `ML_REQUIERE_ACCESO=1`, `ML_PROXIES_CONFIABLES=1`. 55 `POST /api/auth/login` con contraseña mala contra la misma cuenta, cada uno con un `X-Forwarded-For` distinto. Repetido con el código de `main`. | Que siga habiendo un tope de intentos por cuenta frente a fuerza bruta distribuida, aunque no bloquee a la dueña. | `main`: 20 respuestas 401 y 35 respuestas 429. Rama: **55 respuestas 401** (todas llegan al hash). El único tope que queda es el global de 60/min, unos 86 000 intentos al día contra una cuenta. La espera 2ⁿ solo afecta a orígenes que ya fallaron, y como el limitador origen+usuario bloquea al 5.º fallo, nunca pasa de 16 s: `ESPERA_MAXIMA_CUENTA_ATACADA = 900` no se alcanza nunca. Lo bueno: la dueña entra desde su IP (200, en `main` 429). | `core/application/autenticacion.py:92-93`. Se podría mantener un tope por cuenta más alto (por ejemplo 200 por ventana) o un retardo creciente común a todos los orígenes nuevos. |
| QA-05 | leve | `FakeLLM` devuelve 10 preguntas. `GET /api/quiz/generar?materia=Redes y Comunicaciones&cantidad=3`. | 3 preguntas. | 10 preguntas: `cantidad` solo va en el prompt y no se recorta la respuesta. | `core/application/evaluacion.py:176-190` (falta `preguntas[:cantidad]`). |
| QA-06 | leve | Cuestionario filtrado por asignatura con un LLM que no rellena `materia` en las preguntas (el servidor falso lo hace). Responderlo. | Con el filtro, la asignatura se sabe: las tarjetas deberían quedar ligadas a ella. | Preguntas con `materia: ""`. `registrar_resultados` las descarta y no se crea ninguna tarjeta de repaso (igual en `ml quiz -m …`). Tampoco se rechaza una pregunta que el modelo atribuya a otra asignatura. | `core/application/evaluacion.py:184`. |
| QA-07 | leve | Asignatura inexistente `Química`: `GET /api/quiz/generar?materia=Química`, `/api/repaso/resumen?materia=Química` y `/api/repaso/pendientes?materia=Química`. | La misma respuesta en los tres (404 «No encuentro la asignatura»). | Quiz: **400** «No encuentro la asignatura «Química»». Resumen: **200** con ceros. Pendientes: **404** «No tienes preguntas pendientes de repaso hoy en «Química»». La asignatura sin clases completadas también da 400 (pasa en `main`). | `core/application/evaluacion.py:108` (`ValueError` en vez de `NoEncontrado`) y `apps/api/routers/repaso.py:21-44`. |
| QA-08 | leve | `ml up --carpeta <material>/no-existe` y elegir «Web (Proyectos)»; después `ml up --carpeta material/web1` (relativa al directorio actual). | Con una carpeta inexistente, un aviso claro. Con una ruta relativa válida, que la acepte (el antiguo `snapshot.py` aceptaba rutas relativas). | Inexistente: **analiza en silencio otra carpeta** (la convencional) y guarda ese análisis en la memoria del plugin. Relativa: «La carpeta del plugin debe estar dentro de la carpeta de material» aunque lo esté. Con «Todos», la misma carpeta se pasa también a Cisco y Node-RED (sin efecto, pero el informe lo lista como «Carpeta Asignada»). | `core/application/plugins.py:150`, `:168` y `:187`. `core/domain/rutas.py:21` (una ruta relativa contra una base absoluta devuelve `False`). La CLI podría hacer `os.path.abspath` antes. |
| QA-09 | leve | `ML_PROVEEDOR_IA=openai`, `OPENAI_BASE_URL=http://127.0.0.1:8198` (puerto cerrado, como un Ollama apagado). `POST /api/tutoria/iniciar`. | Un mensaje que apunte a «no puedo conectar con el servidor de IA configurado». | Después de unos 10,5 s de reintentos, 503 «El servicio de IA está saturado en este momento…»: confunde a quien tiene la URL mal o el servidor apagado. | `infrastructure/llm/openai_compatible.py:168-193` (un `URLError` de conexión rechazada se trata como transitorio y acaba en el mensaje genérico de `LLMNoDisponible`). |
| QA-10 | leve | Iniciar tutorías y no finalizarlas nunca. | Que los documentos caducados se borren en algún momento. | `tutoria/sesiones/<id>.json` (con todo el historial) solo se borra si alguien vuelve a pedir esa sesión después de 7 días. Las abandonadas se acumulan para siempre. Con PostgreSQL, además, ocupan la instantánea en memoria del proceso. | `apps/api/session_store.py:78-84`. |
| QA-11 | leve | Corromper `config/materias.json` (o un cronograma) y abrir la web: `GET /api/materias` y luego `POST /api/materias/nueva/clases`. | Conservar el original y avisar al usuario. | Se conserva: queda una copia en `respaldos/<clave>.<fecha>.bak`, dentro de `cuentas/<id>/` con login (comprobado con y sin login). Pero el usuario no recibe ningún aviso: ve el catálogo o el cronograma vacío y, en cuanto guarda algo, el documento queda reemplazado solo con lo nuevo. Recuperar el resto es manual. El catálogo, sin login, se regenera desde `materias.txt`; con login queda vacío. | `infrastructure/persistence/almacen.py:425-431` y `json_repositorios.py`. Comportamiento según el diseño del CHANGELOG; lo anoto como posible mejora. |
| QA-12 | leve (ya en `main`) | `POST /api/materias {"nombre":"Química"}`, `PUT /api/materias/quimica {"nombre":"Física"}` y después `POST /api/materias {"nombre":"Física"}`. | 409: ya hay una asignatura llamada «Física». | 201: el catálogo queda con dos «Física» (slugs `quimica` y `fisica`). | `core/application/materias.py:65-71` (`crear_materia` solo compara slugs, no nombres para mostrar). |
| QA-13 | leve (ya en `main`) | `POST /api/materias/quimica/parciales {"parciales":[{"nombre":"P1","hasta":"zzz"}]}` con un `hasta` que no es ninguna clase. | 422. | 200: se guarda un corte que apunta a una clase inexistente. | `core/application/materias.py` (`guardar_parciales`). |
| QA-14 | leve (documentación) | Leer `CHANGELOG.md`, «Cambiado». | — | La viñeta «La tutoría en curso se conserva al cambiar de pantalla…» tiene un paréntesis de cierre suelto («por pestaña y por cuenta)») y aún dice que la tutoría «se guarda en el navegador». Ahora se guarda también en el servidor (viñeta nueva, más arriba). | `CHANGELOG.md:64-67`. |

## Lo que probé y funcionó

### 1. Cuestionario y repaso por asignatura y cantidad

Con el servidor real y la IA simulada:

- `GET /api/quiz/generar` sin filtro: 200.
- Con `materia` escrita con tildes de más (`Árquitectura de Sóftware`), en mayúsculas con guiones
  bajos (`REDES_Y_COMUNICACIONES`), con espacios de sobra, o como slug (`redes-y-comunicaciones`):
  200. En el prompt solo aparecen los temas completados de esa asignatura (lo comprobé leyendo el
  prompt en `FakeLLM.llamadas_json`).
- `materia` hecha solo de espacios: se toma como «todas» (200).
- `!!!`, `日本語` y `../redes`: 422 con mensaje legible.
- Materia de 80 caracteres: llega al servicio (400 «No encuentro la asignatura»). Con 81: 422 de
  validación.
- `cantidad` 0, 11 o `x`: 422. Las cantidades 1, 5 y 10 llegan al prompt («exactamente N»).
- Asignatura sin clases completadas (`Programacion Web`): 400 con un mensaje claro.
- Repaso:
  - `resumen?materia=…` cuenta solo las tarjetas de esa asignatura, sin distinguir mayúsculas.
  - `pendientes?materia=  redes-y-comunicaciones ` devuelve las 3 vencidas.
  - Otra asignatura: 404 con su nombre en el mensaje.
  - `!!!` y 81 caracteres: 422.
- CLI:
  - `ml quiz --cantidad 11` y `--cantidad 0`: error de Typer.
  - `--materia "!!!"`, `Química` y `"Programacion Web"`: mensaje de error y salida limpia.
  - `ml quiz -m 'redes y comunicaciones' -n 2` en una pseudoterminal: 2 preguntas, corrección y
    puntuación final.

### 2. Tutoría que sobrevive a un reinicio

Servidor real con la IA simulada. Probé sin login y con `ML_REQUIERE_ACCESO=1`, usando una
contraseña de 23 caracteres.

- `iniciar` → paso 0 en *streaming* → duda: 3 consultas a la IA. Se escribe
  `tutoria/sesiones/<id>.json`; con login, bajo `cuentas/<id>/`.
- Detuve el proceso y arranqué uno nuevo:
  - El paso 0 se reenvía sin consultar a la IA (0 peticiones al servidor falso).
  - El paso 1 consulta una vez.
  - El paso 5: 404 «Paso inexistente».
  - Duda sobre el paso 9: 404.
  - La duda lleva el historial anterior.
  - `finalizar`: 200 y escribe la nota en la bóveda temporal.
  - Un segundo `finalizar`: 404. El documento de la sesión se borra.
- Con login, tras el reinicio, otra cuenta creada por el administrador recibe 404 en paso, duda y
  finalizar, sin gastar IA. Sin sesión, la respuesta es 401.

### 3. Códigos HTTP frente a `main`

57 peticiones con login, idénticas en las dos versiones; el código de estado coincide en todas.
Las únicas diferencias de texto son ids aleatorios y «Espera 14 min» en `main` frente a «Espera
15 min» en la rama, que redondea hacia arriba. Cubren:

- **Materias:** vacía, símbolos y 81 caracteres → 422; duplicada → 409; renombrar inexistente
  → 404, inválido → 422, duplicado → 409; borrar inexistente → 404.
- **Clases y parciales:** clase en materia inexistente → 404; editar clase inexistente, sin
  cronograma o en materia inexistente → 404; borrar o cambiar estado de una clase inexistente
  → 404; parciales de materia inexistente → 404.
- **Quiz y repaso:** quiz sin completadas → 400; evaluar con un id malo → 404; repaso vacío →
  404; tarjeta inexistente → 404.
- **Guías:** obtener, PDF, borrar, generar clase y deshacer → 404; crear sin temas → 422.
- **Tutoría:** sesión inexistente → 404; materia inválida → 422.
- **Usuarios y contraseña:** usuario inválido → 422, duplicado → 409, inexistente → 404;
  contraseña corta → 422; contraseña actual mala → 401; `POST /api/config` con login → 403.
- **Registro:** código malo → 403, duplicado → 409, inválido → 422.
- **Inicio de sesión:** 5 fallos → 429 con `Retry-After: 899`.

### 4. Espera progresiva

Con la cuenta atacada (20 fallos desde 20 IP), un origen nuevo que falla recibe:

| Intento | Respuesta | `Retry-After` | Mensaje |
|---|---|---|---|
| 1 | 401 | — | — |
| 2 | 429 | 2 | «Espera 2 s.» |
| 3 (pasada la espera) | 401 | — | — |
| 4 | 429 | 4 | «Espera 4 s.» |
| 6 | 429 | 8 | «Espera 8 s.» |
| 8 | 429 | 16 | «Espera 16 s.» |

Los minutos se redondean hacia arriba: 899 s → «15 min». La dueña entra desde otra IP sin
esperar.

### 5. `ml up --carpeta`, claves hostiles y respaldos

- `ml up --carpeta <material>/web1`, eligiendo Web: analiza el proyecto y añade el análisis a
  `plugins/web_memoria.json`.
- `--carpeta /etc` y `--carpeta <material>/../data`: rechazadas.
- Claves hostiles por la API: `..`, `../../config`, `a\b`, `C:x`, `x%00y`, `/etc/passwd` y
  `....` en cronograma, clases, parciales, alta de clase, borrados, guías, tarjetas y tutoría,
  con y sin login. Los códigos son idénticos a los de `main`, sin ningún 500 y sin acceso fuera
  de la carpeta de datos.
- JSON corrupto: se guarda la copia `.bak` en `respaldos/` (por cuenta con login), el
  documento se reescribe válido y queda un aviso en el registro.

### 6. Vistas partidas

- `npx vitest run`: 151 tests en verde, incluidos los nuevos de `MaterialView`, `SilabosView` y
  `QuizView`.
- `MaterialView` y `SilabosView` hacen las mismas llamadas `api.*`, con el mismo número de
  apariciones de cada una. Los avisos `toast.*` (18 y 37) y las etiquetas accesibles son los
  mismos.
- Los `useEffect` de los hooks nuevos cancelan las respuestas tardías.
- No vi regresiones obvias leyendo el código.

### 7. Proveedor de IA

| `ML_PROVEEDOR_IA` | `/api/config` | Tutoría |
|---|---|---|
| vacío o `gemini` | `ia_configurada: false`, `proveedor_ia: "gemini"` | 503 con el aviso de Gemini |
| ` OpenAI ` (espacios y mayúsculas) | se acepta: `proveedor_ia: "openai"`, `ia_configurada: false` sin clave ni URL | 503 con el aviso de OpenAI |
| `openai` con `OPENAI_BASE_URL` local | `ia_configurada: true` | tutoría, cuestionario y duda funcionan contra el servidor falso, *streaming* SSE incluido |

El caso de un valor inválido es QA-03.

## Lo que no verifiqué

- **PostgreSQL:** no hay un servidor utilizable en el contenedor, y los 5 tests de PostgreSQL
  salen como omitidos. No probé la instantánea atómica, ni la tutoría persistida, ni los `.bak`
  sobre PostgreSQL.
- **Navegador:** no probé el comportamiento real de las vistas en un navegador (desplegable de
  Repaso, retomar la tutoría en `sessionStorage`, móvil y tema oscuro).
- **Reinicio en plena generación:** no probé reiniciar mientras se genera un paso. Por el código,
  ese paso se vuelve a pedir a la IA, porque solo se guarda al terminar.
- **IA real:** el adaptador OpenAI no se probó contra ningún proveedor real, como se pidió.
- **Imagen Docker sin root:** fuera del alcance de esta revisión de QA.
