import type React from 'react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { ClaseCronograma, MateriaItem } from '@/api/types'
import { buscarMateriaPorClave, resolverMateriaSubida } from '@/lib/asignaturas'
import { ultimoTramo } from '@/lib/rutas'
import { useCronogramaAsignatura } from './useCronogramaAsignatura'

/**
 * Estado y acciones de la vista de cronogramas y sílabos: catálogo de asignaturas, asignatura
 * activa (propia o la que elige el padre si está embebida), subida y revisión de sílabos.
 * Las clases y parciales de la asignatura activa viven en `useCronogramaAsignatura`.
 */
export function useSilabos({
  embebido = false,
  materiaActivaSlug,
  onRecargarCatalogo,
}: {
  embebido?: boolean
  materiaActivaSlug?: string
  onRecargarCatalogo?: (seleccionar?: string) => Promise<void>
}) {
  const [tabActiva, setTabActiva] = useState<'gestionar' | 'subir'>('gestionar')
  const [mostrandoSubirSilabo, setMostrandoSubirSilabo] = useState(false)

  // Catálogo de asignaturas
  const [materias, setMaterias] = useState<MateriaItem[]>([])
  const [internalMateriaActiva, setMateriaActiva] = useState<string>('')
  const materiaActiva = materiaActivaSlug || internalMateriaActiva

  // Renombrar y crear asignatura
  const [renombrando, setRenombrando] = useState(false)
  const [nuevoNombreMateria, setNuevoNombreMateria] = useState('')
  const [creandoMateria, setCreandoMateria] = useState(false)
  const [nombreNuevaMateria, setNombreNuevaMateria] = useState('')
  const [recarga, setRecarga] = useState(0)

  const cronograma = useCronogramaAsignatura(materiaActiva, recarga)
  const {
    setClasesCronograma,
    setCargandoClases,
    setParciales,
    setEditandoParciales,
    setClaseEnEdicion,
    setMostrandoNuevaClase,
  } = cronograma

  // Subida de sílabo nuevo (extracción)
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

  const cargarCatalogo = useCallback(async (seleccionar?: string) => {
    try {
      const res = await api.getMaterias()
      const lista: MateriaItem[] = res.catalogo && res.catalogo.length > 0
        ? res.catalogo
        : (res.materias || []).map((m) => ({ slug: m.toLowerCase().replace(/\s+/g, '-'), nombre: m }))

      setMaterias(lista)
      if (lista.length > 0) {
        let destino = ''
        if (seleccionar) {
          const coincidencia = buscarMateriaPorClave(lista, seleccionar)
          if (coincidencia) {
            destino = coincidencia.slug
          }
        }
        if (!destino && materiaActiva) {
          const coincideActiva = lista.find((m) => m.slug === materiaActiva)
          if (coincideActiva) {
            destino = materiaActiva
          }
        }
        if (!destino) {
          destino = lista[0].slug
        }
        setMateriaActiva(destino)
        const activaObj = lista.find((m) => m.slug === destino)
        if (activaObj) {
          setMateriaSelect((prev) => (prev === '__nueva__' ? activaObj.nombre : prev))
          setSubidaMateria((prev) => (prev ? prev : activaObj.nombre))
        }
        setCargandoClases(true)
        setRecarga((r) => r + 1)
      } else {
        setMateriaActiva('')
        setCargandoClases(false)
        setClasesCronograma([])
        setParciales([])
      }
    } catch (err) {
      toast.error('No pude cargar las asignaturas', {
        description: err instanceof Error ? err.message : String(err),
      })
      setCargandoClases(false)
    }
  }, [materiaActiva, setCargandoClases, setClasesCronograma, setParciales])

  const cambiarMateria = (slug: string) => {
    if (slug === materiaActiva) return
    setMateriaActiva(slug)
    setCargandoClases(true)
    setRenombrando(false)
    setClaseEnEdicion(null)
    setMostrandoNuevaClase(false)
    setEditandoParciales(false)
  }

  useEffect(() => {
    api
      .getMaterias()
      .then((res) => {
        const lista: MateriaItem[] =
          res.catalogo && res.catalogo.length > 0
            ? res.catalogo
            : (res.materias || []).map((m) => ({ slug: m.toLowerCase().replace(/\s+/g, '-'), nombre: m }))
        setMaterias(lista)
        if (lista.length > 0) {
          setMateriaActiva(lista[0].slug)
          setCargandoClases(true)
        } else {
          setCargandoClases(false)
        }
      })
      .catch((err) => {
        toast.error('No pude cargar las asignaturas', {
          description: err instanceof Error ? err.message : String(err),
        })
        setCargandoClases(false)
      })
  }, [setCargandoClases])

  // --- Handlers Materia ---
  const handleRenombrarMateria = async () => {
    if (!nuevoNombreMateria.trim()) {
      toast.error('El nombre no puede estar vacío.')
      return
    }
    try {
      await api.renombrarMateria(materiaActiva, nuevoNombreMateria.trim())
      toast.success('Asignatura renombrada')
      setRenombrando(false)
      await cargarCatalogo(materiaActiva)
    } catch (err) {
      toast.error('No se pudo renombrar', {
        description: err instanceof Error ? err.message : String(err),
      })
    }
  }

  const handleCrearMateria = async () => {
    if (!nombreNuevaMateria.trim()) {
      toast.error('Escribe el nombre de la asignatura.')
      return
    }
    try {
      await api.createMateria(nombreNuevaMateria.trim())
      toast.success('Asignatura añadida')
      setNombreNuevaMateria('')
      setCreandoMateria(false)
      await cargarCatalogo()
    } catch (err) {
      toast.error('No se pudo crear la asignatura', {
        description: err instanceof Error ? err.message : String(err),
      })
    }
  }

  const handleEliminarMateria = async () => {
    const mObj = materias.find((m) => m.slug === materiaActiva)
    const nombre = mObj?.nombre || materiaActiva
    if (
      !window.confirm(
        `¿Eliminar la asignatura "${nombre}"?\n\n` +
        `Esto eliminará permanentemente su cronograma y desvinculará sus materiales registrados.`
      )
    ) {
      return
    }

    try {
      await api.eliminarMateria(materiaActiva)
      toast.success(`Asignatura "${nombre}" eliminada`)
      await cargarCatalogo()
      if (onRecargarCatalogo) {
        await onRecargarCatalogo()
      }
    } catch (err) {
      toast.error('No se pudo eliminar la asignatura', {
        description: err instanceof Error ? err.message : String(err),
      })
    }
  }

  const handleEliminarCronograma = async () => {
    const mObj = materias.find((m) => m.slug === materiaActiva)
    const nombre = mObj?.nombre || materiaActiva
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
      toast.error('No se pudo vaciar el cronograma', {
        description: err instanceof Error ? err.message : String(err),
      })
    }
  }
  // --- Handlers Subida y Extracción de Sílabos ---
  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(true)
  }

  const handleDragLeave = () => {
    setIsDragging(false)
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      validateAndSetFile(e.dataTransfer.files[0])
    }
  }


  const handleSelectMateriaSubida = (valor: string) => {
    setMateriaSelect(valor)
    if (valor === '__nueva__') {
      setSubidaMateria('')
    } else {
      setSubidaMateria(valor)
    }
  }

  const handleFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      validateAndSetFile(e.target.files[0])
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

  const handleExtraer = async () => {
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
      toast.error('No pude leer el sílabo', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setExtracting(false)
    }
  }

  const handleGenerarConIA = async () => {
    const nombre = materiaSeleccionadaObj?.nombre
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
      toast.error('No pude generar las clases', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setGenerando(false)
    }
  }

  const handleGuardarSilaboExtraido = async () => {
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
      setClasesExtraidas([])
      setOrigenBorrador('silabo')
      setFile(null)
      setMostrandoSubirSilabo(false)
      await cargarCatalogo(subidaMateria.trim())
      if (onRecargarCatalogo) {
        await onRecargarCatalogo(subidaMateria.trim())
      }
      setTabActiva('gestionar')
    } catch (err) {
      toast.error('No pude guardar el cronograma', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setSaving(false)
    }
  }

  const materiaSeleccionadaObj = materias.find((m) => m.slug === materiaActiva)

  // Embebido, la asignatura activa la elige el padre: si es una recién creada que este panel
  // aún no conoce, se recarga el catálogo (una vez por asignatura) para no quedar en blanco.
  const catalogoPedidoPara = useRef('')
  useEffect(() => {
    if (!embebido || !materiaActivaSlug || materias.some((m) => m.slug === materiaActivaSlug)) return
    if (catalogoPedidoPara.current === materiaActivaSlug) return
    catalogoPedidoPara.current = materiaActivaSlug
    void cargarCatalogo(materiaActivaSlug)
  }, [embebido, materiaActivaSlug, materias, cargarCatalogo])

  // El panel de subir sílabo parte de la asignatura activa, no de «Nueva asignatura…»
  const nombreActiva = materiaSeleccionadaObj?.nombre
  const [nombreSincronizado, setNombreSincronizado] = useState<string>()
  if (nombreActiva && nombreActiva !== nombreSincronizado) {
    setNombreSincronizado(nombreActiva)
    setMateriaSelect(nombreActiva)
    setSubidaMateria(nombreActiva)
  }

  return {
    ...cronograma,
    tabActiva,
    setTabActiva,
    mostrandoSubirSilabo,
    setMostrandoSubirSilabo,
    materias,
    materiaActiva,
    renombrando,
    setRenombrando,
    nuevoNombreMateria,
    setNuevoNombreMateria,
    creandoMateria,
    setCreandoMateria,
    nombreNuevaMateria,
    setNombreNuevaMateria,
    file,
    subidaMateria,
    setSubidaMateria,
    materiaSelect,
    isDragging,
    extracting,
    saving,
    clasesExtraidas,
    setClasesExtraidas,
    origenBorrador,
    generando,
    cambiarMateria,
    handleRenombrarMateria,
    handleCrearMateria,
    handleEliminarMateria,
    handleEliminarCronograma,
    handleDragOver,
    handleDragLeave,
    handleDrop,
    handleSelectMateriaSubida,
    handleFileInput,
    handleExtraer,
    handleGenerarConIA,
    handleGuardarSilaboExtraido,
    materiaSeleccionadaObj,
  }
}

export type EstadoSilabos = ReturnType<typeof useSilabos>
