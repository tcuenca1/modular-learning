import { useState } from 'react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import { useConfirmar } from '@/hooks/useConfirmar'

/**
 * «Vaciar materiales y proyectos» de la zona peligrosa: pide confirmación, vacía el registro y
 * las notas generadas, y llama a `alVaciar` para recargar lo que se muestra.
 */
export function useVaciado(alVaciar: () => Promise<unknown>) {
  const confirmar = useConfirmar()
  const [vaciando, setVaciando] = useState(false)

  const vaciar = async () => {
    const conf = await confirmar({
      titulo: '¿Vaciar todos los materiales y proyectos?',
      descripcion: 'Esta acción limpia todos los materiales y proyectos convertidos en notas:',
      detalles: [
        'Se limpiará el registro de materiales y proyectos.',
        'Se borrarán las notas autogeneradas en Obsidian (Material, Actividades y Proyectos).',
        'Tu configuración, sílabos y cronogramas quedarán intactos.',
        'Tus carpetas originales en disco no se modifican.',
      ],
      textoConfirmar: 'Vaciar todo',
      destructivo: true,
    })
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
