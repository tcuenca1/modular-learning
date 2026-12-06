import { useCallback, useEffect, useState } from 'react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { EstadoProyectoResponse, ProyectoCandidato, ProyectoInfo } from '@/api/types'
import { useConfirmar } from '@/hooks/useConfirmar'
import { esDeLaMateria } from '@/lib/asignaturas'
import { formatTipoProyecto } from './formato'

/**
 * Proyectos de asignatura: los registrados, los candidatos detectados en disco y su estado de
 * cambios. Al cambiar la asignatura vuelve a cargar; en la nube no escanea el disco del servidor.
 */
export function useProyectos(
  materiaSeleccionada: string,
  modoLocal: boolean,
  setModoLocal: (modoLocal: boolean) => void
) {
  const confirmar = useConfirmar()
  const [proyectos, setProyectos] = useState<ProyectoInfo[]>([])
  const [candidatos, setCandidatos] = useState<ProyectoCandidato[]>([])
  const [estadosProyectos, setEstadosProyectos] = useState<Record<string, EstadoProyectoResponse>>({})
  const [cargandoProyectos, setCargandoProyectos] = useState(true)
  const [actualizandoProyectoId, setActualizandoProyectoId] = useState<string | null>(null)
  const [ingestandoRuta, setIngestandoRuta] = useState<string | null>(null)
  const [vinculandoProyecto, setVinculandoProyecto] = useState(false)
  const [verificandoEstados, setVerificandoEstados] = useState(false)

  const verificarEstados = useCallback(async (lista: ProyectoInfo[]) => {
    try {
      setVerificandoEstados(true)
      const estadosTemp: Record<string, EstadoProyectoResponse> = {}
      await Promise.all(
        lista.map(async (p) => {
          try {
            const est = await api.getEstadoProyecto(p.id)
            estadosTemp[p.id] = est
          } catch {
            // Ignorar fallo puntual
          }
        })
      )
      setEstadosProyectos((prev) => ({ ...prev, ...estadosTemp }))
    } finally {
      setVerificandoEstados(false)
    }
  }, [])

  const cargarProyectos = useCallback(
    async (materiaFiltro?: string) => {
      if (!modoLocal) {
        setProyectos([])
        setCandidatos([])
        setCargandoProyectos(false)
        return
      }
      try {
        const mat =
          materiaFiltro ?? (materiaSeleccionada === '__todas__' ? undefined : materiaSeleccionada)
        const [resProy, resCand] = await Promise.all([
          api.getProyectos(mat).catch(() => ({ proyectos: [] })),
          api.escanearProyectos(mat).catch(() => ({ candidatos: [] })),
        ])
        const listaProyectos = resProy.proyectos || []
        setProyectos(listaProyectos)
        setCandidatos(resCand.candidatos || [])

        if (listaProyectos.length > 0) {
          verificarEstados(listaProyectos)
        }
      } catch (err) {
        console.error('Error cargando proyectos:', err)
      } finally {
        setCargandoProyectos(false)
      }
    },
    [materiaSeleccionada, verificarEstados, modoLocal]
  )

  useEffect(() => {
    let cancelado = false
    api
      .getConfig()
      .then((cfg) => {
        if (cancelado) return
        const localActivo = Boolean(cfg.modo_local)
        setModoLocal(localActivo)
        if (!localActivo) {
          setProyectos([])
          setCandidatos([])
          return undefined
        }
        const mat = materiaSeleccionada === '__todas__' ? undefined : materiaSeleccionada
        return Promise.all([
          api.getProyectos(mat).catch(() => ({ proyectos: [] })),
          api.escanearProyectos(mat).catch(() => ({ candidatos: [] })),
        ])
      })
      .then((res) => {
        if (!res || cancelado) return
        const [resProy, resCand] = res
        const listaProyectos = resProy.proyectos || []
        setProyectos(listaProyectos)
        setCandidatos(resCand.candidatos || [])
        if (listaProyectos.length > 0) {
          verificarEstados(listaProyectos)
        }
      })
      .catch((err) => {
        console.error('Error cargando proyectos:', err)
      })
      .finally(() => {
        if (!cancelado) {
          setCargandoProyectos(false)
        }
      })

    return () => {
      cancelado = true
    }
  }, [materiaSeleccionada, verificarEstados, setModoLocal])

  const handleIngestarProyecto = async (c: ProyectoCandidato) => {
    try {
      setIngestandoRuta(c.ruta)
      const res = await api.ingestarProyecto({
        materia: c.materia,
        nombre: c.nombre,
        parcial: c.parcial,
        ruta: c.ruta,
        tipo: c.tipo,
      })
      toast.success('Ficha de proyecto creada en Obsidian', {
        description: `"${res.proyecto.nombre}" (${formatTipoProyecto(res.proyecto.tipo).label}) sincronizado.`,
      })
      await cargarProyectos()
    } catch (err) {
      toast.error('No se pudo procesar el proyecto', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setIngestandoRuta(null)
    }
  }

  const handleActualizarProyecto = async (id: string, nombre: string) => {
    try {
      setActualizandoProyectoId(id)
      await api.actualizarProyecto(id)
      toast.success('Ficha técnica actualizada', {
        description: `Se detectaron cambios en disco y se actualizó la nota en Obsidian para "${nombre}".`,
      })
      await cargarProyectos()
    } catch (err) {
      toast.error('Error al actualizar el proyecto', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setActualizandoProyectoId(null)
    }
  }

  const handleVincularProyecto = async (datos: {
    ruta: string
    nombre: string
    parcial: string
  }): Promise<boolean> => {
    const materiaDestino = materiaSeleccionada !== '__todas__' ? materiaSeleccionada : ''
    if (!materiaDestino) {
      toast.error('Selecciona una asignatura', {
        description: 'Elige una asignatura específica antes de vincular una carpeta de proyecto.',
      })
      return false
    }
    try {
      setVinculandoProyecto(true)
      const res = await api.vincularProyecto({
        materia: materiaDestino,
        nombre: datos.nombre.trim(),
        parcial: datos.parcial,
        ruta: datos.ruta.trim(),
      })
      toast.success('Proyecto vinculado', {
        description: `Se analizó «${res.proyecto.nombre}» (${formatTipoProyecto(res.proyecto.tipo).label}). Ya alimenta al Tutor y Cuestionarios.`,
      })
      await cargarProyectos()
      return true
    } catch (err) {
      toast.error('No se pudo vincular el proyecto', {
        description: err instanceof Error ? err.message : String(err),
      })
      return false
    } finally {
      setVinculandoProyecto(false)
    }
  }

  const handleEliminarProyecto = async (id: string, nombre: string) => {
    const conf = await confirmar({
      titulo: `¿Desvincular el proyecto «${nombre}»?`,
      descripcion: 'Se quitará del registro de proyectos. Tu carpeta original de archivos no será modificada.',
      textoConfirmar: 'Desvincular',
      destructivo: true,
    })
    if (!conf) return

    try {
      await api.eliminarProyecto(id)
      toast.success('Proyecto desvinculado', {
        description: `"${nombre}" fue eliminado del registro de proyectos.`,
      })
      setProyectos((prev) => prev.filter((p) => p.id !== id))
    } catch (err) {
      toast.error('No se pudo desvincular el proyecto', {
        description: err instanceof Error ? err.message : String(err),
      })
    }
  }

  const proyectosFiltrados = materiaSeleccionada === '__todas__'
    ? proyectos
    : proyectos.filter((p) => esDeLaMateria(p.materia, materiaSeleccionada))

  const candidatosFiltrados = materiaSeleccionada === '__todas__'
    ? candidatos
    : candidatos.filter((c) => esDeLaMateria(c.materia, materiaSeleccionada))

  // Proyectos candidatos que aún no están en la lista de registrados
  const candidatosSinRegistrar = candidatosFiltrados.filter(
    (c) => !proyectosFiltrados.some((p) => p.ruta_origen === c.ruta || p.nombre.toLowerCase() === c.nombre.toLowerCase())
  )

  const proyectosConCambios = proyectosFiltrados.filter(
    (p) => estadosProyectos[p.id]?.estado === 'cambios_detectados'
  )

  return {
    materiaSeleccionada,
    proyectos,
    candidatosFiltrados,
    candidatosSinRegistrar,
    proyectosFiltrados,
    proyectosConCambios,
    estadosProyectos,
    cargandoProyectos,
    setCargandoProyectos,
    cargarProyectos,
    ingestandoRuta,
    handleIngestarProyecto,
    vinculandoProyecto,
    handleVincularProyecto,
    verificarEstados,
    verificandoEstados,
    actualizandoProyectoId,
    handleActualizarProyecto,
    handleEliminarProyecto,
  }
}

export type EstadoProyectos = ReturnType<typeof useProyectos>
