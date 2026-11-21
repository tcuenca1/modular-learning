import { useEffect, useState } from 'react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { ClaseCronograma, ParcialItem } from '@/api/types'

/**
 * Clases y parciales de la asignatura activa: se cargan al cambiarla (o al subir `recarga`) y
 * se editan aquí (estado de una clase, alta, edición, borrado y cortes de parcial).
 */
export function useCronogramaAsignatura(materiaActiva: string, recarga: number) {
  // Cronograma activo
  const [clasesCronograma, setClasesCronograma] = useState<ClaseCronograma[]>([])
  const [cargandoClases, setCargandoClases] = useState(true)

  // Parciales de la materia activa
  const [parciales, setParciales] = useState<ParcialItem[]>([])
  const [editandoParciales, setEditandoParciales] = useState(false)
  const [nuevoParcialNombre, setNuevoParcialNombre] = useState('Parcial 1')
  const [nuevoParcialHasta, setNuevoParcialHasta] = useState('')

  // Edición y creación de clase
  const [claseEnEdicion, setClaseEnEdicion] = useState<ClaseCronograma | null>(null)
  const [mostrandoNuevaClase, setMostrandoNuevaClase] = useState(false)
  const [nuevaClaseTema, setNuevaClaseTema] = useState('')
  const [nuevaClaseFecha, setNuevaClaseFecha] = useState('')
  const [nuevaClaseSemana, setNuevaClaseSemana] = useState('1')
  const [guardandoClase, setGuardandoClase] = useState(false)

  useEffect(() => {
    if (!materiaActiva) return
    let cancelado = false
    Promise.all([
      api.getCronogramaMateria(materiaActiva),
      api.getParciales(materiaActiva).catch(() => ({ parciales: [] })),
    ])
      .then(([resClases, resParciales]) => {
        if (!cancelado) {
          setClasesCronograma(resClases.clases || [])
          setParciales(resParciales.parciales || [])
        }
      })
      .catch(() => {
        if (!cancelado) {
          setClasesCronograma([])
          setParciales([])
        }
      })
      .finally(() => {
        if (!cancelado) {
          setCargandoClases(false)
        }
      })

    return () => {
      cancelado = true
    }
  }, [materiaActiva, recarga])

  // --- Handlers Parciales ---
  const handleGuardarParcial = async () => {
    if (!nuevoParcialNombre.trim() || !nuevoParcialHasta.trim()) {
      toast.error('Indica el nombre del parcial y la clase donde termina.')
      return
    }
    const actualizados = [...parciales.filter((p) => p.nombre !== nuevoParcialNombre), {
      nombre: nuevoParcialNombre.trim(),
      hasta: nuevoParcialHasta.trim(),
    }]
    try {
      await api.guardarParciales(materiaActiva, actualizados)
      setParciales(actualizados)
      setNuevoParcialNombre('')
      setNuevoParcialHasta('')
      setEditandoParciales(false)
      toast.success('Parcial guardado')
    } catch (err) {
      toast.error('No pude guardar el parcial', {
        description: err instanceof Error ? err.message : String(err),
      })
    }
  }

  const handleEliminarParcial = async (nombreParcial: string) => {
    const actualizados = parciales.filter((p) => p.nombre !== nombreParcial)
    try {
      await api.guardarParciales(materiaActiva, actualizados)
      setParciales(actualizados)
      toast.success('Parcial eliminado')
    } catch {
      toast.error('No pude eliminar el parcial')
    }
  }

  // --- Handlers Clases ---
  const handleToggleEstadoClase = async (clase: ClaseCronograma) => {
    const nuevoEstado = clase.estado?.toLowerCase() === 'completado' ? 'pendiente' : 'completado'
    const id = clase.id || clase.tema
    try {
      await api.cambiarEstadoClase(materiaActiva, id, nuevoEstado)
      setClasesCronograma((prev) =>
        prev.map((c) => (c.id === clase.id ? { ...c, estado: nuevoEstado } : c))
      )
      toast.success(
        nuevoEstado === 'completado'
          ? 'Clase marcada como completada'
          : 'Clase devuelta a pendiente'
      )
    } catch (err) {
      toast.error('No pude cambiar el estado de la clase', {
        description: err instanceof Error ? err.message : String(err),
      })
    }
  }

  const handleEliminarClase = async (clase: ClaseCronograma) => {
    if (!window.confirm(`¿Eliminar la clase "${clase.tema}" del cronograma?`)) return
    const id = clase.id || clase.tema
    try {
      await api.eliminarClase(materiaActiva, id)
      toast.success('Clase eliminada')
      setClasesCronograma((prev) => prev.filter((c) => c.id !== clase.id))
    } catch (err) {
      toast.error('No pude eliminar la clase', {
        description: err instanceof Error ? err.message : String(err),
      })
    }
  }

  const handleGuardarEdicionClase = async () => {
    if (!claseEnEdicion) return
    const id = claseEnEdicion.id || claseEnEdicion.tema
    try {
      setGuardandoClase(true)
      const res = await api.editarClase(materiaActiva, id, {
        tema: claseEnEdicion.tema,
        fecha: claseEnEdicion.fecha,
        semana: claseEnEdicion.semana,
        contenido: claseEnEdicion.contenido,
      })
      setClasesCronograma((prev) =>
        prev.map((c) => (c.id === claseEnEdicion.id ? { ...c, ...res.clase } : c))
      )
      toast.success('Clase actualizada')
      setClaseEnEdicion(null)
    } catch (err) {
      toast.error('No pude guardar los cambios', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setGuardandoClase(false)
    }
  }

  const handleAgregarNuevaClase = async () => {
    if (!nuevaClaseTema.trim()) {
      toast.error('Escribe el tema de la clase.')
      return
    }
    try {
      setGuardandoClase(true)
      const nextIdx = clasesCronograma.length + 1
      const res = await api.agregarClase(materiaActiva, {
        clase: nextIdx,
        tema: nuevaClaseTema.trim(),
        fecha: nuevaClaseFecha.trim(),
        semana: nuevaClaseSemana.trim() || '1',
        estado: 'pendiente',
      })
      setClasesCronograma((prev) => [...prev, res.clase])
      toast.success('Clase agregada al cronograma')
      setNuevaClaseTema('')
      setNuevaClaseFecha('')
      setMostrandoNuevaClase(false)
    } catch (err) {
      toast.error('No pude agregar la clase', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setGuardandoClase(false)
    }
  }

  return {
    clasesCronograma,
    setClasesCronograma,
    cargandoClases,
    setCargandoClases,
    parciales,
    setParciales,
    editandoParciales,
    setEditandoParciales,
    nuevoParcialNombre,
    setNuevoParcialNombre,
    nuevoParcialHasta,
    setNuevoParcialHasta,
    claseEnEdicion,
    setClaseEnEdicion,
    mostrandoNuevaClase,
    setMostrandoNuevaClase,
    nuevaClaseTema,
    setNuevaClaseTema,
    nuevaClaseFecha,
    setNuevaClaseFecha,
    nuevaClaseSemana,
    setNuevaClaseSemana,
    guardandoClase,
    handleGuardarParcial,
    handleEliminarParcial,
    handleToggleEstadoClase,
    handleEliminarClase,
    handleGuardarEdicionClase,
    handleAgregarNuevaClase,
  }
}
