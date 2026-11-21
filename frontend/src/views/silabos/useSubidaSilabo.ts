import type React from 'react'
import { useState } from 'react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { ClaseCronograma, MateriaItem } from '@/api/types'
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
  const [tabActiva, setTabActiva] = useState<'gestionar' | 'subir'>('gestionar')
  const [mostrandoSubirSilabo, setMostrandoSubirSilabo] = useState(false)

  const [file, setFile] = useState<File | null>(null)
  const [subidaMateria, setSubidaMateria] = useState('')
  const [materiaSelect, setMateriaSelect] = useState('__nueva__')
  const [isDragging, setIsDragging] = useState(false)
  const [extracting, setExtracting] = useState(false)
  const [saving, setSaving] = useState(false)
  const [clasesExtraidas, setClasesExtraidas] = useState<ClaseCronograma[]>([])
  // De dónde salen las clases que se están revisando: un sílabo subido o un borrador de la IA
  const [origenBorrador, setOrigenBorrador] = useState<'silabo' | 'ia'>('silabo')
  const [generando, setGenerando] = useState(false)

  // El panel de subir sílabo parte de la asignatura activa, no de «Nueva asignatura…»
  const [nombreSincronizado, setNombreSincronizado] = useState<string>()
  if (nombreActiva && nombreActiva !== nombreSincronizado) {
    setNombreSincronizado(nombreActiva)
    setMateriaSelect(nombreActiva)
    setSubidaMateria(nombreActiva)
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

    try {
      setExtracting(true)
      const res = await api.extraerSilabo(file, subidaMateria)
      if (res.materia) {
        const nueva = resolverMateriaSubida(materias, res.materia, {
          materiaSelect,
          subidaMateria,
        })
        setMateriaSelect(nueva.materiaSelect)
        setSubidaMateria(nueva.subidaMateria)
      }
      setClasesExtraidas(res.datos.clases || [])
      setOrigenBorrador('silabo')
      toast.success('Clases extraídas', {
        description: `Se estructuraron ${res.datos.clases?.length || 0} sesiones de clase.`,
      })
    } catch (err) {
      toast.error('No pude leer el sílabo', descripcion(err))
    } finally {
      setExtracting(false)
    }
  }

  const generarConIA = async () => {
    const nombre = nombreActiva
    if (!nombre || generando) return
    try {
      setGenerando(true)
      const res = await api.generarCronograma(nombre)
      const clases = res.datos.clases || []
      setClasesExtraidas(clases)
      setOrigenBorrador('ia')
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
      setGenerando(false)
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

    // Guardar sustituye el cronograma entero: si la asignatura ya tiene clases, se pregunta antes
    const nombre = subidaMateria.trim()
    let existentes = 0
    try {
      existentes = (await api.getCronogramaMateria(nombre)).clases?.length || 0
    } catch {
      existentes = 0 // asignatura nueva o sin cronograma
    }
    if (
      existentes > 0 &&
      !window.confirm(
        `«${nombre}» ya tiene ${existentes} ${existentes === 1 ? 'clase' : 'clases'} en su ` +
          `cronograma.\n\nAl guardar se sustituyen por las ${clasesExtraidas.length} nuevas y se ` +
          'pierde lo que hayas marcado en ellas (por ejemplo, las clases completadas). ¿Continuar?'
      )
    ) {
      return
    }

    try {
      setSaving(true)
      const res = await api.guardarSilabo(subidaMateria.trim(), clasesExtraidas)
      toast.success('Cronograma guardado', {
        description: `Guardado en ${ultimoTramo(res.ruta)}`,
      })
      setClasesExtraidas([])
      setOrigenBorrador('silabo')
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

  const actualizarClase = (idx: number, campos: Partial<ClaseCronograma>) =>
    setClasesExtraidas((prev) => prev.map((c, i) => (i === idx ? { ...c, ...campos } : c)))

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
      quitarClase: (idx: number) =>
        setClasesExtraidas((prev) => prev.filter((_, i) => i !== idx)),
      guardando: saving,
      guardar,
    },
  }
}

export type SubidaSilabo = ReturnType<typeof useSubidaSilabo>
