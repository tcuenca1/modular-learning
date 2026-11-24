import { useCallback, useRef, useState } from 'react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { MaterialRegistrado } from '@/api/types'
import { useConfirmar } from '@/hooks/useConfirmar'
import { ErrorAPI } from '@/lib/errores'
import {
  EXTENSIONES_MATERIAL,
  agregarArchivosACola,
  quitarArchivoDeCola,
  resumenCola,
  type ArchivoEnCola,
} from '@/lib/material'

/** Materiales ya convertidos en notas: cargar la lista y desvincular uno. */
export function useMaterialesRegistrados() {
  const confirmar = useConfirmar()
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
    const borrarNota = await confirmar({
      titulo: `¿Desvincular «${archivo}»?`,
      descripcion: 'Se desvinculará de las clases y se borrará también su nota en Obsidian.',
      textoConfirmar: 'Desvincular y borrar',
      destructivo: true,
    })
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

/** Subida múltiple de archivos hacia la asignatura seleccionada arriba. */
export function useSubida(materiaDestino: string, cargarRegistrados: () => Promise<void>) {
  const [colaSubida, setColaSubida] = useState<ArchivoEnCola[]>([])
  const [uploadTipo, setUploadTipo] = useState('material_complementario')
  const [subiendo, setSubiendo] = useState(false)
  const [progresoSubida, setProgresoSubida] = useState<{
    actual: number
    total: number
    nombre: string
  } | null>(null)
  const cancelarSubidaRef = useRef(false)

  const colaVisible = colaSubida.filter(
    (item) => item.estado !== 'ok' || item.materia === materiaDestino
  )
  const estadoCola = resumenCola(colaVisible)

  const agregarArchivos = (lista: FileList | File[] | null) => {
    if (!lista || lista.length === 0) return
    const archivos = Array.from(lista)
    setColaSubida((prev) => {
      const { cola, rechazados, duplicados } = agregarArchivosACola(prev, archivos)
      if (rechazados.length > 0) {
        toast.warning('Formato no soportado', {
          description: `Se omitieron: ${rechazados.join(', ')}. Formatos válidos: ${EXTENSIONES_MATERIAL.join(', ')}.`,
        })
      }
      if (duplicados > 0 && cola.length === prev.length && rechazados.length === 0) {
        toast.info('Esos archivos ya estaban en la cola.')
      }
      return cola
    })
  }

  const quitarArchivo = (id: string) => {
    setColaSubida((prev) => quitarArchivoDeCola(prev, id))
  }

  const limpiarCola = () => {
    setColaSubida([])
  }

  const detenerSubida = () => {
    cancelarSubidaRef.current = true
  }

  const subirCola = async (soloFallidos = false) => {
    if (!materiaDestino) {
      toast.error('Selecciona una asignatura arriba antes de subir material.')
      return
    }
    const objetivos = colaVisible.filter((item) =>
      soloFallidos ? item.estado === 'error' : item.estado === 'pendiente'
    )
    if (objetivos.length === 0) {
      toast.error('Agrega al menos un archivo para subir.')
      return
    }

    cancelarSubidaRef.current = false
    setSubiendo(true)
    let exitosos = 0
    let fallidos = 0
    let detenido = false

    for (let i = 0; i < objetivos.length; i++) {
      if (cancelarSubidaRef.current) {
        detenido = true
        break
      }
      const actual = objetivos[i]
      setProgresoSubida({ actual: i + 1, total: objetivos.length, nombre: actual.file.name })
      setColaSubida((prev) =>
        prev.map((item) =>
          item.id === actual.id ? { ...item, estado: 'procesando', error: undefined } : item
        )
      )

      try {
        const res = await api.ingestarArchivo(actual.file, materiaDestino, uploadTipo)
        exitosos++
        setColaSubida((prev) =>
          prev.map((item) =>
            item.id === actual.id
              ? {
                  ...item,
                  estado: 'ok',
                  materia: materiaDestino,
                  resultado: res,
                  error: undefined,
                  duplicado: false,
                }
              : item
          )
        )
      } catch (err) {
        fallidos++
        const msg = err instanceof Error ? err.message : String(err)
        const esDuplicado = err instanceof ErrorAPI && err.estado === 409
        setColaSubida((prev) =>
          prev.map((item) =>
            item.id === actual.id
              ? { ...item, estado: 'error', error: msg, duplicado: esDuplicado }
              : item
          )
        )
      }
    }

    setSubiendo(false)
    setProgresoSubida(null)
    void cargarRegistrados()

    if (detenido) {
      toast.info('Subida detenida', {
        description: `Procesados: ${exitosos} exitosos, ${fallidos} con error.`,
      })
    } else if (fallidos === 0) {
      toast.success(exitosos === 1 ? 'Nota creada' : `${exitosos} notas creadas`, {
        description: `Material incorporado en ${materiaDestino}.`,
      })
    } else if (exitosos > 0) {
      toast.warning('Subida completada con avisos', {
        description: `${exitosos} convertidos en notas, ${fallidos} con error.`,
      })
    } else {
      toast.error('No se pudieron procesar los archivos', {
        description: 'Revisa el detalle del error en cada archivo e inténtalo de nuevo.',
      })
    }
  }

  const forzarArchivo = async (id: string) => {
    if (!materiaDestino || subiendo) return
    const objetivo = colaVisible.find((item) => item.id === id)
    if (!objetivo) return
    setSubiendo(true)
    setProgresoSubida({ actual: 1, total: 1, nombre: objetivo.file.name })
    setColaSubida((prev) =>
      prev.map((item) =>
        item.id === id ? { ...item, estado: 'procesando', error: undefined, duplicado: false } : item
      )
    )
    try {
      const res = await api.ingestarArchivo(objetivo.file, materiaDestino, uploadTipo, {
        forzar: true,
      })
      setColaSubida((prev) =>
        prev.map((item) =>
          item.id === id
            ? {
                ...item,
                estado: 'ok',
                materia: materiaDestino,
                resultado: res,
                error: undefined,
                duplicado: false,
              }
            : item
        )
      )
      toast.success('Nota creada', { description: `Material incorporado en ${materiaDestino}.` })
      void cargarRegistrados()
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err)
      setColaSubida((prev) =>
        prev.map((item) => (item.id === id ? { ...item, estado: 'error', error: msg } : item))
      )
      toast.error('No se pudo procesar el archivo', { description: msg })
    } finally {
      setSubiendo(false)
      setProgresoSubida(null)
    }
  }

  return {
    colaVisible,
    estadoCola,
    uploadTipo,
    setUploadTipo,
    subiendo,
    progresoSubida,
    agregarArchivos,
    quitarArchivo,
    limpiarCola,
    detenerSubida,
    subirCola,
    forzarArchivo,
  }
}
