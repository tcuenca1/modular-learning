import { useEffect, useState } from 'react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { ClaseCronograma, ParcialItem } from '@/api/types'

function descripcion(err: unknown) {
  return { description: err instanceof Error ? err.message : String(err) }
}

/**
 * Clases y parciales de la asignatura activa: se cargan al cambiarla (o al subir `recarga`) y
 * se editan aquí (estado de una clase, alta, edición, borrado, vaciado y cortes de parcial).
 *
 * Devuelve cuatro grupos, uno por panel: `clases`, `parciales`, `nuevaClase` y `edicion`.
 * Al cambiar de asignatura se cierran los formularios abiertos.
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

  // Al cambiar de asignatura (o pedir una recarga) se muestra «Cargando…» hasta que llegan sus
  // clases; sin asignatura, el cronograma queda vacío. Se ajusta durante el render, sin efecto.
  const [cargadoPara, setCargadoPara] = useState({ materiaActiva, recarga })
  if (cargadoPara.materiaActiva !== materiaActiva || cargadoPara.recarga !== recarga) {
    if (cargadoPara.materiaActiva !== materiaActiva) {
      setClaseEnEdicion(null)
      setMostrandoNuevaClase(false)
      setEditandoParciales(false)
    }
    setCargadoPara({ materiaActiva, recarga })
    if (materiaActiva) {
      setCargandoClases(true)
    } else {
      setCargandoClases(false)
      setClasesCronograma([])
      setParciales([])
    }
  }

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

  // --- Parciales ---
  const guardarParcial = async () => {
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
      toast.error('No pude guardar el parcial', descripcion(err))
    }
  }

  const eliminarParcial = async (nombreParcial: string) => {
    const actualizados = parciales.filter((p) => p.nombre !== nombreParcial)
    try {
      await api.guardarParciales(materiaActiva, actualizados)
      setParciales(actualizados)
      toast.success('Parcial eliminado')
    } catch {
      toast.error('No pude eliminar el parcial')
    }
  }

  // --- Clases ---
  const alternarEstado = async (clase: ClaseCronograma) => {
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
      toast.error('No pude cambiar el estado de la clase', descripcion(err))
    }
  }

  const eliminarClase = async (clase: ClaseCronograma) => {
    if (!window.confirm(`¿Eliminar la clase "${clase.tema}" del cronograma?`)) return
    const id = clase.id || clase.tema
    try {
      await api.eliminarClase(materiaActiva, id)
      toast.success('Clase eliminada')
      setClasesCronograma((prev) => prev.filter((c) => c.id !== clase.id))
    } catch (err) {
      toast.error('No pude eliminar la clase', descripcion(err))
    }
  }

  /** Borra todas las clases de la asignatura (la asignatura sigue en el catálogo). */
  const vaciarCronograma = async (nombre: string) => {
    if (
      !window.confirm(
        `¿Vaciar el cronograma de "${nombre}"?\n\n` +
        `Se borrarán todas sus clases pero se conservará la asignatura en el catálogo.`
      )
    ) {
      return
    }

    try {
      await api.eliminarCronograma(materiaActiva)
      toast.success('Cronograma vaciado')
      setClasesCronograma([])
    } catch (err) {
      toast.error('No se pudo vaciar el cronograma', descripcion(err))
    }
  }

  const guardarEdicion = async () => {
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
      toast.error('No pude guardar los cambios', descripcion(err))
    } finally {
      setGuardandoClase(false)
    }
  }

  const agregarClase = async () => {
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
      toast.error('No pude agregar la clase', descripcion(err))
    } finally {
      setGuardandoClase(false)
    }
  }

  return {
    clases: {
      lista: clasesCronograma,
      cargando: cargandoClases,
      alternarEstado,
      eliminar: eliminarClase,
      vaciar: vaciarCronograma,
    },
    parciales: {
      lista: parciales,
      editando: editandoParciales,
      alternarEdicion: () => setEditandoParciales(!editandoParciales),
      nombre: nuevoParcialNombre,
      setNombre: setNuevoParcialNombre,
      hasta: nuevoParcialHasta,
      setHasta: setNuevoParcialHasta,
      guardar: guardarParcial,
      eliminar: eliminarParcial,
    },
    nuevaClase: {
      visible: mostrandoNuevaClase,
      abrir: () => setMostrandoNuevaClase(true),
      cerrar: () => setMostrandoNuevaClase(false),
      tema: nuevaClaseTema,
      setTema: setNuevaClaseTema,
      fecha: nuevaClaseFecha,
      setFecha: setNuevaClaseFecha,
      semana: nuevaClaseSemana,
      setSemana: setNuevaClaseSemana,
      guardando: guardandoClase,
      agregar: agregarClase,
    },
    edicion: {
      clase: claseEnEdicion,
      editar: (clase: ClaseCronograma) => setClaseEnEdicion(clase),
      /** Cambia campos de la clase en edición (sin guardar todavía). */
      actualizar: (campos: Partial<ClaseCronograma>) =>
        setClaseEnEdicion((prev) => (prev ? { ...prev, ...campos } : prev)),
      cancelar: () => setClaseEnEdicion(null),
      guardando: guardandoClase,
      guardar: guardarEdicion,
    },
  }
}

export type CronogramaAsignatura = ReturnType<typeof useCronogramaAsignatura>
