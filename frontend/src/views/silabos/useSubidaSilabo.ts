import type React from 'react'
import { useState } from 'react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { ClaseCronograma, MateriaItem } from '@/api/types'
import { useTareasSegundoPlano } from '@/hooks/useTareasSegundoPlano'
import { resolverMateriaSubida } from '@/lib/asignaturas'
import { ultimoTramo } from '@/lib/rutas'

function descripcion(err: unknown) {
  return { description: err instanceof Error ? err.message : String(err) }
}

/**
 * Subida de un sílabo (o borrador de la IA) y su revisión antes de guardarlo, más la pestaña y
 * el panel de subida que se muestran.
 *
 * `nombreActiva` es el nombre de la asignatura activa: el panel parte de ella. `alGuardar`
 * recarga el catálogo con la asignatura recién guardada.
 */
export function useSubidaSilabo({
  materias,
  nombreActiva,
  alGuardar,
}: {
  materias: MateriaItem[]
  nombreActiva?: string
  alGuardar: (materia: string) => Promise<void>
}) {
  const tareas = useTareasSegundoPlano()
  const hayBorradorOExtraccion = Boolean(
    tareas?.borradorSilabo?.clases.length || tareas?.silaboEnCurso?.tipo === 'extraer'
  )

  const [tabActiva, setTabActiva] = useState<'gestionar' | 'subir'>(
    hayBorradorOExtraccion ? 'subir' : 'gestionar'
  )
  const [mostrandoSubirSilabo, setMostrandoSubirSilabo] = useState(hayBorradorOExtraccion)

  const [file, setFile] = useState<File | null>(null)
  const materiaInicialBorrador =
    tareas?.borradorSilabo?.materiaSugerida || tareas?.borradorSilabo?.materiaSolicitada || ''
  const [subidaMateria, setSubidaMateria] = useState(materiaInicialBorrador)
  const [materiaSelect, setMateriaSelect] = useState(
    materiaInicialBorrador || '__nueva__'
  )
  const [isDragging, setIsDragging] = useState(false)
  const [extractingLocal, setExtractingLocal] = useState(false)
  const [saving, setSaving] = useState(false)
  const [clasesExtraidasLocal, setClasesExtraidasLocal] = useState<ClaseCronograma[]>([])
  // De dónde salen las clases que se están revisando: un sílabo subido o un borrador de la IA
  const [origenBorradorLocal, setOrigenBorradorLocal] = useState<'silabo' | 'ia'>('silabo')
  const [generandoLocal, setGenerandoLocal] = useState(false)

  const extracting = tareas ? tareas.silaboEnCurso?.tipo === 'extraer' : extractingLocal
  const generando = tareas ? tareas.silaboEnCurso?.tipo === 'generar' : generandoLocal
  const clasesExtraidas = tareas ? (tareas.borradorSilabo?.clases ?? []) : clasesExtraidasLocal
  const origenBorrador = tareas ? (tareas.borradorSilabo?.origen ?? 'silabo') : origenBorradorLocal

  // El panel de subir sílabo parte de la asignatura activa, no de «Nueva asignatura…»
  const [nombreSincronizado, setNombreSincronizado] = useState<string>()
  if (nombreActiva && nombreActiva !== nombreSincronizado && !tareas?.borradorSilabo) {
    setNombreSincronizado(nombreActiva)
    setMateriaSelect(nombreActiva)
    setSubidaMateria(nombreActiva)
  }

  // Si un borrador terminó en segundo plano mientras el usuario estaba en la vista, sincroniza destino
  const [borradorSincronizado, setBorradorSincronizado] = useState(tareas?.borradorSilabo ?? null)
  if (tareas && tareas.borradorSilabo !== borradorSincronizado) {
    setBorradorSincronizado(tareas.borradorSilabo)
    const borrador = tareas.borradorSilabo
    if (borrador && borrador.clases.length > 0) {
      const nombre = borrador.materiaSugerida || borrador.materiaSolicitada
      if (nombre) {
        const nueva = resolverMateriaSubida(materias, nombre, { materiaSelect, subidaMateria })
        setMateriaSelect(nueva.materiaSelect)
        setSubidaMateria(nueva.subidaMateria)
      }
      setMostrandoSubirSilabo(true)
    }
  }

  const validateAndSetFile = (f: File) => {
    const ext = f.name.slice(f.name.lastIndexOf('.')).toLowerCase()
    if (!['.pdf', '.docx', '.md', '.txt'].includes(ext)) {
      toast.error('Formato no soportado', {
        description: 'Por favor selecciona un archivo PDF, Word (.docx), Markdown o TXT.',
      })
      return
    }
    setFile(f)
    const base = f.name
      .replace(/\.[^/.]+$/, '')
      .replace(/SYLLABUS/gi, '')
      .replace(/[-_]/g, ' ')
      .trim()
    const nueva = resolverMateriaSubida(materias, base, { materiaSelect, subidaMateria })
    setMateriaSelect(nueva.materiaSelect)
    setSubidaMateria(nueva.subidaMateria)
    toast.info(`Archivo seleccionado: ${f.name}`)
  }

  const seleccionarMateria = (valor: string) => {
    setMateriaSelect(valor)
    setSubidaMateria(valor === '__nueva__' ? '' : valor)
  }

  const extraer = async () => {
    if (!file) {
      toast.error('Primero elige el archivo del sílabo.')
      return
    }

    if (tareas) {
      const borrador = await tareas.extraerSilabo(file, subidaMateria)
      if (borrador?.materiaSugerida) {
        const nueva = resolverMateriaSubida(materias, borrador.materiaSugerida, {
          materiaSelect,
          subidaMateria,
        })
        setMateriaSelect(nueva.materiaSelect)
        setSubidaMateria(nueva.subidaMateria)
      }
      return
    }

    try {
      setExtractingLocal(true)
      const res = await api.extraerSilabo(file, subidaMateria)
      if (res.materia) {
        const nueva = resolverMateriaSubida(materias, res.materia, {
          materiaSelect,
          subidaMateria,
        })
        setMateriaSelect(nueva.materiaSelect)
        setSubidaMateria(nueva.subidaMateria)
      }
      setClasesExtraidasLocal(res.datos.clases || [])
      setOrigenBorradorLocal('silabo')
      toast.success('Clases extraídas', {
        description: `Se estructuraron ${res.datos.clases?.length || 0} sesiones de clase.`,
      })
    } catch (err) {
      toast.error('No pude leer el sílabo', descripcion(err))
    } finally {
      setExtractingLocal(false)
    }
  }

  const generarConIA = async () => {
    const nombre = nombreActiva
    if (!nombre || generando) return

    if (tareas) {
      const borrador = await tareas.generarCronogramaIA(nombre)
      if (borrador) {
        setFile(null)
        setMateriaSelect(nombre)
        setSubidaMateria(nombre)
        setMostrandoSubirSilabo(true)
      }
      return
    }

    try {
      setGenerandoLocal(true)
      const res = await api.generarCronograma(nombre)
      const clases = res.datos.clases || []
      setClasesExtraidasLocal(clases)
      setOrigenBorradorLocal('ia')
      setFile(null)
      setMateriaSelect(nombre)
      setSubidaMateria(nombre)
      setMostrandoSubirSilabo(true) // abre la pantalla de revisión, con las clases ya cargadas
      toast.success('Borrador generado', {
        description: `${clases.length} clases de introducción. Revísalas antes de guardar.`,
      })
    } catch (err) {
      toast.error('No pude generar las clases', descripcion(err))
    } finally {
      setGenerandoLocal(false)
    }
  }

  const guardar = async () => {
    if (!subidaMateria.trim()) {
      toast.error('Escribe el nombre de la asignatura.')
      return
    }
    if (clasesExtraidas.length === 0) {
      toast.error('No hay clases para guardar.')
      return
    }

    try {
      setSaving(true)
      const res = await api.guardarSilabo(subidaMateria.trim(), clasesExtraidas)
      toast.success('Cronograma guardado', {
        description: `Guardado en ${ultimoTramo(res.ruta)}`,
      })
      if (tareas) {
        tareas.limpiarBorradorSilabo()
      } else {
        setClasesExtraidasLocal([])
        setOrigenBorradorLocal('silabo')
      }
      setFile(null)
      setMostrandoSubirSilabo(false)
      await alGuardar(subidaMateria.trim())
      setTabActiva('gestionar')
    } catch (err) {
      toast.error('No pude guardar el cronograma', descripcion(err))
    } finally {
      setSaving(false)
    }
  }

  const actualizarClase = (idx: number, campos: Partial<ClaseCronograma>) => {
    const actualizar = (prev: ClaseCronograma[]) =>
      prev.map((c, i) => (i === idx ? { ...c, ...campos } : c))
    if (tareas) tareas.actualizarBorradorSilabo(actualizar)
    else setClasesExtraidasLocal(actualizar)
  }

  const quitarClase = (idx: number) => {
    const filtrar = (prev: ClaseCronograma[]) => prev.filter((_, i) => i !== idx)
    if (tareas) tareas.actualizarBorradorSilabo(filtrar)
    else setClasesExtraidasLocal(filtrar)
  }

  return {
    vista: {
      tab: tabActiva,
      panelAbierto: mostrandoSubirSilabo,
      irAGestionar: () => {
        setTabActiva('gestionar')
        setMostrandoSubirSilabo(false)
      },
      irASubir: () => {
        setTabActiva('subir')
        setMostrandoSubirSilabo(true)
      },
      abrirPanel: () => setMostrandoSubirSilabo(true),
      alternarPanel: () => setMostrandoSubirSilabo(!mostrandoSubirSilabo),
    },
    archivo: {
      file,
      arrastrando: isDragging,
      onDragOver: (e: React.DragEvent) => {
        e.preventDefault()
        setIsDragging(true)
      },
      onDragLeave: () => setIsDragging(false),
      onDrop: (e: React.DragEvent) => {
        e.preventDefault()
        setIsDragging(false)
        if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
          validateAndSetFile(e.dataTransfer.files[0])
        }
      },
      onFileInput: (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files && e.target.files.length > 0) {
          validateAndSetFile(e.target.files[0])
        }
      },
    },
    destino: {
      materias,
      seleccion: materiaSelect,
      seleccionar: seleccionarMateria,
      nombre: subidaMateria,
      setNombre: setSubidaMateria,
    },
    extraccion: { extrayendo: extracting, extraer },
    generacion: { generando, generar: generarConIA },
    revision: {
      clases: clasesExtraidas,
      origen: origenBorrador,
      actualizarClase,
      quitarClase,
      guardando: saving,
      guardar,
    },
  }
}

export type SubidaSilabo = ReturnType<typeof useSubidaSilabo>
