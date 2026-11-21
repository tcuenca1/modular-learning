import { useState } from 'react'
import { toast } from 'sonner'
import { api } from '@/api/client'

/**
 * «Vaciar materiales y proyectos» de la zona peligrosa: pide confirmación, vacía el registro y
 * las notas generadas, y llama a `alVaciar` para recargar lo que se muestra.
 */
export function useVaciado(alVaciar: () => Promise<unknown>) {
  const [vaciando, setVaciando] = useState(false)

  const vaciar = async () => {
    const conf = window.confirm(
      '⚠️ ATENCIÓN: VACIADO DE MATERIALES Y PROYECTOS\n\n' +
      '¿Estás seguro de que deseas vaciar todos los materiales y proyectos convertidos en notas?\n\n' +
      '• Se limpiará el registro de materiales y proyectos.\n' +
      '• Se borrarán las notas autogeneradas en Obsidian (Material, Actividades, Proyectos).\n' +
      '• Tu configuración (.obsidian/), sílabos y cronogramas quedarán intactos.\n' +
      '• Tus carpetas originales de OneDrive quedan 100% protegidas en solo lectura.\n\n' +
      '¿Deseas continuar?'
    )
    if (!conf) return

    try {
      setVaciando(true)
      const res = await api.vaciarMateriales(true)
      toast.success('Vaciado completado', {
        description: `${res.resultado.total_materiales_eliminados} materiales y ${res.resultado.total_proyectos_eliminados} proyectos eliminados (${res.resultado.notas_obsidian_borradas} notas de Obsidian borradas).`,
      })
      await alVaciar()
    } catch (err) {
      toast.error('Error al vaciar materiales', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setVaciando(false)
    }
  }

  return { vaciando, vaciar }
}
