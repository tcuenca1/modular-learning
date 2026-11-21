import { useCatalogoAsignaturas } from './useCatalogoAsignaturas'
import { useCronogramaAsignatura } from './useCronogramaAsignatura'
import { useSubidaSilabo } from './useSubidaSilabo'

/**
 * Estado de la vista de cronogramas y sílabos, en tres partes:
 * - `catalogo`: asignaturas y asignatura activa (`useCatalogoAsignaturas`);
 * - `cronograma`: clases y parciales de la activa (`useCronogramaAsignatura`);
 * - `subida`: subida y revisión de sílabos, y qué pestaña se ve (`useSubidaSilabo`).
 */
export function useSilabos({
  embebido = false,
  materiaActivaSlug,
  onRecargarCatalogo,
}: {
  embebido?: boolean
  materiaActivaSlug?: string
  onRecargarCatalogo?: (seleccionar?: string) => Promise<void>
}) {
  const catalogo = useCatalogoAsignaturas({ embebido, materiaActivaSlug, onRecargarCatalogo })
  const cronograma = useCronogramaAsignatura(catalogo.materiaActiva, catalogo.recarga)
  const subida = useSubidaSilabo({
    materias: catalogo.materias,
    nombreActiva: catalogo.seleccionada?.nombre,
    alGuardar: async (materia) => {
      await catalogo.cargar(materia)
      if (onRecargarCatalogo) {
        await onRecargarCatalogo(materia)
      }
    },
  })
  return { catalogo, cronograma, subida }
}
