import { useEffect, useState } from 'react'
import { Cloud, FolderGit2, Layers } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { NotaMarkdownDetalle, NotaMarkdownResumen } from '@/api/types'
import { VisorNota } from '@/components/VisorNota'
import { Badge } from '@/components/ui/badge'
import { esDeLaMateria } from '@/lib/asignaturas'
import { cn } from '@/lib/utils'
import { PanelCarpetas } from './material/PanelCarpetas'
import {
  EscaneosEncontrados,
  FormularioSubida,
  TablaMateriales,
  TablaNotasTutoria,
} from './material/PanelMateriales'
import { PanelProyectos } from './material/PanelProyectos'
import { ZonaPeligrosa } from './material/ZonaPeligrosa'
import { useMaterialesRegistrados, useSubida } from './material/useMaterialesRegistrados'
import { useProyectos } from './material/useProyectos'
import { useEscaneo } from './material/useEscaneo'
import { useSincronizacion } from './material/useSincronizacion'
import { useVaciado } from './material/useVaciado'

/**
 * Material de clase: carpetas de asignatura, materiales convertidos en notas y proyectos.
 * Compone los paneles de `views/material/`; el estado vive en sus hooks.
 */
export function MaterialView({
  embebido = false,
  modo,
  materiaFiltro,
}: {
  embebido?: boolean
  modo?: 'materiales' | 'proyectos'
  materiaFiltro?: string
}) {
  const [internalSubpestaña, setInternalSubpestaña] = useState<'materiales' | 'proyectos'>('materiales')
  const subpestaña = modo || internalSubpestaña
  const setSubpestaña = setInternalSubpestaña

  const [materias, setMaterias] = useState<string[]>([])
  const [internalMateriaSeleccionada, setInternalMateriaSeleccionada] = useState<string>('__todas__')
  const materiaSeleccionada = materiaFiltro !== undefined ? materiaFiltro : internalMateriaSeleccionada
  const setMateriaSeleccionada = setInternalMateriaSeleccionada
  const [enNube, setEnNube] = useState(false)
  const [notasTutoria, setNotasTutoria] = useState<NotaMarkdownResumen[]>([])
  const [notaAbierta, setNotaAbierta] = useState<NotaMarkdownDetalle | null>(null)
  const [cargandoNota, setCargandoNota] = useState(false)

  const materiaDestino = materiaSeleccionada !== '__todas__' ? materiaSeleccionada : ''

  const materiales = useMaterialesRegistrados()
  const { setRegistrados, setCargandoRegistrados, cargarRegistrados } = materiales
  const subida = useSubida(materiaDestino, cargarRegistrados)
  const proyectosDeAsignatura = useProyectos(materiaSeleccionada, enNube, setEnNube)
  const { cargarProyectos, proyectosFiltrados, candidatosSinRegistrar, proyectosConCambios } =
    proyectosDeAsignatura
  const escaneo = useEscaneo(materiaSeleccionada, cargarProyectos)
  const sincronizacion = useSincronizacion(materiaSeleccionada, () => {
    escaneo.escanear()
    cargarRegistrados()
  })
  const { isStreaming } = sincronizacion

  useEffect(() => {
    api
      .getConfig()
      .then((cfg) => {
        if (cfg.en_nube) setEnNube(true)
      })
      .catch(() => {})

    api
      .getMaterias()
      .then((res) => {
        setMaterias(res.materias)
      })
      .catch((err) => console.error(err))

    api
      .getMaterialesRegistrados()
      .then((res) => {
        setRegistrados(res.materiales || [])
      })
      .catch((err) => {
        console.error('Error cargando materiales registrados:', err)
      })
      .finally(() => {
        setCargandoRegistrados(false)
      })
  }, [setRegistrados, setCargandoRegistrados])



  const vaciado = useVaciado(() =>
    Promise.all([cargarRegistrados(), cargarProyectos(), escaneo.escanear()])
  )

  useEffect(() => {
    let activo = true
    api
      .getNotasMarkdown({ materia: materiaDestino || undefined, tipo: 'tutoria' })
      .then((res) => {
        if (activo) setNotasTutoria(res.notas || [])
      })
      .catch(() => {
        if (activo) setNotasTutoria([])
      })
    return () => {
      activo = false
    }
  }, [materiaDestino])

  const abrirNota = async (opciones: { id?: string; ruta?: string }) => {
    setCargandoNota(true)
    setNotaAbierta(null)
    try {
      const detalle = await api.leerNotaMarkdown(opciones)
      setNotaAbierta(detalle)
    } catch (err) {
      toast.error('No se pudo abrir la nota', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setCargandoNota(false)
    }
  }

  const registradosFiltrados = materiaSeleccionada === '__todas__'
    ? materiales.registrados
    : materiales.registrados.filter((m) => esDeLaMateria(m.materia, materiaSeleccionada))

  return (
    <div className="space-y-8 pb-12">
      {!embebido && (
        <div>
          <h1 className="text-3xl font-semibold text-slate-900 dark:text-white">
            Gestión de material
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Escanea directorios de clase, procesa proyectos universales y sincroniza notas estructuradas en Obsidian.
          </p>
        </div>
      )}

      {/* Aviso modo en la nube */}
      {enNube && (
        <div className="rounded-xl border border-indigo-200 bg-indigo-50/60 p-4 dark:border-indigo-900 dark:bg-indigo-950/30">
          <div className="flex items-start gap-3">
            <Cloud className="h-5 w-5 text-indigo-600 dark:text-indigo-400 shrink-0 mt-0.5" />
            <div className="text-xs space-y-1">
              <p className="font-semibold text-indigo-950 dark:text-indigo-200">
                Despliegue en la nube
              </p>
              <p className="text-slate-600 dark:text-slate-300">
                El servidor en Render no tiene acceso a las carpetas físicas de tu ordenador local.
                Para procesar nuevos documentos, arrastra o selecciona tus archivos en <strong>Subir material</strong>
                o ejecuta la aplicación en modo local apuntando a tu base de datos Neon.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Barra de Controles y Escaneo */}
      {!enNube && (
        <PanelCarpetas
          embebido={embebido}
          materias={materias}
          materiaSeleccionada={materiaSeleccionada}
          alCambiarMateria={(materia) => {
            proyectosDeAsignatura.setCargandoProyectos(true)
            setMateriaSeleccionada(materia)
          }}
          escaneos={escaneo.escaneos}
          escaneando={escaneo.escaneando}
          alEscanear={escaneo.escanear}
          cargandoProyectos={proyectosDeAsignatura.cargandoProyectos}
          totalPendientes={escaneo.totalPendientes}
          {...sincronizacion}
        />
      )}

      {/* Selector de Sub-pestañas: solo si no está controlado externamente */}
      {!modo && (
        <div className="flex items-center gap-4 border-b border-slate-200 dark:border-slate-800 pb-1">
          <button
            type="button"
            onClick={() => setSubpestaña('materiales')}
            className={cn(
              'flex items-center gap-2 pb-2 text-sm font-medium border-b-2 transition-colors',
              subpestaña === 'materiales'
                ? 'border-indigo-600 text-indigo-600 dark:border-indigo-400 dark:text-indigo-400'
                : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
            )}
          >
            <Layers className="h-4 w-4" />
            Materiales y Actividades
            <Badge variant="secondary" className="text-xs px-1.5 py-0">
              {registradosFiltrados.length}
            </Badge>
          </button>

          <button
            type="button"
            onClick={() => setSubpestaña('proyectos')}
            className={cn(
              'flex items-center gap-2 pb-2 text-sm font-medium border-b-2 transition-colors',
              subpestaña === 'proyectos'
                ? 'border-indigo-600 text-indigo-600 dark:border-indigo-400 dark:text-indigo-400'
                : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
            )}
          >
            <FolderGit2 className="h-4 w-4" />
            Proyectos de Asignatura
            <Badge variant="secondary" className="text-xs px-1.5 py-0">
              {proyectosFiltrados.length}
            </Badge>
            {candidatosSinRegistrar.length > 0 && (
              <Badge className="bg-amber-500/15 text-amber-600 border border-amber-300 dark:border-amber-800 text-[10px] px-1.5 py-0">
                {candidatosSinRegistrar.length} pendientes
              </Badge>
            )}
            {proyectosConCambios.length > 0 && (
              <Badge className="bg-rose-500/15 text-rose-600 border border-rose-300 dark:border-rose-800 text-[10px] px-1.5 py-0">
                {proyectosConCambios.length} con cambios
              </Badge>
            )}
          </button>
        </div>
      )}
      {/* CONTENIDO PESTAÑA 1: MATERIALES Y ACTIVIDADES */}
      {subpestaña === 'materiales' && (
        <div className="space-y-8">
          {/* Subida múltiple hacia la asignatura activa */}
          <FormularioSubida materiaDestino={materiaDestino} {...subida} />

          {/* Historial de Materiales Ingestados */}
          <TablaMateriales
            {...materiales}
            registradosFiltrados={registradosFiltrados}
            onVerNota={(ruta) => void abrirNota({ ruta })}
          />

          {/* Resúmenes guardados al finalizar sesiones de tutoría */}
          <TablaNotasTutoria
            notas={notasTutoria}
            onVerNotaId={(id) => void abrirNota({ id })}
          />

          {/* Resultados del Escaneo */}
          {escaneo.escaneos.length > 0 && <EscaneosEncontrados escaneos={escaneo.escaneos} />}
        </div>
      )}

      {/* CONTENIDO PESTAÑA 2: PROYECTOS DE ASIGNATURA */}
      {subpestaña === 'proyectos' && <PanelProyectos {...proyectosDeAsignatura} />}

      {/* Zona peligrosa */}
      <ZonaPeligrosa
        alVaciar={vaciado.vaciar}
        vaciando={vaciado.vaciando}
        isStreaming={isStreaming}
      />

      <VisorNota
        nota={notaAbierta}
        cargando={cargandoNota}
        onCerrar={() => {
          setCargandoNota(false)
          setNotaAbierta(null)
        }}
      />
    </div>
  )
}
