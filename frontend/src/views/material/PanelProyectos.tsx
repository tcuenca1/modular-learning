import { useState } from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  FileCheck2,
  FolderOpen,
  FolderPlus,
  RefreshCw,
  Sparkles,
  Trash2,
} from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { elegirCarpetaNativa, esEscritorio } from '@/lib/desktop'
import { ultimoTramo } from '@/lib/rutas'
import { cn } from '@/lib/utils'
import { formatParcial, formatTipoProyecto, formatearFecha } from './formato'
import type { EstadoProyectos } from './useProyectos'

/** Pestaña «Proyectos de Asignatura»: carpetas detectadas y fichas registradas. */
export function PanelProyectos({
  materiaSeleccionada,
  candidatosSinRegistrar,
  candidatosFiltrados,
  proyectosFiltrados,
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
}: EstadoProyectos) {
  const [rutaNueva, setRutaNueva] = useState('')
  const [nombreNuevo, setNombreNuevo] = useState('')
  const [parcialNuevo, setParcialNuevo] = useState('general')

  const tieneMateriaConcreta = materiaSeleccionada !== '__todas__' && Boolean(materiaSeleccionada)

  const alExaminarCarpeta = async () => {
    const elegida = await elegirCarpetaNativa('Seleccionar carpeta de proyecto')
    if (!elegida) return
    setRutaNueva(elegida)
    if (!nombreNuevo.trim()) {
      setNombreNuevo(ultimoTramo(elegida))
    }
  }

  const alEnviarVinculo = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!rutaNueva.trim()) return
    const ok = await handleVincularProyecto({
      ruta: rutaNueva,
      nombre: nombreNuevo.trim() || ultimoTramo(rutaNueva),
      parcial: parcialNuevo,
    })
    if (ok) {
      setRutaNueva('')
      setNombreNuevo('')
      setParcialNuevo('general')
    }
  }

  return (
    <div className="space-y-8">
      {/* Explicación unificada de contexto práctico */}
      <div className="rounded-xl border border-indigo-100 bg-indigo-50/40 p-4 dark:border-indigo-950 dark:bg-indigo-950/20">
        <div className="flex items-start gap-3">
          <Sparkles className="h-5 w-5 text-indigo-600 dark:text-indigo-400 shrink-0 mt-0.5" />
          <div className="text-xs space-y-1">
            <p className="font-semibold text-indigo-950 dark:text-indigo-200">
              Contexto práctico universal para tu Tutor y Cuestionarios
            </p>
            <p className="text-slate-600 dark:text-slate-300">
              Vincula cualquier carpeta de proyecto (código fuente, topologías Cisco, flujos Node-RED,
              notebooks, SQL o documentación) en <strong>solo lectura</strong>. Se detecta su tipo
              automáticamente, se genera su ficha técnica y <strong>alimenta directamente al Tutor y
              a los Cuestionarios</strong> de esta asignatura.
            </p>
          </div>
        </div>
      </div>

      {/* Vincular cualquier carpeta del equipo */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <FolderPlus className="h-4 w-4 text-indigo-500" />
            Vincular carpeta de proyecto
          </CardTitle>
          <CardDescription>
            {tieneMateriaConcreta
              ? `Añade cualquier carpeta de tu equipo a «${materiaSeleccionada}» sin necesidad de moverla.`
              : 'Selecciona una asignatura concreta arriba para vincular una carpeta de proyecto.'}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={alEnviarVinculo} className="grid gap-3 sm:grid-cols-12 items-end">
            <div className="sm:col-span-5 space-y-1">
              <label htmlFor="proyecto-ruta-local" className="text-xs font-medium text-slate-700 dark:text-slate-300">
                Carpeta en tu equipo
              </label>
              <div className="flex gap-1.5">
                <Input
                  id="proyecto-ruta-local"
                  value={rutaNueva}
                  onChange={(e) => setRutaNueva(e.target.value)}
                  placeholder="Ej. C:/Proyectos/mi-app"
                  className="font-mono text-xs h-9"
                  disabled={!tieneMateriaConcreta || vinculandoProyecto}
                  required
                />
                {esEscritorio() && (
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => void alExaminarCarpeta()}
                    disabled={!tieneMateriaConcreta || vinculandoProyecto}
                    className="h-9 shrink-0 gap-1.5"
                  >
                    <FolderOpen className="h-4 w-4" />
                    Examinar…
                  </Button>
                )}
              </div>
            </div>

            <div className="sm:col-span-3 space-y-1">
              <label htmlFor="proyecto-nombre-local" className="text-xs font-medium text-slate-700 dark:text-slate-300">
                Nombre (opcional)
              </label>
              <Input
                id="proyecto-nombre-local"
                value={nombreNuevo}
                onChange={(e) => setNombreNuevo(e.target.value)}
                placeholder="Se toma de la carpeta"
                className="text-xs h-9"
                disabled={!tieneMateriaConcreta || vinculandoProyecto}
              />
            </div>

            <div className="sm:col-span-2 space-y-1">
              <label htmlFor="proyecto-parcial-local" className="text-xs font-medium text-slate-700 dark:text-slate-300">
                Parcial
              </label>
              <select
                id="proyecto-parcial-local"
                value={parcialNuevo}
                onChange={(e) => setParcialNuevo(e.target.value)}
                disabled={!tieneMateriaConcreta || vinculandoProyecto}
                className="h-9 w-full rounded-md border border-slate-200 bg-white px-2.5 text-xs text-slate-900 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-100"
              >
                <option value="general">General</option>
                <option value="primer_parcial">1er Parcial</option>
                <option value="segundo_parcial">2do Parcial</option>
              </select>
            </div>

            <div className="sm:col-span-2">
              <Button
                type="submit"
                size="sm"
                disabled={!tieneMateriaConcreta || !rutaNueva.trim() || vinculandoProyecto}
                className="h-9 w-full bg-indigo-600 hover:bg-indigo-500 text-white text-xs"
              >
                {vinculandoProyecto ? 'Analizando…' : 'Vincular'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Proyectos detectados en disco (pendientes de convertir) */}
      <Card>
        <CardHeader className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <CardTitle>Proyectos detectados en carpeta ({candidatosSinRegistrar.length} pendientes)</CardTitle>
            <CardDescription>
              Escaneados automáticamente en <code>PROYECTO/</code> (General) o <code>PROYECTOS/</code> (1er y 2do Parcial).
            </CardDescription>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={() => { setCargandoProyectos(true); void cargarProyectos(); }}
            disabled={cargandoProyectos}
            className="gap-1.5"
          >
            <RefreshCw className={`h-4 w-4 ${cargandoProyectos ? 'animate-spin' : ''}`} />
            Re-escanear proyectos
          </Button>
        </CardHeader>
        <CardContent>
          {candidatosSinRegistrar.length === 0 ? (
            <div className="py-6 text-center text-xs text-slate-500">
              {candidatosFiltrados.length > 0 ? (
                <span className="text-emerald-600 dark:text-emerald-400 font-medium flex items-center justify-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4" /> Todos los proyectos detectados ya tienen su ficha técnica en Obsidian.
                </span>
              ) : (
                'No se detectaron nuevas carpetas de proyecto en la selección actual.'
              )}
            </div>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {candidatosSinRegistrar.map((cand, idx) => {
                const tipoFmt = formatTipoProyecto(cand.tipo)
                const estaIngestando = ingestandoRuta === cand.ruta
                return (
                  <Card key={idx} className="border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/40">
                    <CardHeader className="p-4 pb-2">
                      <div className="flex items-start justify-between gap-2">
                        <div className="space-y-1">
                          <div className="flex items-center gap-1.5">
                            {tipoFmt.icon}
                            <span className="font-semibold text-sm text-slate-900 dark:text-slate-100 truncate max-w-[180px]">
                              {cand.nombre}
                            </span>
                          </div>
                          <Badge variant="outline" className="text-[11px]">
                            {cand.materia}
                          </Badge>
                        </div>
                        <Badge className={cn('text-[10px] border', tipoFmt.badgeClass)}>
                          {tipoFmt.label}
                        </Badge>
                      </div>
                    </CardHeader>
                    <CardContent className="p-4 pt-2 text-xs space-y-3">
                      <div className="flex justify-between text-slate-500">
                        <span>Parcial:</span>
                        <strong className="text-slate-700 dark:text-slate-300">
                          {formatParcial(cand.parcial)}
                        </strong>
                      </div>
                      <div className="text-[11px] font-mono text-slate-500 truncate" title={cand.ruta}>
                        {ultimoTramo(cand.ruta)}
                      </div>
                      <Button
                        size="sm"
                        className="w-full gap-1.5 bg-indigo-600 hover:bg-indigo-500 text-white"
                        disabled={estaIngestando}
                        onClick={() => handleIngestarProyecto(cand)}
                      >
                        {estaIngestando ? (
                          <>
                            <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                            Generando ficha…
                          </>
                        ) : (
                          <>
                            <Sparkles className="h-3.5 w-3.5" />
                            Convertir en nota
                          </>
                        )}
                      </Button>
                    </CardContent>
                  </Card>
                )
              })}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Proyectos Registrados con Trazabilidad Continua */}
      <Card>
        <CardHeader className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <CardTitle>Fichas de proyectos registradas ({proyectosFiltrados.length})</CardTitle>
            <CardDescription>
              Trazabilidad de cambios en disco, total de artefactos y fichas técnicas generadas en Obsidian.
            </CardDescription>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => verificarEstados(proyectosFiltrados)}
              disabled={verificandoEstados || proyectosFiltrados.length === 0}
              className="gap-1.5"
            >
              <RefreshCw className={`h-4 w-4 ${verificandoEstados ? 'animate-spin' : ''}`} />
              {verificandoEstados ? 'Comprobando…' : 'Comprobar cambios'}
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {proyectosFiltrados.length === 0 ? (
            <p className="text-sm text-slate-500 py-6 text-center">
              No hay proyectos registrados para la asignatura seleccionada. Convierte uno desde la sección superior.
            </p>
          ) : (
            <div className="rounded-lg border border-slate-200 dark:border-slate-800">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Proyecto</TableHead>
                    <TableHead className="w-36">Asignatura</TableHead>
                    <TableHead className="w-28">Parcial</TableHead>
                    <TableHead className="w-36">Tipo</TableHead>
                    <TableHead className="w-32">Trazabilidad</TableHead>
                    <TableHead>Último análisis</TableHead>
                    <TableHead className="w-28 text-right">Acciones</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {proyectosFiltrados.map((p) => {
                    const tipoFmt = formatTipoProyecto(p.tipo)
                    const estado = estadosProyectos[p.id]
                    const estaActualizando = actualizandoProyectoId === p.id
                    const tieneCambios = estado?.estado === 'cambios_detectados'

                    return (
                      <TableRow key={p.id}>
                        <TableCell className="font-medium text-slate-900 dark:text-slate-100">
                          <div className="flex items-center gap-2">
                            {tipoFmt.icon}
                            <div>
                              <div className="font-semibold">{p.nombre}</div>
                              <div className="text-[11px] text-slate-400 font-mono truncate max-w-xs" title={p.ruta_nota_obsidian}>
                                {ultimoTramo(p.ruta_nota_obsidian)}
                              </div>
                            </div>
                          </div>
                        </TableCell>

                        <TableCell>
                          <Badge variant="outline">{p.materia}</Badge>
                        </TableCell>

                        <TableCell className="text-xs text-slate-600 dark:text-slate-300">
                          {formatParcial(p.parcial)}
                        </TableCell>

                        <TableCell>
                          <Badge className={cn('text-[11px] border', tipoFmt.badgeClass)}>
                            {tipoFmt.label}
                          </Badge>
                          <div className="text-[10px] text-slate-400 mt-0.5">
                            {p.total_archivos} archivo{p.total_archivos === 1 ? '' : 's'}
                          </div>
                        </TableCell>

                        <TableCell>
                          {tieneCambios ? (
                            <Badge className="bg-amber-100 text-amber-800 border-amber-300 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800 gap-1 text-[11px]">
                              <AlertTriangle className="h-3 w-3" />
                              Cambios detectados
                            </Badge>
                          ) : estado?.estado === 'carpeta_eliminada' ? (
                            <Badge variant="destructive" className="gap-1 text-[11px]">
                              No encontrado
                            </Badge>
                          ) : (
                            <Badge className="bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-800 gap-1 text-[11px]">
                              <FileCheck2 className="h-3 w-3" />
                              Al día
                            </Badge>
                          )}
                        </TableCell>

                        <TableCell className="text-xs text-slate-500">
                          <div className="flex items-center gap-1">
                            <Clock className="h-3 w-3 text-slate-400" />
                            <span>{formatearFecha(p.fecha_analisis)}</span>
                          </div>
                        </TableCell>

                        <TableCell className="text-right">
                          <div className="flex items-center justify-end gap-1">
                            <Button
                              variant={tieneCambios ? 'default' : 'outline'}
                              size="sm"
                              disabled={estaActualizando}
                              onClick={() => handleActualizarProyecto(p.id, p.nombre)}
                              title="Re-analizar archivos y actualizar ficha en Obsidian"
                              className={cn(
                                'h-7 px-2 text-xs gap-1',
                                tieneCambios ? 'bg-amber-600 hover:bg-amber-500 text-white' : ''
                              )}
                            >
                              <RefreshCw className={`h-3 w-3 ${estaActualizando ? 'animate-spin' : ''}`} />
                              {estaActualizando ? 'Actualizando…' : 'Actualizar'}
                            </Button>

                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => handleEliminarProyecto(p.id, p.nombre)}
                              title="Desvincular proyecto del registro"
                              className="h-7 w-7 text-slate-400 hover:text-red-600"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </Button>
                          </div>
                        </TableCell>
                      </TableRow>
                    )
                  })}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
