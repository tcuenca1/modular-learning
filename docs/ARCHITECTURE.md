# 🏛️ Arquitectura Hexagonal y Diseño del Sistema — Modular Learning

`modular-learning` es una plataforma académica para organizar asignaturas y cronogramas, ingestar material de estudio hacia [Obsidian](https://obsidian.md/), estudiar mediante tutoría guiada con IA o cuadernos offline en PDF A5 y programar repasos espaciados (SM-2).

El sistema está estructurado bajo **Arquitectura Hexagonal (Puertos y Adaptadores)** e **Inversión de Control (IoC)**, garantizando que el núcleo de negocio (`modular_learning.core`) sea independiente de marcos de trabajo web, herramientas de línea de comandos, sistemas de archivos y proveedores externos.

---

## 📐 Diagrama de Arquitectura y Dependencias

```mermaid
graph TD
    subgraph Adaptadores_Entrada ["Adaptadores de Entrada (Driving / Primary Adapters)"]
        CLI["CLI Typer / Rich / Questionary / Halo<br/>(modular_learning.apps.cli)"]
        WebAPI["FastAPI REST & SSE Server<br/>(modular_learning.apps.api)"]
        FrontendSPA["React 19 + Tailwind v4 SPA<br/>(frontend/)"]
        FrontendSPA -->|HTTP / SSE| WebAPI
    end

    subgraph Bootstrap ["Composición e Inyección de Dependencias"]
        Container["Container (Composition Root)<br/>(modular_learning.bootstrap)"]
    end

    subgraph Core_Aplicacion ["Núcleo de Aplicación (modular_learning.core.application)"]
        MateriasSvc["MateriasService"]
        SilaboSvc["SilaboService"]
        IngestaSvc["IngestaService"]
        ProyectosSvc["ProyectosService"]
        TutoriaSvc["TutoriaService"]
        GuiaOfflineSvc["GuiaOfflineService"]
        EvaluacionSvc["EvaluacionService"]
        RepasoSvc["RepasoService"]
        PluginsSvc["PluginsService"]
        ConfigSvc["ConfiguracionService"]
        TelemetriaSvc["TelemetriaService"]
        AutenticacionSvc["AutenticacionService"]
    end

    subgraph Core_Dominio ["Núcleo de Dominio y Puertos (core.domain & core.ports)"]
        DomainEntities["Modelos y Algoritmos de Dominio<br/>(materias, cronograma, alineador_curricular,<br/>proyectos, repaso_espaciado, guia_offline,<br/>usuarios, rutas, errores, tipos)"]
        Ports["Puertos Abstractos (Protocols / ABC)<br/>LLMPort, MateriaRepo, CronogramaRepo, RegistroMaterialesRepo,<br/>BovedaNotasPort, LectorDocumentosPort, ConversorPdfPort,<br/>GuiasRepo, ExportadorPdfPort, TarjetasRepo, HistorialRepo,<br/>ProyectosRepo, InspectorProyectosPort, PluginPracticoBase, PluginConfigRepoPort, AjustesPort,<br/>UsuariosRepo, HasheadorContrasenaPort"]
    end

    subgraph Adaptadores_Salida ["Adaptadores de Salida (modular_learning.infrastructure)"]
        GeminiAdapter["LLMConCuota → LLM_GeminiAdapter o LLMOpenAICompatible<br/>(infrastructure/llm/: cuota, gestor_llm, gemini_adapter, openai_compatible)"]
        Almacen["AlmacenDocumentos (AlmacenArchivos / AlmacenPostgres)<br/>+ Repositorios JSON (infrastructure/persistence/)"]
        ObsidianVault["BovedaObsidianAdapter<br/>(infrastructure/obsidian/boveda_obsidian.py)"]
        DocReader["LectorDocumentosLocal & ConversorLibreOffice<br/>(infrastructure/documents/)"]
        PdfExporter["ExportadorPdfPyMuPDF<br/>(infrastructure/pdf/exportador_pdf.py)"]
        ProjInspector["InspectorProyectosLocal<br/>(infrastructure/proyectos/inspector_local.py)"]
        PluginsHw["CiscoPlugin, NodeRedPlugin, WebPlugin<br/>(infrastructure/plugins/)"]
    end

    CLI -->|consume| Container
    WebAPI -->|consume| Container
    Container -->|instancia e inyecta| Core_Aplicacion
    Container -->|ensambla| Adaptadores_Salida

    Core_Aplicacion --> DomainEntities
    Core_Aplicacion --> Ports

    Adaptadores_Salida -.->|implementa| Ports
```

---

## 🧩 Capas del Sistema

### 1. Dominio (`modular_learning.core.domain`)
Contiene las entidades, estructuras de valor y algoritmos puros de negocio (sin acceso a disco, red ni librerías externas):
- **`materias.py`**: Entidad `Materia(slug, nombre)` y funciones de normalización idempotente (`slug_materia`, `buscar_materia`).
- **`cronograma.py`**: Generación y validación de identificadores únicos de clase (`nuevo_id_clase`, `asegurar_ids_clases`, `asignar_ids`, `buscar_clase_por_id`).
- **`alineador_curricular.py`**: Algoritmo de vinculación entre un documento ingestado y la sesión correspondiente del cronograma (`asignar_material_a_clase`), o su registro como material transversal.
- **`proyectos.py`**: Entidades `Proyecto` y `FaseProyecto` para el seguimiento de entregas prácticas por asignatura.
- **`repaso_espaciado.py`**: Entidades `TarjetaRepaso` y `EntradaHistorial`, e implementación de la variante del algoritmo **SM-2** (`programar_repaso`, `calcular_resumen`).
- **`guia_offline.py`**: Entidades `GuiaOffline` y `ClaseEnGuia` para cuadernos de estudio desconectados y su confirmación posterior.
- **`usuarios.py`**: Entidad `Usuario` (cuenta con contraseña y sesiones registradas), validación de correo, nombre y contraseña, firma y lectura de tokens de sesión y `LimitadorIntentos` (fallos por clave en una ventana, con espera progresiva).
- **`rutas.py`**: Reglas puras sobre rutas (`esta_dentro`) para que una carpeta recibida del cliente no salga de la carpeta de material.
- **`errores.py`**: Familias de errores previstos (`DatoInvalido`, `NoEncontrado`, `Conflicto`, `NoPermitido`, `DemasiadasSolicitudes`). Las excepciones de materias y usuarios heredan de ellas y la API las traduce sola a 422/404/409/403/429. `CredencialesInvalidas` no hereda de ninguna a propósito: es un 401 que el router de acceso anota en la actividad.
- **`tipos.py`**: `TypedDict` de `Clase`, `Cronograma`, `Parcial` y `Pregunta`, usados en las firmas de puertos y servicios. Describen los diccionarios guardados sin cambiarlos.
- **`json_llm.py`**: Utilidades puras para interpretar el JSON devuelto por un LLM (`parsear_json_tolerante`, que usan los dos adaptadores de IA).
- **Prompts (`modular_learning.core.prompts`)**: Plantillas Markdown cargadas con `importlib.resources` (`cargar_prompt`) para extracción de sílabos, ingesta, tutoría, guías offline y cuestionarios.

### 2. Puertos (`modular_learning.core.ports`)
Contratos (`typing.Protocol` y clases base abstractas) que definen cómo se comunica el núcleo con el exterior:
- **`llm.py` (`LLMPort`, `LLMAdapterBase`, `MensajeHistorial`)**: Generación de texto, análisis multimodal con archivo adjunto, respuestas en *streaming* y parseo resiliente de JSON. `MensajeHistorial` describe cada mensaje del contexto que se reenvía al modelo (`role` «user» o «model» y `parts`).
- **`tutoria.py` (`SesionesTutoriaRepo`)**: Guarda las tutorías en curso de la cuenta (su forma serializable y la hora de última actividad) para retomarlas tras un reinicio.
- **`repositorios.py`**: `MateriaRepo`, `CronogramaRepo` y `RegistroMaterialesRepo`.
- **`boveda.py` (`BovedaNotasPort`)**: Escritura, lectura, listado y borrado de notas Markdown e índices (`MOC`) en la bóveda de Obsidian.
- **`documentos.py` (`LectorDocumentosPort`)**: Extracción de texto y metadatos desde archivos locales y exploración de directorios sin usar `os` en el núcleo.
- **`conversor_pdf.py` (`ConversorPdfPort`)**: Conversión de documentos ofimáticos (`.pptx`) a un PDF temporal para lectura visual multimodal.
- **`guias.py` (`GuiasRepo`, `ExportadorPdfPort`)**: Persistencia de guías offline y maquetación de cuadernos en PDF A5.
- **`repaso.py` (`TarjetasRepo`, `HistorialRepo`)**: Almacenamiento de tarjetas SM-2 e historial de evaluaciones.
- **`proyectos.py` (`ProyectosRepo`, `InspectorProyectosPort`)**: Persistencia del catálogo de proyectos e inspección del árbol de archivos de un proyecto práctico.
- **`plugin_practico.py` (`PluginPracticoBase`, `PluginConfigRepoPort`)**: Contrato para plugins prácticos y su configuración de rutas y asignaturas vinculadas.
- **`config.py` (`AjustesPort`)**: Lectura y escritura de ajustes de rutas y claves de configuración.
- **`usuarios.py` (`UsuariosRepo`, `HasheadorContrasenaPort`)**: Persistencia de cuentas y cálculo/verificación del hash de contraseñas.

### 3. Aplicación (`modular_learning.core.application`)
Doce servicios de casos de uso que orquestan el dominio y los puertos mediante inyección de dependencias:
- **`MateriasService` (`materias.py`)**: Alta, renombrado (con preservación del `slug`) y eliminación de asignaturas junto con sus cronogramas, proyectos y registro de materiales asociados.
- **`SilaboService` (`silabo.py`)**: Extracción asistida por IA de sesiones desde sílabos `.pdf` o `.docx` y guardado del cronograma.
- **`IngestaService` (`ingesta.py`)**: Clasificación e ingesta de materiales (`.pdf`, `.docx`, `.pptx`, `.txt`, `.md`), generación de apuntes en Obsidian, alineación con el cronograma y limpieza consistente de materiales y referencias en cronogramas. Cómo se envía cada tipo de documento a la IA (PDF, `.docx` con imágenes, `.pptx`, texto) está en `contenido_documento.py`.
- **`ProyectosService` (`proyectos.py`)**: Extracción de guías de proyectos prácticos, seguimiento de cambios por huella, inspección de entregas de código, generación de notas del proyecto en Obsidian y eliminación sincronizada con el registro de materiales.
- **`TutoriaService` (`tutoria.py`)**: Generación del mapa de ruta de estudio, explicación paso a paso en *streaming*, resolución de dudas con contexto curricular/práctico y cierre de clase con resumen en Obsidian y tarjetas iniciales de repaso.
- **`GuiaOfflineService` (`guias.py`)**: Generación de cuadernos de estudio offline por clase o lote de clases, exportación a PDF A5 y confirmación posterior de clases entendidas o con dudas.
- **`EvaluacionService` (`evaluacion.py`)**: Generación de cuestionarios de recuerdo activo (opción múltiple y preguntas abiertas), calificación de respuestas abiertas con IA y registro del intento en el sistema de repaso espaciado.
- **`RepasoService` (`repaso.py`)**: Creación de tarjetas al completar sesiones, programación SM-2 tras cada intento y consulta de tarjetas vencidas, puntos débiles e historial.
- **`PluginsService` (`plugins.py`)**: Configuración de rutas y asignaturas vinculadas de cada plugin práctico y generación/lectura de su memoria técnica (`*_context.md`).
- **`ConfiguracionService` (`configuracion.py`)**: Consulta y persistencia de los ajustes de carpetas (`carpeta_material` y `ruta_obsidian`).
- **`AutenticacionService` (`autenticacion.py`)**: Cuentas (alta por el administrador o registro propio con código, tope `ML_MAX_CUENTAS`), inicio de sesión con frenos antes del hash (15/min por origen, mirado antes que el global de 60/min, 5 por origen+cuenta, 20 por origen; con 20 fallos en una cuenta, un intento cada 45 s para orígenes desconocidos, entrada libre desde los orígenes donde la cuenta ya entró y espera progresiva por origen), sesiones registradas en la cuenta que se pueden cerrar una a una, cambio y restablecimiento de contraseña y sincronización del administrador con `ML_USUARIO`/`ML_CONTRASENA`. Solo existe con `ML_REQUIERE_ACCESO`.
- **`TelemetriaService` (`telemetria.py`)**: Cálculo de estadísticas de avance por asignatura (clases completadas frente al total), porcentaje global del semestre y estado de plugins con memoria activa.

### 4. Infraestructura (`modular_learning.infrastructure`)
Implementaciones concretas de los puertos secundarios:
- **`infrastructure/persistence/almacen.py` (`AlmacenDocumentos`)**: Abstracción de almacenamiento clave-valor de documentos de texto:
  - `AlmacenArchivos`: lee y escribe de forma atómica bajo `data/` (o `ML_DATA_DIR`).
  - `AlmacenPostgres`: lee y escribe en la tabla `documentos (clave TEXT PRIMARY KEY, contenido TEXT, actualizado TIMESTAMPTZ)` de PostgreSQL cuando está definida la variable `DATABASE_URL`. Sirve las lecturas de una instantánea en memoria (caduca a los `ML_CACHE_SEGUNDOS`, 30); cada escritura la reemplaza entera, así que otro hilo que esté listando no ve un diccionario a medio cambiar.
  - `AlmacenPorCuenta`: con login, antepone `cuentas/<id>/` a cada clave (cada cuenta ve solo lo suyo). `almacen_por_defecto()` lo elige según la cuenta de la petición.
  - `validar_clave`: todas las variantes rechazan claves con `..`, segmentos vacíos, rutas absolutas o `\`.
  - `DocumentoJson` / `escribir_json`: leer y escribir JSON con `bloqueo()` para ciclos leer-modificar-escribir; si lo guardado no es JSON válido, se copia a `respaldos/<clave>.<fecha>-<huella>.bak` (al leerlo o antes de sobrescribirlo, una vez por contenido). `infrastructure/persistence/respaldos.py` convierte esas copias en avisos para la web (`GET /api/config/avisos-datos`).
- **`infrastructure/persistence/`, un archivo por repositorio**:
  - `json_materias.py`: `JsonMateriaRepo` (`data/config/materias.json`).
  - `json_cronogramas.py`: `JsonCronogramaRepo` (`data/schedules/<slug>_cronograma.json`).
  - `json_materiales.py`: `JsonRegistroMaterialesRepo` (`data/config/registro_materiales.json`).
  - `json_plugins.py`: `JsonPluginConfigRepo` (`data/config/plugins_config.json`).
  - `json_proyectos.py`: `JsonProyectosRepo` (`data/config/proyectos.json`).
- **`infrastructure/persistence/json_ajustes.py` (`JsonAjustesRepo`)**: Persistencia en `data/config/ajustes.json` y actualización en memoria de `settings`.
- **`infrastructure/persistence/json_repaso.py`**: `JsonTarjetasRepo` (`data/repaso/tarjetas.json`) y `JsonHistorialRepo` (`data/repaso/historial.json`).
- **`infrastructure/persistence/json_guias.py` (`JsonGuiasRepo`)**: Persistencia de cuadernos en `data/guias/guias.json`.
- **`infrastructure/persistence/json_tutoria.py` (`JsonSesionesTutoriaRepo`)**: Un documento por tutoría en curso en `tutoria/sesiones/<id>.json` del almacén de la cuenta.
- **`infrastructure/persistence/json_usuarios.py`**: Repositorio de cuentas (`usuarios/usuarios.json` del almacén global, nunca dentro de una cuenta).
- **`infrastructure/persistence/actividad.py` (`RegistroActividad`)**: Registro diario para el administrador (`actividad/<fecha>.json`, 30 días): accesos con IP y navegador, acciones por cuenta y número de visitas sin sesión.
- **`infrastructure/persistence/semilla.py` (`sembrar_cuenta`)**: Carga los datos de ejemplo en una cuenta nueva (`ML_SEMBRAR_EJEMPLOS`).
- **`infrastructure/llm/gestor_llm.py` (`obtener_llm`, `EstadoIA`)**: Elige el proveedor según `ML_PROVEEDOR_IA`: `gemini` (por defecto) u `openai`. `EstadoIA` resume para Ajustes si la IA está configurada, cuál es y la cuota de hoy, con el mismo contador que `LLMConCuota`.
- **`infrastructure/llm/gemini_adapter.py` (`LLM_GeminiAdapter`)**: Adaptador para Google Gemini (`google-genai`, modelo por defecto `gemini-3.5-flash-lite`) con reintentos ante fallos pasajeros y límites de tasa, y modelo de respaldo (`GEMINI_MODELO_RESPALDO`).
- **`infrastructure/llm/openai_compatible.py` (`LLMOpenAICompatible`)**: Adaptador para cualquier API compatible con `POST /chat/completions` de OpenAI (OpenAI, Groq, OpenRouter, DeepSeek, Ollama, LM Studio) con la misma política de reintentos y respaldo. Usa `urllib`; las imágenes van como `image_url` y los PDF como texto.
- **`infrastructure/llm/cuota.py` (`LLMConCuota`, `ContadorUsoIA`)**: Envoltorio de cualquier adaptador que cuenta las consultas de cada cuenta y lanza `CuotaIAAgotada` (429) al pasar `ML_CUOTA_IA_DIARIA` (100 por defecto).
- **`infrastructure/obsidian/boveda_obsidian.py` (`BovedaObsidianAdapter`)**: Creación de apuntes Markdown con frontmatter YAML y actualización de índices `MOC - <Materia>.md`.
- **`infrastructure/documents/lector_documentos.py` (`LectorDocumentosLocal`)**: Extracción de texto desde `.pdf` (`pypdf`), `.docx` (`python-docx`), `.pptx` (`python-pptx`) y archivos de texto plano, además de utilidades de sistema de archivos para los servicios.
- **`infrastructure/documents/conversor_libreoffice.py` (`ConversorLibreOffice`)**: Conversión headless de `.pptx` a PDF temporal invocando `soffice --headless --convert-to pdf` (buscando en `ML_SOFFICE`, `PATH` y rutas estándar del sistema operativo).
- **`infrastructure/pdf/exportador_pdf.py` (`ExportadorPdfPyMuPDF`)**: Renderizado de Markdown a cuadernos PDF A5 mediante `markdown-it-py` y `fitz.Story` (PyMuPDF).
- **`infrastructure/proyectos/inspector_local.py` (`InspectorProyectosLocal`)**: Recorrido de directorios y lectura de código fuente de entregas prácticas (excluyendo `node_modules`, `.git`, `venv`, etc.).
- **`infrastructure/plugins/`**: Adaptadores de contexto práctico `CiscoPlugin` (`cisco.py`, con la lectura de configuraciones IOS en `cisco_ios.py`), `NodeRedPlugin` (`nodered.py`) y `WebPlugin` (`web.py`, con el análisis del proyecto en `web_analisis.py`). Ningún módulo del backend pasa de 500 líneas (`tests/unit/test_tamano_archivos.py`).

### 5. Adaptadores de Entrada (`modular_learning.apps` y `frontend/`)
- **`apps/cli/` (Interfaz de consola `ml`)**:
  - Construida con `Typer`, `Rich`, `Questionary` y `Halo` (`apps/cli/main.py`).
  - Subcomandos: `ml init`, `ml es`, `ml im`, `ml quiz`, `ml stats` y `ml up` (con `--carpeta` para analizar otra carpeta).
- **`apps/api/` (Servidor Web `ml-web`)**:
  - Aplicación FastAPI (`apps/api/main.py`) con 12 routers en `apps/api/routers/` (`auth`, `config`, `materias`, `silabo`, `material`, `proyectos`, `tutoria`, `guias`, `quiz`, `repaso`, `plugins`, `stats`), endpoint de healthcheck `GET /api/salud` y servicio de archivos estáticos de la SPA desde `backend/src/modular_learning/apps/api/static/`.
  - `autenticacion.py`: middleware que, con `ML_REQUIERE_ACCESO`, exige una sesión válida en `/api/` y fija la cuenta de la petición (`en_cuenta`), de la que dependen el almacén y la cuota de IA.
  - `seguridad.py`: hosts permitidos, mismo origen para `/api/`, tope de cuerpo, cabeceras (CSP, HSTS en la nube), `sin_rutas_del_servidor` y `en_nube()`, el único sitio que lee `ML_EN_NUBE`.
  - `errores.py`: manejador central de los errores del dominio (`registrar_manejadores`), `error_cliente`/`error_interno` y `sin_rutas`, que tapa rutas absolutas (Windows, UNC y POSIX) enteras aunque tengan espacios y conserva el resto del mensaje.
  - `actividad.py`: middleware `RegistroUso` que anota en `RegistroActividad` las acciones de `ACCIONES` y las visitas sin sesión.
  - `generacion.py` (`RegistroGeneraciones`): la explicación de un paso de tutoría se genera en un hilo propio, trozo a trozo; si el navegador se va, termina igual y al volver se reenvía sin otra consulta a la IA.
  - `session_store.py` (`SessionStore`): tutorías y cuestionarios en curso por cuenta. Las tutorías se guardan además con el puerto `SesionesTutoriaRepo` que da el contenedor (`tutoria/sesiones/<id>.json` del almacén de la cuenta), así que sobreviven a un reinicio (caducan a los 7 días sin actividad). El documento lleva versión (`SesionTutoria.a_dict`, hoy la 2): cada paso explicado apunta a su respuesta en el historial, sin guardar el texto dos veces, y las sesiones de la versión 1 se convierten al leerlas.
  - `tiempos.py`: cabecera `Server-Timing` y aviso de peticiones lentas (`ML_UMBRAL_LENTA_MS`).
- **`frontend/` (SPA en React 19 + TypeScript + Tailwind CSS v4 + Vite)**:
  - **Menú lateral de 5 entradas (`frontend/src/components/layout/Sidebar.tsx` y `frontend/src/App.tsx`)**:
    1. **Hoy** (`/` → `HoyView.tsx`): portada diaria con la clase de hoy o próxima, guías pendientes de confirmar, tarjetas de repaso vencidas, aviso de material sin convertir (en modo local/híbrido) y progreso por asignatura con resumen desplegable («Ver progreso completo»).
    2. **Estudiar** (`/estudiar` → `EstudiarView.tsx`): contenedor con tres pestañas:
       - **Tutoría** (`?tab=tutoria`, por defecto → `TutoriaView.tsx`).
       - **Repaso** (`?tab=repaso` → `QuizView.tsx`).
       - **Guía** (`?tab=guia` → `GuiaView.tsx`).
    3. **Calendario** (`/calendario` → `CalendarioView.tsx`): cuadrícula mensual con navegación entre meses y panel de detalle del día seleccionado.
    4. **Asignaturas** (`/asignaturas` → `AsignaturasView.tsx`): selector único de asignatura con alta/renombrado y tres pestañas:
       - **Clases** (por defecto → `SilabosView.tsx` embebido: cronograma, subida de sílabo, cortes de parcial y «Zona peligrosa» para vaciar clases o eliminar la asignatura).
       - **Material** (`?tab=material` → `MaterialView.tsx` en modo `materiales`: materiales convertidos en notas, subida de archivo suelto, escaneo de carpetas locales y «Zona peligrosa» para vaciar materiales y proyectos).
       - **Proyectos** (`?tab=proyectos` → `MaterialView.tsx` en modo `proyectos`: detección e ingesta de proyectos de asignatura y fichas registradas).
    5. **Ajustes** (`/ajustes` → `AjustesView.tsx`): contenedor con dos pestañas:
       - **Carpetas y clave** (`?tab=config`, por defecto → `ConfigView.tsx`).
       - **Plugins** (`?tab=plugins` → `PluginsView.tsx`).
  - **Vistas partidas en paneles y hooks**: `MaterialView.tsx` compone `views/material/` (`PanelCarpetas`, `PanelMateriales`, `PanelProyectos`, `ZonaPeligrosa` y los hooks `useProyectos`, `useSincronizacion`, `useMaterialesRegistrados`, `useEscaneo`, `useVaciado`) y `SilabosView.tsx` compone `views/silabos/` (`PanelAsignaturas`, `TarjetaAsignatura`, `PanelSubirSilabo` y los hooks `useCatalogoAsignaturas`, `useCronogramaAsignatura` y `useSubidaSilabo`, que reúne `useSilabos`). Cada panel recibe solo el grupo de estado que usa (`catalogo.renombre`, `cronograma.parciales`, `subida.revision`…) o acciones con nombre (`alAnadirClase`, `alSubirSilabo`), no los setters de otro hook.
  - **Vistas adicionales para guías offline** (`frontend/src/views/`):
    - `RevisionGuiaView.tsx` (`/guia/:id/revision`): confirmación de clases entendidas o con dudas al regresar del estudio desconectado.
    - `GuiaImprimirView.tsx` (`/guia/:id/imprimir`): vista limpia sin barra lateral para imprimir o guardar el cuaderno en PDF A5.
  - **Rutas anteriores con redirección (`RedirigirConQuery` en `frontend/src/App.tsx`)**: `/tutoria`, `/repaso`, `/quiz`, `/guia`, `/progreso`, `/plugins`, `/config`, `/silabos` y `/material` redirigen a su ubicación en el menú de 5 entradas conservando los parámetros de búsqueda (`?materia=...`, etc.).

### 6. Contenedor de Inversión de Control (`modular_learning.bootstrap`)
La función `build_container(settings: Any | None = None) -> Container` en `backend/src/modular_learning/bootstrap.py` es el único **Composition Root** del sistema:
- Instancia todos los adaptadores de infraestructura y plugins.
- Inyecta las dependencias en los 12 servicios de aplicación (`AutenticacionService` solo con login). También crea siempre `RegistroActividad` (un adaptador, no un servicio), que solo anota algo cuando hay cuentas.
- Envuelve el LLM elegido por `obtener_llm()` en `LLMConCuota` y da `EstadoIA` con el mismo contador de consultas (los routers no leen el entorno para eso).
- El `.env` lo lee `settings.cargar_entorno()`, que llaman los puntos de entrada (`ml-web` al importar `apps/api/main.py`, `ml` en su *callback* y `scripts/evaluar_ia.py`); importar un adaptador ya no lo carga. Los tests no lo leen nunca (`tests/conftest.py`).
- Es consumido tanto por la CLI (`get_container()`) como por la API FastAPI (`Depends(get_container)` en `apps/api/dependencies.py`), permitiendo sustituir cualquier dependencia en las pruebas mediante `fake_adapters.py` o `create_app(container=...)`.

---

## 👥 Cuentas, cuota y estado del proceso

- **Sin login** (`ML_REQUIERE_ACCESO` vacío): no hay cuentas; todo se guarda en `data/` y `ml-web` solo escucha en `127.0.0.1` (`comprobar_arranque` se niega a otra dirección salvo `ML_ACEPTO_SIN_LOGIN=1`).
- **Con login**: `AutenticacionService` + middleware `Autenticacion`. Cada petición corre con su cuenta activa (`ContextVar`), y `almacen_por_defecto()` devuelve un `AlmacenPorCuenta`. Las cuentas viven en el almacén global.
- **Cuota de IA**: `LLMConCuota` cuenta las consultas de la cuenta activa del día; los hilos de generación heredan la cuenta con `contextvars.copy_context()`.
- **Actividad**: `RegistroUso` anota accesos y acciones; el administrador lo ve en Usuarios › Actividad.
- **Un solo proceso**: tutorías y cuestionarios en memoria (las tutorías también en el almacén), generaciones en segundo plano, limitadores de intentos y la instantánea de PostgreSQL viven en la memoria del proceso. Con varios procesos o réplicas habría que moverlos a un almacén compartido.

---

## 🔒 Control de Fronteras Arquitectónicas (`import-linter`)

El aislamiento entre capas se verifica automáticamente con `import-linter` según los tres contratos definidos en `backend/pyproject.toml`:

| Contrato | Módulo origen | Módulos prohibidos |
| :--- | :--- | :--- |
| **Core es agnóstico** | `modular_learning.core` | `modular_learning.infrastructure`, `modular_learning.apps`, `modular_learning.settings`, `modular_learning.bootstrap`, `typer`, `rich`, `questionary`, `halo`, `fastapi`, `google`, `pypdf`, `docx`, `pptx`, `dotenv` |
| **El dominio no depende de los casos de uso** | `modular_learning.core.domain` | `modular_learning.core.application` |
| **Infraestructura solo depende de los puertos del core** (y del dominio) | `modular_learning.infrastructure` | `modular_learning.apps`, `modular_learning.bootstrap`, `modular_learning.core.application` |

Además, un test de arquitectura en la suite unitaria verifica que ningún módulo de `core/` realice llamadas directas de entrada/salida (`open`, `os.walk`, `os.listdir`, `os.remove`, `os.stat`, `os.path.isdir/isfile/exists`, `print`).

---

## 📦 Grupos de Instalación (`backend/pyproject.toml`)

Desde la raíz del repositorio:

| Comando | Descripción |
| :--- | :--- |
| `pip install -e "./backend[cli]"` | Consola interactiva (`typer`, `rich`, `questionary`, `halo`). |
| `pip install -e "./backend[web]"` | Servidor web FastAPI (`fastapi`, `uvicorn[standard]`, `python-multipart`). |
| `pip install -e "./backend[nube]"` | Soporte de persistencia en PostgreSQL (`psycopg[binary,pool]`). |
| `pip install -e "./backend[dev]"` | Herramientas de prueba y calidad (`pytest`, `pytest-mock`, `httpx`, `ruff`, `import-linter`, `pre-commit`). |
| `pip install -e "./backend[all]"` | Instala todos los grupos anteriores (`cli`, `web`, `nube`, `dev`). |
