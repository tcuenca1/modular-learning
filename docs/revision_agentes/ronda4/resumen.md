# Ronda 4 de revisión: con navegador, resumen y estado

Tres agentes recorrieron la web el 21-11-2026 **con Chromium (Playwright) y sin IA real**: un
servidor falso compatible con OpenAI en `127.0.0.1` y una copia de `data/examples`. Perfiles:
estudiante novato (escritorio, claro y oscuro), móvil (iPhone SE, Pixel 7 y 360 px) y
accesibilidad (WCAG 2.1 AA, axe-core 4.10 y comprobaciones propias de teclado y contraste).

| Informe | Graves | Medios | Leves |
|---|---|---|---|
| Novato (NOV) | 2 | 5 | 6 |
| Móvil (MOV) | 1 | 2 | 4 |
| Accesibilidad (A11Y) | 6 | 7 | 3 |

Cada hallazgo corregido se reprodujo antes en el navegador, tiene su test (que falla sin el
cambio) y se comprobó después en el navegador.

## Corregidos

| Hallazgo | Qué era |
|---|---|
| NOV-01 (grave) | «Subir un archivo suelto» proponía la primera asignatura del catálogo, no la elegida: la nota acababa en otra |
| NOV-02 (grave) | Subir un sílabo sobre una asignatura con clases reemplazaba el cronograma (y lo completado) sin preguntar |
| NOV-03 | Fechas imposibles (`31/02/2026`) se guardaban y la web las mostraba corridas al mes siguiente |
| NOV-05 | El campo «Semana» de «Añadir clase» no se guardaba (la API lo descartaba) |
| NOV-09 | Campos sin etiqueta asociada (= A11Y-01, A11Y-06, A11Y-12 en «Añadir clase») |
| NOV-10 | Los avisos salían blancos en modo oscuro |
| MOV-01 (grave) | El cuestionario de 10 preguntas medía 624 px en un móvil de 320 (los puntos crecen a 44 px) |
| MOV-02 | El selector de fin de parcial desbordaba la tarjeta en móviles pequeños |
| MOV-04, MOV-05 | Enlaces de la guía offline: se salían de la tarjeta y su objetivo táctil era < 44 px |
| A11Y-01 a A11Y-06 (graves) | Etiquetas sin asociar, botones de solo icono sin nombre, campos de la revisión del sílabo y de parciales sin nombre, foco invisible en la zona de subida |
| A11Y-07 | Opciones del repaso sin `aria-pressed`; puntos de pregunta sin `aria-current` |
| A11Y-08 | Texto índigo con contraste 2,2-2,4:1 en modo oscuro |
| A11Y-09 | Botones verde y ámbar con texto blanco a 3,1-3,6:1 (ahora 5,2 y 4,9:1) |

## Pendientes (en `docs/PENDIENTES.md`)

| Hallazgo | Qué es |
|---|---|
| NOV-04 | Tras reemplazar el cronograma, un parcial puede apuntar a una clase que ya no existe (se ve su id) |
| NOV-06 | La revisión del sílabo no muestra las fechas y deja guardar clases sin tema |
| NOV-07 | Salir a mitad de un cuestionario lo pierde (la tutoría sí se conserva) |
| NOV-08 | Ajustes crea en silencio una carpeta con una ruta mal escrita |
| NOV-11 | Textos técnicos o confusos («Guardado en …_cronograma.json», «Afinidad», `confirm()` nativo) |
| NOV-12 | Tabla de clases: «Acción» cortada a 1280 px; clases en orden de alta, no por fecha |
| NOV-13 | La tutoría en curso solo se retoma en la misma pestaña (`sessionStorage`) |
| MOV-03 | Tablas en móvil: columnas útiles fuera de la vista sin indicar que se puede desplazar |
| MOV-06 | Campos con letra de 12 px: iOS hace zoom al enfocarlos |
| MOV-07 | La insignia «N clases» se parte en dos líneas en 320 px |
| A11Y-10 | El foco vuelve a `<body>` tras «Subir sílabo», «Empezar», enviar una duda o terminar el repaso |
| A11Y-11 | La respuesta a una duda y el resultado del repaso no se anuncian; el resultado no tiene `h1` |
| A11Y-12 | «Minutos…» de la guía y la ruta de Plugins sin etiqueta asociada |
| A11Y-13 | Pestañas sin `tabpanel` ni flechas; botones de tiempo sin `aria-pressed`; «Contexto técnico» sin `aria-expanded` |
| A11Y-14 | Calendario y ruta de la tutoría: estado solo visual (tachado, color) |
| A11Y-15 | El registro desplazable de Plugins no se alcanza con el teclado |
| A11Y-16 | Nombres repetidos o poco descriptivos («Estudiar →», «Editar clase»), objetivos táctiles < 44 px en Hoy y en la tabla |

No probado en esta ronda: lector de pantalla real, móvil físico (zoom de iOS), impresión real,
subida de `.pdf`/`.docx`/`.pptx` y contenido largo de una IA real.
