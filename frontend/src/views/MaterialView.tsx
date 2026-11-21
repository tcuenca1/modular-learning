import { useEffect, useState } from 'react'
import { Cloud, FolderGit2, Layers } from 'lucide-react'
import { api } from '@/api/client'
import { Badge } from '@/components/ui/badge'
import { esDeLaMateria } from '@/lib/asignaturas'
import { cn } from '@/lib/utils'
import { PanelCarpetas } from './material/PanelCarpetas'
import { EscaneosEncontrados, FormularioSubida, TablaMateriales } from './material/PanelMateriales'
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

  const materiales = useMaterialesRegistrados()
  const { setRegistrados, setCargandoRegistrados, cargarRegistrados } = materiales
  const subida = useSubida(cargarRegistrados)
  const { setUploadMateria } = subida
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



  const vaciado = useVaciado(() =>
    Promise.all([cargarRegistrados(), cargarProyectos(), escaneo.escanear()])
  )

  // El formulario de subida parte de la asignatura elegida arriba (o en Asignaturas), no de la
  // primera del catálogo: si no, la nota acababa en otra asignatura
  const materiaParaSubir =
    materiaSeleccionada === '__todas__'
      ? undefined
      : materias.find((m) => esDeLaMateria(m, materiaSeleccionada))
  const [subidaSincronizadaCon, setSubidaSincronizadaCon] = useState<string>()
  if (materiaParaSubir && materiaParaSubir !== subidaSincronizadaCon) {
    setSubidaSincronizadaCon(materiaParaSubir)
    setUploadMateria(materiaParaSubir)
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
    </div>
  )
}
