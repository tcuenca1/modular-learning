# Ronda 3 de revisión: resumen y estado

Tres agentes revisaron la rama `pendientes-noche` el 21-11-2026, **sin navegador y sin IA real**
(FakeLLM, servidores simulados en `127.0.0.1` y la API con `TestClient` o arrancada en local):

| Informe | Graves | Medios | Leves |
|---|---|---|---|
| [QA](qa.md) | 0 | 4 | 10 |
| [Auditoría técnica](auditoria_tecnica.md) | 0 | 6 | 7 |
| [Arquitectura](arquitectura.md) | 1 | 8 | 7 |

Algunos hallazgos coinciden: QA-04 = AT-01, QA-10 = AT-05, AR-05/AR-06 ≈ AT-13.

## Corregidos en la misma rama (cada uno con su test)

Los commits son de las ramas de trabajo (`pendientes-noche` y la siguiente). Si un PR se
fusiona combinando sus commits en uno, búscalos en esa rama o en la página del PR.

| Hallazgo | Qué era | Commit |
|---|---|---|
| AR-01 (grave) | La documentación daba por hecho un test que impide la E/S en `core/`; no existía | `ba2fe3c` |
| AR-02 | El adaptador OpenAI importaba el de Gemini para parsear JSON | `779fe34` |
| AR-07 | Material y Proyectos no filtraban bien asignaturas de varias palabras (venía de `main`) | `43aef40` |
| AR-08 | `/api/repaso/historial?materia=!!!` devolvía todo | `255efa3` |
| AT-01 / QA-04 | La espera progresiva dejaba probar ~40 veces más contraseñas por hora que `main` | `d75fea9` |
| AT-03 | El adaptador OpenAI seguía redirecciones y reenviaba la clave | `3162e3d` |
| AT-04 | `sin_rutas` dejaba ver carpetas de Windows con varios espacios (regresión) | `2cf65c1` |
| AT-05 / QA-10 | Las tutorías abandonadas no se borraban nunca | `2ba0691` |
| AT-06 | Un documento que no es UTF-8 ya no se podía sobrescribir (regresión) | `79359fb` |
| AT-12 | `ML_EN_NUBE` y `ML_REQUIERE_ACCESO` aceptaban valores distintos | `20863c5` |
| QA-01 | El repaso por asignatura daba 422 con nombres del catálogo («–», «/», comillas) | `fdde411` |
| QA-03 | Un `ML_PROVEEDOR_IA` mal escrito dejaba toda la API en 500 | `ce09fc3` |
| QA-14 | Viñeta del CHANGELOG con un paréntesis suelto | `4cabe04` |

Corregidos después, en una segunda rama (también con su test):

| Hallazgo | Qué era | Commit |
|---|---|---|
| QA-02, QA-12 | Asignatura renombrada: el filtro no veía sus tarjetas; se podía repetir el nombre | `7ab83d4` |
| AT-02 | Una sola IP agotaba el freno global de acceso | `09520f3` |
| AR-05, AR-06, AT-13, QA-07 | Códigos de error incoherentes; un fallo inesperado devolvía su texto | `b16d184` |
| AT-09, AT-10, QA-09 | `Retry-After` raro, clave en los mensajes, servidor de IA apagado como «saturado» | `e80b18b` |
| AT-07 | Una escritura vieja de la tutoría podía pisar una nueva | `d430521` |
| QA-05, QA-06, QA-13 | Preguntas de más, preguntas sin asignatura, parciales hacia clases inexistentes | `1cb03c9` |
| QA-08 | `ml up --carpeta` con una carpeta inexistente analizaba otra | `d8de476` |
| AT-11 | El arranque de Docker no comprobaba la carpeta de notas | `40cd5a5` |
| AT-08, AR-09, AR-11, AR-12 | Clave con `:`; código muerto; `formato_json` y `tarjeta_id` en puerto y tipos | `7d090ea` |
| AR-15 | Cinco inexactitudes de `ARCHITECTURE.md` | `572e04c` |

## Pendientes

Quedan AR-03, AR-04, AR-10, AR-13, AR-14, AR-16 y QA-11: mejoras de diseño, no fallos.
Están en `docs/PENDIENTES.md`, sección 2.

## Qué no cubrió esta ronda

Navegador (móvil, tema oscuro, accesibilidad real), IA real (Gemini u otro proveedor), Render y
Windows real. Eso queda para la ronda en local con navegador y la clave del autor.
