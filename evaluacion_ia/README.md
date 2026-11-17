# Evaluación de la calidad de la IA

Casos fijos para saber si un cambio de prompt o de modelo mejora o empeora las respuestas.
Cada caso comprueba cosas objetivas, no el estilo:

| Caso | Qué comprueba |
|---|---|
| Lectura de sílabo | Número de clases, temas clave, que las filas de examen no se cuenten como clases, la primera fecha y que detecte los dos parciales con su última clase |
| Cronograma desde el nombre | Número exacto de clases, temas sin repetir, objetivo en cada clase y que hable de la materia |
| Tutoría | Número de pasos de la ruta y que la primera explicación sea extensa y trate el tema pedido |

## Uso

Con el entorno virtual activo y `GEMINI_API_KEY` definida, desde la raíz:

```bash
python scripts/evaluar_ia.py
```

Consume unas 8 consultas de Gemini. Trabaja en una carpeta temporal: no toca tus datos.

- `--caso silabo` (o `cronograma`, `tutoria`) ejecuta solo ese caso; se puede repetir.
- `--json informe.json` guarda el resultado para compararlo con otra ejecución.
- `--simulado` usa respuestas fijas en lugar de la IA: comprueba que el script funciona, no la
  calidad. Es lo que ejecutan los tests.

Sale con código 1 si falla alguna comprobación. La IA no responde siempre igual: si un caso
falla, repítelo antes de concluir que algo empeoró.

## Añadir casos

Los datos esperados están en `casos.json` y los documentos de entrada en `casos/`. Usa solo
documentos sintéticos o públicos, nunca material real de una asignatura.
