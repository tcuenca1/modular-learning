import { useEffect, useState } from 'react'
import { Cloud, FolderGit2, Layers } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { EscaneoMaterial } from '@/api/types'
import { Badge } from '@/components/ui/badge'
import { esDeLaMateria } from '@/lib/asignaturas'
import { cn } from '@/lib/utils'
import { PanelCarpetas } from './material/PanelCarpetas'
import { EscaneosEncontrados, FormularioSubida, TablaMateriales } from './material/PanelMateriales'
import { PanelProyectos } from './material/PanelProyectos'
import { ZonaPeligrosa } from './material/ZonaPeligrosa'
import { useMaterialesRegistrados, useSubida } from './material/useMaterialesRegistrados'
import { useProyectos } from './material/useProyectos'
import { useSincronizacion } from './material/useSincronizacion'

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
  const [escaneos, setEscaneos] = useState<EscaneoMaterial[]>([])
  const [escaneando, setEscaneando] = useState(false)
  const [enNube, setEnNube] = useState(false)
  const [vaciando, setVaciando] = useState(false)

  const materiales = useMaterialesRegistrados()
  const { setRegistrados, setCargandoRegistrados, cargarRegistrados } = materiales
  const subida = useSubida(cargarRegistrados)
  const { setUploadMateria } = subida
  const proyectosDeAsignatura = useProyectos(materiaSeleccionada, enNube, setEnNube)
  const { cargarProyectos, proyectosFiltrados, candidatosSinRegistrar, proyectosConCambios } =
    proyectosDeAsignatura
  const handleEscanear = async () => {
    try {
      setEscaneando(true)
      const res = await api.escanearMaterial(
        materiaSeleccionada === '__todas__' ? undefined : materiaSeleccionada
      )
      setEscaneos(res.escaneos)
      const totalPendientes = res.escaneos.reduce((acc, e) => acc + e.pendientes.length, 0)
      toast.info('Carpetas revisadas', {
        description: `${totalPendientes} archivos nuevos de estudio por procesar.`,
      })
      await cargarProyectos()
    } catch (err) {
      toast.error('No pude revisar tus carpetas', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setEscaneando(false)
    }
  }
  const sincronizacion = useSincronizacion(materiaSeleccionada, () => {
    handleEscanear()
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
        if (res.materias.length > 0) {
          setUploadMateria((prev) => (prev && res.materias.includes(prev) ? prev : res.materias[0]))
        }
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
  }, [setRegistrados, setCargandoRegistrados, setUploadMateria])



  const handleVaciarTodo = async () => {
    const conf = window.confirm(
      '⚠️ ATENCIÓN: VACIADO DE MATERIALES Y PROYECTOS\n\n' +
      '¿Estás seguro de que deseas vaciar todos los materiales y proyectos convertidos en notas?\n\n' +
      '• Se limpiará el registro de materiales y proyectos.\n' +
      '• Se borrarán las notas autogeneradas en Obsidian (Material, Actividades, Proyectos).\n' +
      '• Tu configuración (.obsidian/), sílabos y cronogramas quedarán intactos.\n' +
      '• Tus carpetas originales de OneDrive quedan 100% protegidas en solo lectura.\n\n' +
      '¿Deseas continuar?'
    )
    if (!conf) return

    try {
      setVaciando(true)
      const res = await api.vaciarMateriales(true)
      toast.success('Vaciado completado', {
        description: `${res.resultado.total_materiales_eliminados} materiales y ${res.resultado.total_proyectos_eliminados} proyectos eliminados (${res.resultado.notas_obsidian_borradas} notas de Obsidian borradas).`,
      })
      await Promise.all([cargarRegistrados(), cargarProyectos(), handleEscanear()])
    } catch (err) {
      toast.error('Error al vaciar materiales', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setVaciando(false)
    }
  }

  const totalPendientes = escaneos.reduce((acc, e) => acc + e.pendientes.length, 0)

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
                Para procesar nuevos documentos, utiliza la sección <strong>Subir un archivo suelto</strong> de abajo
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
          setMateriaSeleccionada={setMateriaSeleccionada}
          setCargandoProyectos={proyectosDeAsignatura.setCargandoProyectos}
          escaneos={escaneos}
          escaneando={escaneando}
          handleEscanear={handleEscanear}
          cargandoProyectos={proyectosDeAsignatura.cargandoProyectos}
          totalPendientes={totalPendientes}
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
          {/* Historial de Materiales Ingestados */}
          <TablaMateriales
            {...materiales}
            registradosFiltrados={registradosFiltrados}
            mostrarSubida={subida.mostrarSubida}
            setMostrarSubida={subida.setMostrarSubida}
          />

          {/* Subida Individual y Anonimización */}
          {subida.mostrarSubida && <FormularioSubida materias={materias} {...subida} />}

          {/* Resultados del Escaneo */}
          {escaneos.length > 0 && <EscaneosEncontrados escaneos={escaneos} />}
        </div>
      )}

      {/* CONTENIDO PESTAÑA 2: PROYECTOS DE ASIGNATURA */}
      {subpestaña === 'proyectos' && <PanelProyectos {...proyectosDeAsignatura} />}

      {/* Zona peligrosa */}
      <ZonaPeligrosa handleVaciarTodo={handleVaciarTodo} vaciando={vaciando} isStreaming={isStreaming} />
    </div>
  )
}
