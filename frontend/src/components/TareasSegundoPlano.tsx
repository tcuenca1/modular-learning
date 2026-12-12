import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { ClaseCronograma, Guia } from '@/api/types'
import {
  TareasSegundoPlanoContext,
  useTareasSegundoPlano,
  type BorradorSilabo,
  type ContextoTareasSegundoPlano,
  type EstadoClaseGuia,
  type EstadoQuizActivo,
  type ModoQuiz,
  type ProgresoSubidaMaterial,
  type QuizGenerando,
  type SilaboEnCurso,
  type TipoAlertaTarea,
} from '@/hooks/useTareasSegundoPlano'
import { ErrorAPI } from '@/lib/errores'
import {
  EXTENSIONES_MATERIAL,
  agregarArchivosACola,
  quitarArchivoDeCola,
  type ArchivoEnCola,
} from '@/lib/material'

const QUIZ_VACIO: EstadoQuizActivo = {
  quizId: null,
  preguntas: [],
  respuestasUsuario: {},
  comprobadas: {},
  preguntaActual: 0,
  resultado: null,
  errorMensaje: null,
}

/**
 * Mantiene en ejecución las tareas largas (subida múltiple de material, guías offline,
 * lectura/generación de sílabos y generación de cuestionarios) aunque el estudiante cambie
 * de pestaña o navegue a otra sección de la aplicación.
 */
