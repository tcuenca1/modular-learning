---
name: nueva-funcionalidad
description: Guía para añadir o corregir una funcionalidad respetando la arquitectura hexagonal del proyecto, desde las reglas del núcleo hasta la vista de React, con sus tests y su documentación. Úsala antes de tocar varias capas.
---

# Añadir una funcionalidad de punta a punta

Trabaja de dentro hacia fuera. Si el cambio es grande, propón el plan al autor antes.

1. **Dominio** (`core/domain/`): reglas puras y validaciones, sin I/O. Errores como subclases
   de una familia de `core/domain/errores.py` (`DatoInvalido`, `NoEncontrado`, `Conflicto`…),
   con mensaje en español apto para el usuario: la API los traduce sola a 422/404/409.
2. **Puerto** (`core/ports/`): solo si el núcleo necesita algo de fuera (disco, IA, red). Si
   añades un método, impleméntalo también en el fake de
   `backend/tests/unit/application/fake_adapters.py`.
3. **Servicio** (`core/application/`): orquesta dominio y puertos. Para cronogramas usa
   `actualizar_cronograma` (atómico); si hay una llamada a la IA entre leer y escribir, decide
   sobre una copia y aplica después.
4. **Adaptador** (`infrastructure/`): persistencia con `AlmacenDocumentos`/`DocumentoJson`,
   nunca rutas sueltas. Con login, los datos quedan por cuenta automáticamente.
5. **Contenedor** (`bootstrap.py`): instancia y conecta.
6. **API** (`apps/api/routers/`): valida la entrada con Pydantic (longitudes máximas); los errores
   del dominio los traduce el manejador central, el resto `error_cliente`/`error_interno` y no devuelve rutas del servidor
   (`sin_rutas_del_servidor` en la nube). Si la acción le importa al administrador, añádela a
   `ACCIONES` en `apps/api/actividad.py`.
7. **CLI** (`apps/cli/`): si tiene sentido, la misma capacidad en `ml`.
8. **Web**: tipos en `frontend/src/api/types.ts`, método en `client.ts`, lógica pura en
   `src/lib/` (con test) y vista en `src/views/`. Accesible: etiquetas, foco visible y 44 px
   táctiles; animaciones solo con `transform`/`opacity` y respetando «reducir movimiento».
9. **Tests**: unitario del servicio con fakes, integración de la API con `TestClient`, test de
   la lógica del frontend y, si es una vista crítica, test con Testing Library (ver `AGENTS.md`,
   sección Tests, y la trampa del `vi.fn` que lanza).
10. **Docs**: `CHANGELOG.md` («Sin publicar») y README/DESPLIEGUE/manual si cambia algo descrito
    ahí. Variables de entorno nuevas: tabla de `docs/DESPLIEGUE.md` y `.env.example`.
11. Cierra con la skill `verificar-cambios`.
