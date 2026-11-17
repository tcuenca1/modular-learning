# Política de seguridad

## Versiones con soporte

Solo la última versión publicada recibe correcciones de seguridad.

## Reportar una vulnerabilidad

**No abras un issue público.** Usa el reporte privado de GitHub: en la pestaña **Security** del repositorio, elige **Report a vulnerability**.

Incluye, si puedes:

- Qué versión o commit usas y cómo lo tienes desplegado (local, Docker, nube).
- Pasos para reproducirlo y qué impacto tiene.
- Una propuesta de arreglo, si la tienes.

Es un proyecto mantenido por una sola persona en su tiempo libre: intentaré responder en una semana. Te pido que no publiques los detalles hasta que haya una corrección disponible.

## Alcance

Interesan sobre todo los fallos que permitan acceder a datos de otra cuenta, saltarse el inicio de sesión, leer o escribir archivos fuera de las carpetas configuradas, o exponer la clave de la IA.

Antes de desplegar el servidor fuera de tu equipo, lee la sección «Antes de exponerlo a la red» de [docs/DESPLIEGUE.md](docs/DESPLIEGUE.md), que también lista los límites conocidos.
