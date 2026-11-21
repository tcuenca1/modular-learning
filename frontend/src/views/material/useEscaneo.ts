import { useState } from 'react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { EscaneoMaterial } from '@/api/types'

/**
 * Revisión de las carpetas de material: qué archivos nuevos hay por procesar en cada asignatura
 * (o en todas con `'__todas__'`). `alRevisar` se llama tras cada revisión correcta, para que los
 * proyectos se vuelvan a pedir.
 */
export function useEscaneo(materiaSeleccionada: string, alRevisar: () => Promise<unknown>) {
  const [escaneos, setEscaneos] = useState<EscaneoMaterial[]>([])
  const [escaneando, setEscaneando] = useState(false)

  const escanear = async () => {
    try {
      setEscaneando(true)
      const res = await api.escanearMaterial(
        materiaSeleccionada === '__todas__' ? undefined : materiaSeleccionada
      )
      setEscaneos(res.escaneos)
      const totalPendientes = res.escaneos.reduce((acc, e) => acc + e.pendientes.length, 0)
      toast.info('Carpetas revisadas', {
        description: `${totalPendientes} archivos nuevos de estudio por procesar.`,
      })
      await alRevisar()
    } catch (err) {
      toast.error('No pude revisar tus carpetas', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setEscaneando(false)
    }
  }

  return {
    escaneos,
    escaneando,
    totalPendientes: escaneos.reduce((acc, e) => acc + e.pendientes.length, 0),
    escanear,
  }
}
