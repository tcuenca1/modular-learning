---
name: ajustar-prompts-ia
description: Cambiar un prompt de la IA (lectura de sílabos, tutoría, guías, cuestionarios, ingesta) o el modelo de Gemini y medir con casos fijos si el resultado mejora o empeora.
---

# Ajustar prompts o modelo de la IA

Los prompts están en `backend/src/modular_learning/core/prompts/` (`01_roadmap_aprendizaje.md`
a `08_generar_cronograma.md`) y se rellenan con `str.format`: las llaves literales van dobladas
(`{{` y `}}`).

1. Antes de cambiar nada, mide el punto de partida. Consume unas 8 consultas de Gemini: pide
   permiso al autor.
   ```bash
   python scripts/evaluar_ia.py --json antes.json
   ```
2. Cambia el prompt. Si cambias la forma de la respuesta (claves del JSON), ajusta el servicio
   que la lee y sus tests con `FakeLLM`.
3. Comprueba que el script sigue funcionando sin gastar cuota:
   `python scripts/evaluar_ia.py --simulado`.
4. Mide de nuevo (`--json despues.json`) y compara. La IA no responde siempre igual: repite un
   caso que falle antes de concluir que algo empeoró.
5. Si el cambio introduce algo que se pueda comprobar de forma objetiva, añade el caso a
   `evaluacion_ia/casos.json` (documentos sintéticos en `evaluacion_ia/casos/`, nunca material
   real de una asignatura).

Para cambiar de modelo: `GEMINI_MODEL`; como respaldo ante saturación,
`GEMINI_MODELO_RESPALDO`.
