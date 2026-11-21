import { AlertCircle, FolderSearch, Pause, Play } from 'lucide-react'
import type { EscaneoMaterial } from '@/api/types'
import { AvisoIA } from '@/components/AvisoIA'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import type { ProgresoSincronizacion } from './useSincronizacion'

/** Tarjeta «Tus carpetas de asignatura»: revisar carpetas, procesar lo nuevo y su progreso. */
export function PanelCarpetas({
  embebido,
  materias,
  materiaSeleccionada,
  setMateriaSeleccionada,
  setCargandoProyectos,
  escaneos,
  escaneando,
  handleEscanear,
  cargandoProyectos,
  isStreaming,
  events,
  stopStream,
  handleStartSync,
  totalPendientes,
  streamProgress,
  pctSincronizacion,
}: {
  embebido: boolean
  materias: string[]
  materiaSeleccionada: string
  setMateriaSeleccionada: (materia: string) => void
  setCargandoProyectos: (cargando: boolean) => void
  escaneos: EscaneoMaterial[]
  escaneando: boolean
  handleEscanear: () => void
  cargandoProyectos: boolean
  isStreaming: boolean
  events: unknown[]
  stopStream: () => void
  handleStartSync: () => void
  totalPendientes: number
  streamProgress: ProgresoSincronizacion
  pctSincronizacion: number
}) {
  return (
    <Card>
      <CardHeader>
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <CardTitle>Tus carpetas de asignatura</CardTitle>
          <CardDescription>
            Detecta materiales de estudio, actividades y proyectos de parcial en tu carpeta de material.
          </CardDescription>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {!embebido && (
            <select
              value={materiaSeleccionada}
              onChange={(e) => { setCargandoProyectos(true); setMateriaSeleccionada(e.target.value); }}
              className="h-9 rounded-md border border-slate-200 bg-white px-3 text-xs font-medium text-slate-900 shadow-sm focus:outline-none focus:ring-1 focus:ring-indigo-500 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-200"
            >
              <option value="__todas__">Todas las asignaturas</option>
              {materias.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          )}

          <Button
            variant="outline"
            size="sm"
            onClick={handleEscanear}
            disabled={escaneando || isStreaming || cargandoProyectos}
            className="gap-1.5"
          >
            <FolderSearch className={`h-4 w-4 ${escaneando ? 'animate-spin' : ''}`} />
            {escaneando ? 'Revisando…' : 'Revisar carpetas'}
          </Button>

          {isStreaming ? (
            <Button
              variant="destructive"
              size="sm"
              onClick={stopStream}
              className="gap-1.5"
            >
              <Pause className="h-4 w-4" /> Detener
            </Button>
          ) : (
            <Button
              size="sm"
              onClick={handleStartSync}
              disabled={totalPendientes === 0 && escaneos.length > 0}
              className="gap-1.5 bg-indigo-600 hover:bg-indigo-500 text-white"
            >
              <Play className="h-4 w-4" /> Procesar {totalPendientes > 0 ? `(${totalPendientes})` : 'nuevos'} <AvisoIA />
            </Button>
          )}


        </div>
      </div>
    </CardHeader>

    {/* Panel de progreso de streaming si está activo o hubo eventos */}
    {(isStreaming || events.length > 0) && (
      <CardContent className="border-t border-slate-100 dark:border-slate-800 pt-6 space-y-4">
        <div className="space-y-2">
          <div className="flex justify-between text-xs font-medium text-slate-600 dark:text-slate-400">
            <span>
              Procesando: {streamProgress.archivoActual || 'Iniciando...'}
            </span>
            <span>
              {streamProgress.hecho} de {streamProgress.total} ({pctSincronizacion}%)
            </span>
          </div>
          <Progress value={pctSincronizacion} className="h-2" />
        </div>

        {/* Resumen de resultados rápidos */}
        <div className="flex gap-4 text-xs">
          <span className="text-emerald-600 font-medium">
            Éxito: {streamProgress.exitosos}
          </span>
          <span className="text-rose-600 font-medium">
            Errores: {streamProgress.fallidos}
          </span>
        </div>

        {streamProgress.avisos.length > 0 && (
          <div className="mt-3 space-y-1.5 rounded-md border border-amber-200 bg-amber-50/70 p-3 text-xs text-amber-900 dark:border-amber-900/50 dark:bg-amber-950/20 dark:text-amber-300">
            <div className="font-semibold flex items-center gap-1.5">
              <AlertCircle className="h-4 w-4 shrink-0 text-amber-600" />
              Avisos de procesamiento ({streamProgress.avisos.length}):
            </div>
            <ul className="list-disc pl-5 space-y-1">
              {streamProgress.avisos.map((item, idx) => (
                <li key={idx}>
                  <span className="font-medium">{item.archivo}:</span> {item.aviso}
                </li>
              ))}
            </ul>
          </div>
        )}
      </CardContent>
    )}
    </Card>
  )
}
