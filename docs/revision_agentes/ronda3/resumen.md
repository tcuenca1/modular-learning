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
| QA-14 | Viñeta del CHANGELOG con un paréntesis suelto | (en el cierre) |

## Pendientes

Los demás están anotados en `docs/PENDIENTES.md`, sección «Hallazgos», con su prioridad.

## Qué no cubrió esta ronda

Navegador (móvil, tema oscuro, accesibilidad real), IA real (Gemini u otro proveedor), Render y
Windows real. Eso queda para la ronda en local con navegador y la clave del autor.
