import type React from 'react'
import { useCallback, useState } from 'react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { IngestarResponse, MaterialRegistrado } from '@/api/types'

/** Materiales ya convertidos en notas: cargar la lista y desvincular uno. */
export function useMaterialesRegistrados() {
  const [registrados, setRegistrados] = useState<MaterialRegistrado[]>([])
  const [cargandoRegistrados, setCargandoRegistrados] = useState(true)
  const [eliminandoArchivo, setEliminandoArchivo] = useState<string | null>(null)

  const cargarRegistrados = useCallback(async () => {
    try {
      const res = await api.getMaterialesRegistrados()
      setRegistrados(res.materiales || [])
    } catch (err) {
      console.error('Error cargando materiales registrados:', err)
    } finally {
      setCargandoRegistrados(false)
    }
  }, [])

  const handleEliminarMaterial = async (archivo: string) => {
    const borrarNota = window.confirm(
      `¿Deseas desvincular el material "${archivo}"?\n\n` +
      `Presiona Aceptar para desvincularlo y BORRAR también su nota en Obsidian.\n` +
      `Presiona Cancelar si no deseas continuar.`
    )
    if (!borrarNota) return

    try {
      setEliminandoArchivo(archivo)
      await api.eliminarMaterial(archivo, true)
      toast.success('Material eliminado', {
        description: `"${archivo}" fue desvinculado de las clases y su nota en Obsidian eliminada.`,
      })
      setRegistrados((prev) => prev.filter((m) => (m.archivo || m.nombre) !== archivo))
    } catch (err) {
      toast.error('No se pudo eliminar el material', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setEliminandoArchivo(null)
    }
  }

  return {
    registrados,
    setRegistrados,
    cargandoRegistrados,
    setCargandoRegistrados,
    cargarRegistrados,
    eliminandoArchivo,
    handleEliminarMaterial,
  }
}

/** Subida de un archivo suelto: sus campos, el envío y el resultado. */
export function useSubida(cargarRegistrados: () => Promise<void>) {
  const [uploadFile, setUploadFile] = useState<File | null>(null)
  const [uploadMateria, setUploadMateria] = useState('')
  const [uploadTipo, setUploadTipo] = useState('material_complementario')
  const [subiendo, setSubiendo] = useState(false)
  const [resultadoSubida, setResultadoSubida] = useState<IngestarResponse | null>(null)
  const [mostrarSubida, setMostrarSubida] = useState(false)

  const handleUploadIndividual = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!uploadFile) {
      toast.error('Elige un archivo.')
      return
    }
    if (!uploadMateria.trim()) {
      toast.error('Selecciona una asignatura.')
      return
    }

    try {
      setSubiendo(true)
      const res = await api.ingestarArchivo(uploadFile, uploadMateria.trim(), uploadTipo)
      setResultadoSubida(res)
      const clase = res.alineacion?.clase_asignada
      toast.success(`Nota creada en ${res.materia || uploadMateria.trim()}`, {
        description: clase
          ? `Asignada a la clase ${clase} (afinidad ${res.alineacion?.peso_afinidad || 0} %).`
          : 'Queda como material general de la asignatura.',
      })
      setUploadFile(null)
      cargarRegistrados()
    } catch (err) {
      toast.error('No pude procesar el archivo', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setSubiendo(false)
    }
  }

  return {
    uploadFile,
    setUploadFile,
    uploadMateria,
    setUploadMateria,
    uploadTipo,
    setUploadTipo,
    subiendo,
    resultadoSubida,
    mostrarSubida,
    setMostrarSubida,
    handleUploadIndividual,
  }
}
