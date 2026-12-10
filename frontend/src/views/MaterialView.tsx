import { useCallback, useEffect, useRef, useState } from 'react'
import { Download, FolderGit2, Layers, Upload } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { NotaMarkdownDetalle, NotaMarkdownResumen } from '@/api/types'
import { VisorNota } from '@/components/VisorNota'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { esDeLaMateria } from '@/lib/asignaturas'
import { abrirArchivoLocal, descargarArchivo } from '@/lib/desktop'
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
  const [modoLocal, setModoLocal] = useState(false)
  const [exportandoZip, setExportandoZip] = useState(false)
  const [importandoNotas, setImportandoNotas] = useState(false)
  const inputImportarRef = useRef<HTMLInputElement | null>(null)
  const [notasTutoria, setNotasTutoria] = useState<NotaMarkdownResumen[]>([])
  const [notaAbierta, setNotaAbierta] = useState<NotaMarkdownDetalle | null>(null)
  const [cargandoNota, setCargandoNota] = useState(false)

  const materiaDestino = materiaSeleccionada !== '__todas__' ? materiaSeleccionada : ''

  const materiales = useMaterialesRegistrados()
  const { setRegistrados, setCargandoRegistrados, cargarRegistrados } = materiales
  const subida = useSubida(materiaDestino, cargarRegistrados)
  const proyectosDeAsignatura = useProyectos(materiaSeleccionada, modoLocal, setModoLocal)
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
        setModoLocal(Boolean(cfg.modo_local))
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
    Promise.all([
      cargarRegistrados(),
      ...(modoLocal ? [cargarProyectos(), escaneo.escanear()] : []),
    ])
  )

  const handleExportarNotas = async () => {
    try {
      setExportandoZip(true)
      const { blob, filename } = await api.exportarNotasZip(materiaDestino || undefined)
      const res = await descargarArchivo(filename, blob, 'application/zip')
      if (!res.guardado) {
        toast.error('No se pudo guardar el archivo en Descargas.')
        return
      }
      toast.success('Notas exportadas', {
        description: res.ruta ? `Guardado en ${res.ruta}` : `Se descargó ${filename}.`,
        ...(res.ruta
          ? {
              action: {
                label: 'Abrir archivo',
                onClick: () => void abrirArchivoLocal(res.ruta!),
              },
            }
          : {}),
      })
    } catch (err) {
      toast.error('No se pudieron exportar las notas', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setExportandoZip(false)
    }
  }

  const cargarNotasTutoria = useCallback(async () => {
    try {
      const res = await api.getNotasMarkdown({ materia: materiaDestino || undefined, tipo: 'tutoria' })
      setNotasTutoria(res.notas || [])
    } catch {
      setNotasTutoria([])
    }
  }, [materiaDestino])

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

  const handleImportarNotas = async (archivo: File | null) => {
    if (!archivo) return
    try {
      setImportandoNotas(true)
      const res = await api.importarNotas(archivo, {
        materia: materiaDestino || undefined,
      })
      const partes = [
        res.importadas === 1 ? '1 nota importada' : `${res.importadas} notas importadas`,
      ]
      if (res.omitidas > 0) {
        partes.push(res.omitidas === 1 ? '1 omitida por duplicado' : `${res.omitidas} omitidas por duplicado`)
      }
      toast.success('Importación completada', {
        description: partes.join(' · '),
      })
      if (res.errores.length > 0) {
        toast.warning('Algunas notas no se importaron', {
          description: res.errores.slice(0, 3).join(' | '),
        })
      }
      await Promise.all([
        cargarRegistrados(),
        cargarNotasTutoria(),
        api
          .getMaterias()
          .then((m) => setMaterias(m.materias))
          .catch(() => {}),
      ])
    } catch (err) {
      toast.error('No se pudieron importar las notas', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setImportandoNotas(false)
    }
  }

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

  const subpestañaActiva = !modoLocal && subpestaña === 'proyectos' ? 'materiales' : subpestaña

  return (
    <div className="space-y-8 pb-12">
      <input
        ref={inputImportarRef}
        type="file"
        accept=".md,.zip"
        aria-label="Seleccionar archivo .md o .zip para importar notas"
        className="sr-only"
        onChange={(e) => {
          const archivo = e.target.files?.[0] || null
          e.target.value = ''
          void handleImportarNotas(archivo)
        }}
      />
      {!embebido && (
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="text-3xl font-semibold text-slate-900 dark:text-white">
              Gestión de material
            </h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              {modoLocal
                ? 'Escanea directorios de clase, procesa proyectos y sincroniza notas estructuradas.'
                : 'Sube tus archivos de clase y gestiona tus notas de estudio en Markdown.'}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => inputImportarRef.current?.click()}
              disabled={importandoNotas}
              className="gap-2"
            >
              <Upload className="h-4 w-4" />
              {importandoNotas ? 'Importando…' : 'Importar notas (.md / .zip)'}
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleExportarNotas}
              disabled={exportandoZip}
              className="gap-2"
            >
              <Download className="h-4 w-4" />
              {exportandoZip ? 'Preparando .zip…' : 'Exportar notas (.zip)'}
            </Button>
          </div>
        </div>
      )}

      {embebido && subpestañaActiva === 'materiales' && (
        <div className="flex flex-wrap justify-end gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => inputImportarRef.current?.click()}
            disabled={importandoNotas}
            className="gap-2"
          >
            <Upload className="h-4 w-4" />
            {importandoNotas ? 'Importando…' : 'Importar notas (.md / .zip)'}
          </Button>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={handleExportarNotas}
            disabled={exportandoZip}
            className="gap-2"
          >
            <Download className="h-4 w-4" />
            {exportandoZip
              ? 'Preparando .zip…'
              : materiaDestino
                ? `Exportar notas de ${materiaDestino} (.zip)`
                : 'Exportar notas (.zip)'}
          </Button>
        </div>
      )}

      {/* Barra de Controles y Escaneo (solo en modo local/escritorio) */}
      {modoLocal && (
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

      {/* Selector de Sub-pestañas: solo si no está controlado externamente y hay modo local */}
      {!modo && modoLocal && (
        <div className="flex items-center gap-4 border-b border-slate-200 dark:border-slate-800 pb-1">
          <button
            type="button"
            onClick={() => setSubpestaña('materiales')}
            className={cn(
              'flex items-center gap-2 pb-2 text-sm font-medium border-b-2 transition-colors',
              subpestañaActiva === 'materiales'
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
              subpestañaActiva === 'proyectos'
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
      {subpestañaActiva === 'materiales' && (
        <div className="space-y-8">
          {/* Subida múltiple hacia la asignatura activa */}
          <FormularioSubida materiaDestino={materiaDestino} {...subida} />

          {/* Historial de Materiales Ingestados */}
          <TablaMateriales
            {...materiales}
            registradosFiltrados={registradosFiltrados}
            ocultarAsignatura={Boolean(materiaDestino)}
            onVerNota={(ruta) => void abrirNota({ ruta })}
          />

          {/* Resúmenes guardados al finalizar sesiones de tutoría */}
          <TablaNotasTutoria
            notas={notasTutoria}
            onVerNotaId={(id) => void abrirNota({ id })}
          />

          {/* Resultados del Escaneo */}
          {modoLocal && escaneo.escaneos.length > 0 && (
            <EscaneosEncontrados escaneos={escaneo.escaneos} />
          )}
        </div>
      )}

      {/* CONTENIDO PESTAÑA 2: PROYECTOS DE ASIGNATURA */}
      {modoLocal && subpestañaActiva === 'proyectos' && (
        <PanelProyectos {...proyectosDeAsignatura} />
      )}

      {/* Zona peligrosa */}
      <ZonaPeligrosa
        alVaciar={vaciado.vaciar}
        vaciando={vaciado.vaciando}
        isStreaming={isStreaming}
      />

      <VisorNota
        nota={notaAbierta}
        cargando={cargandoNota}
        onGuardar={(actualizada) => setNotaAbierta(actualizada)}
        onCerrar={() => {
          setCargandoNota(false)
          setNotaAbierta(null)
        }}
      />
    </div>
  )
}