export function TareasSegundoPlanoProvider({ children }: { children: ReactNode }) {
  const navigate = useNavigate()
  const location = useLocation()
  const ubicacionRef = useRef({ pathname: location.pathname, search: location.search })
  const [alertasListas, setAlertasListas] = useState<Set<TipoAlertaTarea>>(() => new Set())

  useEffect(() => {
    ubicacionRef.current = { pathname: location.pathname, search: location.search }
    const params = new URLSearchParams(location.search)
    const tab = params.get('tab')
    queueMicrotask(() => {
      setAlertasListas((prev) => {
        if (prev.size === 0) return prev
        const siguiente = new Set(prev)
        if (location.pathname === '/estudiar' && tab === 'guia') siguiente.delete('guia')
        if (location.pathname === '/estudiar' && tab === 'repaso') siguiente.delete('repaso')
        if (location.pathname === '/asignaturas' && tab === 'material') siguiente.delete('material')
        if (location.pathname === '/asignaturas' && tab !== 'material') siguiente.delete('silabo')
        return siguiente.size === prev.size ? prev : siguiente
      })
    })
  }, [location.pathname, location.search])

  const marcarAlertaSiFuera = useCallback((tipo: TipoAlertaTarea) => {
    const { pathname, search } = ubicacionRef.current
    const tab = new URLSearchParams(search).get('tab')
    const yaViendo =
      (tipo === 'guia' && pathname === '/estudiar' && tab === 'guia') ||
      (tipo === 'repaso' && pathname === '/estudiar' && tab === 'repaso') ||
      (tipo === 'material' && pathname === '/asignaturas' && tab === 'material') ||
      (tipo === 'silabo' && pathname === '/asignaturas' && tab !== 'material')
    if (yaViendo) return
    setAlertasListas((prev) => {
      if (prev.has(tipo)) return prev
      const siguiente = new Set(prev)
      siguiente.add(tipo)
      return siguiente
    })
  }, [])
  // --- Subida múltiple de material ---
  const [colaSubida, setColaSubida] = useState<ArchivoEnCola[]>([])
  const [uploadTipo, setUploadTipo] = useState('material_complementario')
  const [uploadAlcance, setUploadAlcance] = useState<'automatico' | 'toda_la_asignatura'>(
    'automatico'
  )
  const [subiendoMaterial, setSubiendoMaterial] = useState(false)
  const [progresoSubida, setProgresoSubida] = useState<ProgresoSubidaMaterial | null>(null)
  const [versionMaterial, setVersionMaterial] = useState(0)
  const cancelarSubidaRef = useRef(false)
  const colaRef = useRef<ArchivoEnCola[]>(colaSubida)
  useEffect(() => {
    colaRef.current = colaSubida
  }, [colaSubida])

  const agregarArchivos = useCallback((lista: FileList | File[] | null) => {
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
  }, [])

  const quitarArchivo = useCallback((id: string) => {
    setColaSubida((prev) => quitarArchivoDeCola(prev, id))
  }, [])

  const limpiarCola = useCallback(() => {
    setColaSubida([])
  }, [])

  const detenerSubida = useCallback(() => {
    cancelarSubidaRef.current = true
  }, [])

  const subirCola = useCallback(
    async (materiaDestino: string, soloFallidos = false) => {
      if (!materiaDestino) {
        toast.error('Selecciona una asignatura arriba antes de subir material.')
        return
      }
      const visibles = colaRef.current.filter(
        (item) => item.estado !== 'ok' || item.materia === materiaDestino
      )
      const objetivos = visibles.filter((item) =>
        soloFallidos ? item.estado === 'error' : item.estado === 'pendiente'
      )
      if (objetivos.length === 0) {
        toast.error('Agrega al menos un archivo para subir.')
        return
      }

      cancelarSubidaRef.current = false
      setSubiendoMaterial(true)
      let exitosos = 0
      let fallidos = 0
      let detenido = false

      for (let i = 0; i < objetivos.length; i++) {
        if (cancelarSubidaRef.current) {
          detenido = true
          break
        }
        const actual = objetivos[i]
        setProgresoSubida({
          actual: i + 1,
          total: objetivos.length,
          nombre: actual.file.name,
          materia: materiaDestino,
        })
        setColaSubida((prev) =>
          prev.map((item) =>
            item.id === actual.id ? { ...item, estado: 'procesando', error: undefined } : item
          )
        )

        try {
          const res = await api.ingestarArchivo(actual.file, materiaDestino, uploadTipo, {
            alcance: uploadAlcance,
          })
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

      setSubiendoMaterial(false)
      setProgresoSubida(null)
      setVersionMaterial((v) => v + 1)

      if (detenido) {
        toast.info('Subida detenida', {
          description: `Procesados: ${exitosos} exitosos, ${fallidos} con error.`,
        })
      } else if (fallidos === 0) {
        marcarAlertaSiFuera('material')
        toast.success(exitosos === 1 ? 'Nota creada' : `${exitosos} notas creadas`, {
          description: `Material incorporado en ${materiaDestino}.`,
          action: {
            label: 'Ver material',
            onClick: () => navigate('/asignaturas?tab=material'),
          },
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
    },
    [marcarAlertaSiFuera, navigate, uploadTipo, uploadAlcance]
  )

  const forzarArchivo = useCallback(
    async (materiaDestino: string, id: string) => {
      if (!materiaDestino || subiendoMaterial) return
      const objetivo = colaRef.current.find((item) => item.id === id)
      if (!objetivo) return
      setSubiendoMaterial(true)
      setProgresoSubida({
        actual: 1,
        total: 1,
        nombre: objetivo.file.name,
        materia: materiaDestino,
      })
      setColaSubida((prev) =>
        prev.map((item) =>
          item.id === id ? { ...item, estado: 'procesando', error: undefined, duplicado: false } : item
        )
      )
      try {
        const res = await api.ingestarArchivo(objetivo.file, materiaDestino, uploadTipo, {
          forzar: true,
          alcance: uploadAlcance,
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
        setVersionMaterial((v) => v + 1)
      } catch (err) {
        const msg = err instanceof Error ? err.message : String(err)
        setColaSubida((prev) =>
          prev.map((item) => (item.id === id ? { ...item, estado: 'error', error: msg } : item))
        )
        toast.error('No se pudo procesar el archivo', { description: msg })
      } finally {
        setSubiendoMaterial(false)
        setProgresoSubida(null)
      }
    },
    [subiendoMaterial, uploadTipo, uploadAlcance]
  )

  // --- Generación de guías offline ---
  const [guiaEnCurso, setGuiaEnCurso] = useState<Guia | null>(null)
  const [estadosGuia, setEstadosGuia] = useState<EstadoClaseGuia[]>([])
  const [versionGuias, setVersionGuias] = useState(0)
  const guiaRef = useRef<Guia | null>(null)
  const estadosGuiaRef = useRef<EstadoClaseGuia[]>([])
  useEffect(() => {
    guiaRef.current = guiaEnCurso
  }, [guiaEnCurso])
  useEffect(() => {
    estadosGuiaRef.current = estadosGuia
  }, [estadosGuia])

  const generarClasesGuia = useCallback(
    async (g: Guia, indices: number[]) => {
      let fallos = 0
      for (const i of indices) {
        setEstadosGuia((prev) => prev.map((e, j) => (j === i ? 'generando' : e)))
        try {
          await api.generarClaseGuia(g.id, i)
          setEstadosGuia((prev) => prev.map((e, j) => (j === i ? 'lista' : e)))
        } catch (err) {
          fallos++
          setEstadosGuia((prev) => prev.map((e, j) => (j === i ? 'error' : e)))
          toast.error(`No pude escribir «${g.clases[i].tema}»`, {
            description: err instanceof Error ? err.message : String(err),
          })
        }
      }
      setVersionGuias((v) => v + 1)
      if (indices.length > 0 && fallos === 0) {
        marcarAlertaSiFuera('guia')
        toast.success('Tu guía está lista', {
          description: `Guía de ${g.materia} generada (${g.clases.length} clases).`,
          action: {
            label: 'Abrir guía',
            onClick: () => navigate('/estudiar?tab=guia'),
          },
        })
      }
    },
    [marcarAlertaSiFuera, navigate]
  )

  const iniciarGuia = useCallback(
    (g: Guia) => {
      const iniciales = g.clases.map((c): EstadoClaseGuia => (c.contenido ? 'lista' : 'espera'))
      setGuiaEnCurso(g)
      setEstadosGuia(iniciales)
      void generarClasesGuia(
        g,
        iniciales.flatMap((e, i) => (e === 'lista' ? [] : [i]))
      )
    },
    [generarClasesGuia]
  )

  const reintentarGuia = useCallback(() => {
    const actual = guiaRef.current
    if (!actual) return
    const fallidas = estadosGuiaRef.current.flatMap((e, i) => (e === 'error' ? [i] : []))
    if (fallidas.length === 0) return
    void generarClasesGuia(actual, fallidas)
  }, [generarClasesGuia])

  const limpiarGuia = useCallback(() => {
    setGuiaEnCurso(null)
    setEstadosGuia([])
  }, [])

  const generandoGuia = estadosGuia.includes('generando')

  // --- Lectura y generación de sílabos / cronogramas con IA ---
  const [silaboEnCurso, setSilaboEnCurso] = useState<SilaboEnCurso | null>(null)
  const [borradorSilabo, setBorradorSilabo] = useState<BorradorSilabo | null>(null)

  const extraerSilabo = useCallback(async (file: File, materia: string) => {
    setSilaboEnCurso({ tipo: 'extraer', etiqueta: file.name, materia: materia || undefined })
    try {
      const res = await api.extraerSilabo(file, materia)
      const borrador: BorradorSilabo = {
        clases: res.datos.clases || [],
        origen: 'silabo',
        materiaSugerida: res.materia || undefined,
        materiaSolicitada: materia || undefined,
      }
      setBorradorSilabo(borrador)
      marcarAlertaSiFuera('silabo')
      toast.success('Clases extraídas', {
        description: `Se estructuraron ${borrador.clases.length} sesiones de clase.`,
        action: {
          label: 'Revisar clases',
          onClick: () => navigate('/asignaturas'),
        },
      })
      return borrador
    } catch (err) {
      toast.error('No pude leer el sílabo', {
        description: err instanceof Error ? err.message : String(err),
      })
      return null
    } finally {
      setSilaboEnCurso(null)
    }
  }, [marcarAlertaSiFuera, navigate])

  const generarCronogramaIA = useCallback(async (materia: string) => {
    setSilaboEnCurso({ tipo: 'generar', etiqueta: materia, materia })
    try {
      const res = await api.generarCronograma(materia)
      const borrador: BorradorSilabo = {
        clases: res.datos.clases || [],
        origen: 'ia',
        materiaSugerida: materia,
        materiaSolicitada: materia,
      }
      setBorradorSilabo(borrador)
      marcarAlertaSiFuera('silabo')
      toast.success('Borrador generado', {
        description: `${borrador.clases.length} clases de introducción. Revísalas antes de guardar.`,
        action: {
          label: 'Revisar clases',
          onClick: () => navigate('/asignaturas'),
        },
      })
      return borrador
    } catch (err) {
      toast.error('No pude generar las clases', {
        description: err instanceof Error ? err.message : String(err),
      })
      return null
    } finally {
      setSilaboEnCurso(null)
    }
  }, [marcarAlertaSiFuera, navigate])

  const actualizarBorradorSilabo = useCallback(
    (updater: (prev: ClaseCronograma[]) => ClaseCronograma[]) => {
      setBorradorSilabo((prev) => (prev ? { ...prev, clases: updater(prev.clases) } : prev))
    },
    []
  )

  const limpiarBorradorSilabo = useCallback(() => {
    setBorradorSilabo(null)
  }, [])

  // --- Generación y estado de cuestionarios (Repaso) ---
  const [quizGenerando, setQuizGenerando] = useState<QuizGenerando | null>(null)
  const [quizActivo, setQuizActivo] = useState<EstadoQuizActivo>(QUIZ_VACIO)

  const generarQuiz = useCallback(
    async (modo: ModoQuiz, opciones: { materia?: string; cantidad?: number }) => {
      const materia = opciones.materia ?? ''
      const cantidad = opciones.cantidad ?? 3
      setQuizGenerando({ modo, materia, cantidad })
      setQuizActivo({
        quizId: null,
        preguntas: [],
        respuestasUsuario: {},
        comprobadas: {},
        preguntaActual: 0,
        resultado: null,
        errorMensaje: null,
      })
      try {
        const res =
          modo === 'vencidas'
            ? await api.repasoPendiente(materia || undefined)
            : await api.generarQuiz({ materia: materia || undefined, cantidad })
        setQuizActivo({
          quizId: res.quiz_id,
          preguntas: res.preguntas,
          respuestasUsuario: {},
          comprobadas: {},
          preguntaActual: 0,
          resultado: null,
          errorMensaje: null,
        })
        marcarAlertaSiFuera('repaso')
        toast.success('Tu quiz está listo', {
          description:
            modo === 'vencidas'
              ? `${res.preguntas.length} preguntas que tocaba volver a ver hoy.`
              : `${res.preguntas.length} preguntas sobre ${materia || 'lo que ya estudiaste'}.`,
          action: {
            label: 'Abrir quiz',
            onClick: () => navigate('/estudiar?tab=repaso'),
          },
        })
      } catch (err) {
        const msg = err instanceof Error ? err.message : String(err)
        setQuizActivo((prev) => ({ ...prev, errorMensaje: msg }))
        toast.error('No pude preparar el repaso', { description: msg })
      } finally {
        setQuizGenerando(null)
      }
    },
    [marcarAlertaSiFuera, navigate]
  )

  const actualizarQuizActivo = useCallback(
    (updater: (prev: EstadoQuizActivo) => EstadoQuizActivo) => {
      setQuizActivo(updater)
    },
    []
  )

  const limpiarQuizActivo = useCallback(() => {
    setQuizActivo(QUIZ_VACIO)
  }, [])

  const valor = useMemo<ContextoTareasSegundoPlano>(
    () => ({
      colaSubida,
      uploadTipo,
      setUploadTipo,
      uploadAlcance,
      setUploadAlcance,
      subiendoMaterial,
      progresoSubida,
      versionMaterial,
      agregarArchivos,
      quitarArchivo,
      limpiarCola,
      detenerSubida,
      subirCola,
      forzarArchivo,
      guiaEnCurso,
      estadosGuia,
      generandoGuia,
      versionGuias,
      iniciarGuia,
      reintentarGuia,
      limpiarGuia,
      silaboEnCurso,
      borradorSilabo,
      extraerSilabo,
      generarCronogramaIA,
      actualizarBorradorSilabo,
      limpiarBorradorSilabo,
      quizGenerando,
      quizActivo,
      generarQuiz,
      actualizarQuizActivo,
      limpiarQuizActivo,
      alertasListas,
    }),
    [
      colaSubida,
      uploadTipo,
      uploadAlcance,
      subiendoMaterial,
      progresoSubida,
      versionMaterial,
      agregarArchivos,
      quitarArchivo,
      limpiarCola,
      detenerSubida,
      subirCola,
      forzarArchivo,
      guiaEnCurso,
      estadosGuia,
      generandoGuia,
      versionGuias,
      iniciarGuia,
      reintentarGuia,
      limpiarGuia,
      silaboEnCurso,
      borradorSilabo,
      extraerSilabo,
      generarCronogramaIA,
      actualizarBorradorSilabo,
      limpiarBorradorSilabo,
      quizGenerando,
      quizActivo,
      generarQuiz,
      actualizarQuizActivo,
      limpiarQuizActivo,
      alertasListas,
    ]
  )

  return (
    <TareasSegundoPlanoContext.Provider value={valor}>
      {children}
    </TareasSegundoPlanoContext.Provider>
  )
}

/** Indicador discreto en la parte superior cuando hay procesos largos corriendo en segundo plano. */
export function BarraTareasSegundoPlano() {
  const ctx = useTareasSegundoPlano()
  if (!ctx) return null
  const {
    subiendoMaterial,
    progresoSubida,
    generandoGuia,
    guiaEnCurso,
    estadosGuia,
    silaboEnCurso,
    quizGenerando,
  } = ctx
  if (!subiendoMaterial && !generandoGuia && !silaboEnCurso && !quizGenerando) return null

  const clasesListas = estadosGuia.filter((e) => e === 'lista').length
  const totalClases = guiaEnCurso?.clases.length ?? 0

  return (
    <div
      role="status"
      aria-live="polite"
      className="mb-6 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-indigo-200 bg-indigo-50/70 px-4 py-2.5 text-xs text-indigo-950 dark:border-indigo-900 dark:bg-indigo-950/40 dark:text-indigo-200"
    >
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5">
        {subiendoMaterial && progresoSubida && (
          <span className="inline-flex items-center gap-2">
            <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent dark:border-indigo-400" />
            <span>
              Subiendo material ({progresoSubida.actual}/{progresoSubida.total}):{' '}
              <strong>{progresoSubida.nombre}</strong>
            </span>
            <Link
              to="/asignaturas?tab=material"
              className="font-medium underline underline-offset-2 hover:text-indigo-700 dark:hover:text-indigo-100"
            >
              Ver
            </Link>
          </span>
        )}
        {generandoGuia && guiaEnCurso && (
          <span className="inline-flex items-center gap-2">
            <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent dark:border-indigo-400" />
            <span>
              Generando guía de <strong>{guiaEnCurso.materia}</strong> ({clasesListas}/{totalClases}{' '}
              clases)…
            </span>
            <Link
              to="/estudiar?tab=guia"
              className="font-medium underline underline-offset-2 hover:text-indigo-700 dark:hover:text-indigo-100"
            >
              Ver
            </Link>
          </span>
        )}
        {silaboEnCurso && (
          <span className="inline-flex items-center gap-2">
            <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent dark:border-indigo-400" />
            <span>
              {silaboEnCurso.tipo === 'extraer' ? 'Leyendo sílabo' : 'Generando cronograma de'}{' '}
              <strong>{silaboEnCurso.etiqueta}</strong>…
            </span>
            <Link
              to="/asignaturas?tab=cronograma"
              className="font-medium underline underline-offset-2 hover:text-indigo-700 dark:hover:text-indigo-100"
            >
              Ver
            </Link>
          </span>
        )}
        {quizGenerando && (
          <span className="inline-flex items-center gap-2">
            <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent dark:border-indigo-400" />
            <span>
              Preparando repaso
              {quizGenerando.materia ? (
                <>
                  {' '}
                  de <strong>{quizGenerando.materia}</strong>
                </>
              ) : (
                ''
              )}
              …
            </span>
            <Link
              to="/estudiar?tab=repaso"
              className="font-medium underline underline-offset-2 hover:text-indigo-700 dark:hover:text-indigo-100"
            >
              Ver
            </Link>
          </span>
        )}
      </div>
      <span className="text-[11px] text-indigo-700/80 dark:text-indigo-300/80">
        Puedes cambiar de pestaña sin interrumpir el proceso.
      </span>
    </div>
  )
}
