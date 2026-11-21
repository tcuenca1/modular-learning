# Pendientes técnicos

Trabajo técnico que queda en el código, en orden de prioridad. El autor lleva aparte (en su
repositorio privado) la versión completa, con sus decisiones y planes de despliegue. Al terminar
una tarea, bórrala de aquí (el detalle queda en el commit y en `CHANGELOG.md`); lo que
descubras fuera del alcance de tu tarea va a «Hallazgos».

Prioridad: **que lo que ya existe funcione al 100 % y sin errores** antes de añadir
funcionalidades. Lee `AGENTS.md`. Una tarea por commit, con su test. **Reproduce cada problema
antes de arreglarlo**; si no se reproduce, anótalo y no cambies nada.

## 1. Con IA real y navegador (en local, con la clave del autor)

- **Prueba funcional completa:** recorrer todos los flujos con Gemini real (asignaturas,
  sílabos `.pdf`/`.docx`/`.md` con parciales, material con tablas e imágenes, tutoría completa
  cambiando de pantalla a mitad de un paso, cuestionario, repaso, guía offline con «Descargar
  PDF», cuentas, CLI) y anotar cada fallo. Móvil (375 px) y tema oscuro en cada vista.
- **Calidad de la IA:** `python scripts/evaluar_ia.py`; si falla la lectura del sílabo (sobre
  todo los parciales), ajustar `core/prompts/04_extraccion_silabo.md`.

## 2. Diseño (mejoras, no fallos)

*(Nada pendiente: los de la ronda 3 se hicieron el 21-11-2026.)*

## Hallazgos

*(Anota aquí lo que encuentres fuera del alcance de tu tarea.)*

- **Ronda 4, con navegador** (`docs/revision_agentes/ronda4/resumen.md`): quedan mejoras de
  uso y accesibilidad, ninguna grave. Por orden: NOV-04 (parcial que apunta a una clase borrada
  tras reemplazar el cronograma), NOV-06 (la revisión del sílabo no muestra fechas y deja
  guardar clases sin tema), NOV-07 (salir a mitad de un cuestionario lo pierde), A11Y-10 (el
  foco vuelve a `<body>` tras varias acciones), A11Y-11 (respuestas de la tutoría y resultado del
  repaso sin anunciar), MOV-03 (tablas en móvil), y el resto de leves de la tabla.
- La auditoría de npm marca `picomatch` (dependencia de Vite y Vitest, solo de compilación):
  sin corrección publicada; revisar cuando Dependabot proponga una.
