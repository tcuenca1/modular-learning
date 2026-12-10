import { useRef, useState } from 'react'
import {
  AlertCircle,
  BookOpen,
  CheckCircle2,
  Eye,
  FileText,
  FileUp,
  Pause,
  RotateCw,
  Trash2,
  Upload,
  X,
} from 'lucide-react'
import type { EscaneoMaterial, MaterialRegistrado, NotaMarkdownResumen } from '@/api/types'
import { AvisoIA } from '@/components/AvisoIA'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import {
  EXTENSIONES_MATERIAL,
  formatearTamano,
  type ArchivoEnCola,
} from '@/lib/material'
import { ultimoTramo } from '@/lib/rutas'
import { cn } from '@/lib/utils'

/** Tabla «Materiales convertidos en notas», con botón para actualizar, ver nota o desvincular. */
export function TablaMateriales({
  registradosFiltrados,
  cargandoRegistrados,
  setCargandoRegistrados,
  cargarRegistrados,
  eliminandoArchivo,
  handleEliminarMaterial,
  onVerNota,
  ocultarAsignatura = false,
}: {
  registradosFiltrados: MaterialRegistrado[]
  cargandoRegistrados: boolean
  setCargandoRegistrados: (cargando: boolean) => void
  cargarRegistrados: () => Promise<void>
  eliminandoArchivo: string | null
  handleEliminarMaterial: (archivo: string) => void
  onVerNota: (ruta: string) => void
  ocultarAsignatura?: boolean
}) {
  return (
    <Card>
      <CardHeader className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <CardTitle>Materiales convertidos en notas ({registradosFiltrados.length})</CardTitle>
          <CardDescription>
            Documentos individuales de estudio y actividades convertidos en notas vinculadas con el cronograma.
          </CardDescription>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              setCargandoRegistrados(true)
              void cargarRegistrados()
            }}
            disabled={cargandoRegistrados}
            className="gap-1.5"
          >
            <RotateCw className={`h-4 w-4 ${cargandoRegistrados ? 'animate-spin' : ''}`} />
            Actualizar lista
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        {registradosFiltrados.length === 0 ? (
          <p className="text-sm text-slate-500 py-4 text-center">
            No hay materiales registrados para la selección actual.
          </p>
        ) : (
          <div className="overflow-hidden rounded-lg border border-slate-200 dark:border-slate-800">
            <Table className="table-fixed w-full">
              <TableHeader>
                <TableRow>
                  <TableHead>Material</TableHead>
                  {!ocultarAsignatura && <TableHead className="w-40">Asignatura</TableHead>}
                  <TableHead className="w-24 text-right">Acciones</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {registradosFiltrados.map((m, idx) => {
                  const nombreArchivo = m.archivo || m.nombre || `material_${idx}`
                  const estaEliminando = eliminandoArchivo === nombreArchivo
                  const notaCorta = ultimoTramo(m.nota)
                  return (
                    <TableRow key={idx}>
                      <TableCell className="min-w-0">
                        <div className="flex items-start gap-2.5 min-w-0">
                          <FileText className="h-4 w-4 text-indigo-500 shrink-0 mt-0.5" />
                          <div className="min-w-0 flex-1">
                            {m.nota ? (
                              <button
                                type="button"
                                onClick={() => onVerNota(m.nota!)}
                                className="block max-w-full truncate text-left font-medium text-slate-900 hover:text-indigo-600 hover:underline dark:text-slate-100 dark:hover:text-indigo-400 cursor-pointer"
                                title={`Abrir nota de ${nombreArchivo}`}
                              >
                                {nombreArchivo}
                              </button>
                            ) : (
                              <span className="block truncate font-medium text-slate-900 dark:text-slate-100">
                                {nombreArchivo}
                              </span>
                            )}
                            <div className="mt-0.5 flex flex-wrap items-center gap-x-1.5 gap-y-0.5 text-[11px] text-slate-500">
                              <span>{m.tipo || 'complementario'}</span>
                              {notaCorta && (
                                <>
                                  <span aria-hidden="true">·</span>
                                  <span className="truncate font-mono" title={m.nota || undefined}>
                                    {notaCorta}
                                  </span>
                                </>
                              )}
                            </div>
                          </div>
                        </div>
                      </TableCell>
                      {!ocultarAsignatura && (
                        <TableCell className="truncate">
                          <Badge variant="outline" className="max-w-full truncate">
                            {m.materia}
                          </Badge>
                        </TableCell>
                      )}
                      <TableCell className="text-right whitespace-nowrap">
                        <div className="inline-flex items-center justify-end gap-1">
                          {m.nota && (
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => onVerNota(m.nota!)}
                              title="Ver, editar o descargar nota Markdown"
                              aria-label={`Ver nota de ${nombreArchivo}`}
                              className="h-8 w-8 text-slate-400 hover:text-indigo-600"
                            >
                              <Eye className="h-4 w-4" />
                            </Button>
                          )}
                          <Button
                            variant="ghost"
                            size="icon"
                            disabled={estaEliminando}
                            onClick={() => handleEliminarMaterial(nombreArchivo)}
                            title="Desvincular y eliminar nota"
                            className="h-8 w-8 text-slate-400 hover:text-red-600"
                          >
                            <Trash2 className="h-4 w-4" />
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
  )
}

/** Tarjeta «Subir material»: subida múltiple con arrastrar y soltar hacia la asignatura activa. */
export function FormularioSubida({
  materiaDestino,
  colaVisible,
  estadoCola,
  uploadTipo,
  setUploadTipo,
  uploadAlcance,
  setUploadAlcance,
  subiendo,
  progresoSubida,
  agregarArchivos,
  quitarArchivo,
  limpiarCola,
  detenerSubida,
  subirCola,
  forzarArchivo,
}: {
  materiaDestino: string
  colaVisible: ArchivoEnCola[]
  estadoCola: {
    total: number
    pendientes: number
    procesando: number
    exitosos: number
    fallidos: number
  }
  uploadTipo: string
  setUploadTipo: (tipo: string) => void
  uploadAlcance: 'automatico' | 'toda_la_asignatura'
  setUploadAlcance: (alcance: 'automatico' | 'toda_la_asignatura') => void
  subiendo: boolean
  progresoSubida: { actual: number; total: number; nombre: string } | null
  agregarArchivos: (lista: FileList | File[] | null) => void
  quitarArchivo: (id: string) => void
  limpiarCola: () => void
  detenerSubida: () => void
  subirCola: (soloFallidos?: boolean) => Promise<void>
  forzarArchivo: (id: string) => Promise<void>
}) {
  const [arrastrando, setArrastrando] = useState(false)
  const fileInputRef = useRef<HTMLInputElement | null>(null)
  const pctSubida =
    progresoSubida && progresoSubida.total > 0
      ? Math.round(((progresoSubida.actual - 1) / progresoSubida.total) * 100)
      : 0

  return (
    <Card>
      <CardHeader className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <CardTitle className="flex flex-wrap items-center gap-2">
            <span>Subir material</span>
            {materiaDestino && (
              <Badge variant="secondary" className="font-medium">
                {materiaDestino}
              </Badge>
            )}
          </CardTitle>
          <CardDescription>
            {materiaDestino
              ? `Arrastra o elige uno o varios archivos para ${materiaDestino}. Se convierten en notas, se quitan datos personales y se alinean con su clase.`
              : 'Crea o selecciona una asignatura arriba para subir material.'}
          </CardDescription>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2">
            <label
              htmlFor="upload-tipo"
              className="text-xs font-medium text-slate-600 dark:text-slate-400 whitespace-nowrap"
            >
              Tipo:
            </label>
            <select
              id="upload-tipo"
              value={uploadTipo}
              onChange={(e) => setUploadTipo(e.target.value)}
              disabled={subiendo || !materiaDestino}
              className="h-9 rounded-md border border-slate-200 bg-white px-2.5 text-xs font-medium text-slate-900 shadow-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 disabled:opacity-50 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-200"
            >
              <option value="material_complementario">Material de estudio</option>
              <option value="actividad">Actividad o práctica</option>
              <option value="diapositiva">Diapositivas</option>
              <option value="lectura">Lectura o artículo</option>
            </select>
          </div>

          <div className="flex items-center gap-2">
            <label
              htmlFor="upload-alcance"
              className="text-xs font-medium text-slate-600 dark:text-slate-400 whitespace-nowrap"
            >
              Alcance:
            </label>
            <select
              id="upload-alcance"
              value={uploadAlcance}
              onChange={(e) =>
                setUploadAlcance(e.target.value as 'automatico' | 'toda_la_asignatura')
              }
              disabled={subiendo || !materiaDestino}
              className="h-9 rounded-md border border-slate-200 bg-white px-2.5 text-xs font-medium text-slate-900 shadow-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 disabled:opacity-50 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-200"
            >
              <option value="automatico">Automático (IA)</option>
              <option value="toda_la_asignatura">Toda la asignatura</option>
            </select>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <input
          ref={fileInputRef}
          id="upload-material-files"
          type="file"
          multiple
          accept={EXTENSIONES_MATERIAL.join(',')}
          onChange={(e) => {
            agregarArchivos(e.target.files)
            e.target.value = ''
          }}
          className="sr-only"
          disabled={subiendo || !materiaDestino}
        />

        <div
          onDragOver={(e) => {
            e.preventDefault()
            if (!subiendo && materiaDestino) setArrastrando(true)
          }}
          onDragLeave={() => setArrastrando(false)}
          onDrop={(e) => {
            e.preventDefault()
            setArrastrando(false)
            if (!subiendo && materiaDestino) {
              agregarArchivos(e.dataTransfer.files)
            }
          }}
          className={cn(
            'flex flex-col items-center justify-center gap-2 rounded-lg border-2 border-dashed px-4 py-6 text-center transition-colors',
            arrastrando
              ? 'border-indigo-500 bg-indigo-50/60 dark:border-indigo-400 dark:bg-indigo-950/30'
              : 'border-slate-200 bg-slate-50/60 dark:border-slate-800 dark:bg-slate-950/40',
            (!materiaDestino || subiendo) && 'opacity-60'
          )}
        >
          <Upload className="h-6 w-6 text-indigo-500" />
          <p className="text-sm font-medium text-slate-800 dark:text-slate-200">
            Arrastra aquí tus archivos o selecciónalos desde tu equipo
          </p>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Puedes agregar varios a la vez ({EXTENSIONES_MATERIAL.join(', ')})
          </p>
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={subiendo || !materiaDestino}
            onClick={() => fileInputRef.current?.click()}
            className="mt-1 gap-1.5"
          >
            <FileUp className="h-4 w-4" />
            Seleccionar archivos
          </Button>
        </div>

        {subiendo && progresoSubida && (
          <div className="space-y-1.5 rounded-md border border-indigo-200 bg-indigo-50/40 p-3 dark:border-indigo-900 dark:bg-indigo-950/20">
            <div className="flex items-center justify-between gap-2 text-xs font-medium text-indigo-900 dark:text-indigo-200">
              <span className="truncate">
                Procesando {progresoSubida.actual} de {progresoSubida.total}: {progresoSubida.nombre}
              </span>
              <span className="shrink-0">{pctSubida}%</span>
            </div>
            <Progress value={pctSubida} className="h-2" />
          </div>
        )}

        {colaVisible.length > 0 && (
          <div className="space-y-3">
            <ul className="divide-y divide-slate-100 rounded-lg border border-slate-200 bg-white dark:divide-slate-800 dark:border-slate-800 dark:bg-slate-950/40">
              {colaVisible.map((item) => (
                <li key={item.id} className="flex flex-col gap-1 px-3 py-2.5 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex min-w-0 items-center gap-2">
                      <FileText className="h-4 w-4 shrink-0 text-indigo-500" />
                      <span className="truncate font-medium text-slate-900 dark:text-slate-100">
                        {item.file.name}
                      </span>
                      <span className="shrink-0 text-slate-400">
                        {formatearTamano(item.file.size)}
                      </span>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      {item.estado === 'pendiente' && (
                        <Badge variant="outline" className="text-[11px]">
                          En cola
                        </Badge>
                      )}
                      {item.estado === 'procesando' && (
                        <Badge variant="secondary" className="gap-1.5 text-[11px]">
                          <span className="h-3 w-3 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent" />
                          Procesando…
                        </Badge>
                      )}
                      {item.estado === 'ok' && (
                        <Badge className="gap-1 bg-emerald-600 text-white text-[11px]">
                          <CheckCircle2 className="h-3 w-3" />
                          {item.resultado?.alineacion?.alcance === 'toda_la_asignatura'
                            ? 'Toda la asignatura'
                            : item.resultado?.alineacion?.alcance === 'varias_clases' &&
                                (item.resultado.alineacion.clases_asignadas?.length ?? 0) > 1
                              ? `${item.resultado.alineacion.clases_asignadas?.length} clases (${item.resultado.alineacion.peso_afinidad ?? 0}%)`
                              : `Clase ${item.resultado?.alineacion?.clase_asignada ?? 'X'} (${item.resultado?.alineacion?.peso_afinidad ?? 0}%)`}
                        </Badge>
                      )}
                      {item.estado === 'error' && item.duplicado && (
                        <Badge className="bg-amber-500/15 text-amber-700 border border-amber-300 dark:text-amber-300 dark:border-amber-800 text-[11px]">
                          Duplicado
                        </Badge>
                      )}
                      {item.estado === 'error' && !item.duplicado && (
                        <Badge variant="destructive" className="text-[11px]">
                          Error
                        </Badge>
                      )}
                      {!subiendo && (
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          onClick={() => quitarArchivo(item.id)}
                          aria-label={`Quitar ${item.file.name}`}
                          className="h-7 w-7 text-slate-400 hover:text-slate-700 dark:hover:text-slate-200"
                        >
                          <X className="h-3.5 w-3.5" />
                        </Button>
                      )}
                    </div>
                  </div>

                  {item.estado === 'ok' && item.resultado?.aviso && (
                    <div className="flex items-start gap-1.5 text-amber-700 dark:text-amber-300 pl-6">
                      <AlertCircle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                      <span>{item.resultado.aviso}</span>
                    </div>
                  )}
                  {item.estado === 'error' && item.error && (
                    <div
                      className={cn(
                        'flex flex-col gap-2 pl-6',
                        item.duplicado
                          ? 'text-amber-700 dark:text-amber-300'
                          : 'text-rose-600 dark:text-rose-400'
                      )}
                    >
                      <div className="flex items-start gap-1.5">
                        <AlertCircle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                        <span>{item.error}</span>
                      </div>
                      {item.duplicado && !subiendo && (
                        <div className="flex flex-wrap items-center gap-2">
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            className="h-7 px-2.5 text-xs"
                            onClick={() => void forzarArchivo(item.id)}
                          >
                            Subir de todas formas
                          </Button>
                          <Button
                            type="button"
                            variant="ghost"
                            size="sm"
                            className="h-7 px-2.5 text-xs text-slate-500"
                            onClick={() => quitarArchivo(item.id)}
                          >
                            Omitir
                          </Button>
                        </div>
                      )}
                    </div>
                  )}
                </li>
              ))}
            </ul>

            <div className="flex flex-wrap items-center gap-2">
              {subiendo ? (
                <Button
                  type="button"
                  variant="destructive"
                  size="sm"
                  onClick={detenerSubida}
                  className="gap-1.5"
                >
                  <Pause className="h-4 w-4" />
                  Detener después del actual
                </Button>
              ) : (
                <>
                  {estadoCola.pendientes > 0 && (
                    <Button
                      type="button"
                      size="sm"
                      disabled={!materiaDestino}
                      onClick={() => void subirCola(false)}
                      className="gap-1.5 bg-indigo-600 hover:bg-indigo-500 text-white"
                    >
                      <FileUp className="h-4 w-4" />
                      Convertir en {estadoCola.pendientes === 1 ? 'nota' : `notas (${estadoCola.pendientes})`}{' '}
                      <AvisoIA />
                    </Button>
                  )}
                  {estadoCola.fallidos > 0 && (
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={!materiaDestino}
                      onClick={() => void subirCola(true)}
                      className="gap-1.5"
                    >
                      <RotateCw className="h-4 w-4" />
                      Reintentar fallidos ({estadoCola.fallidos})
                    </Button>
                  )}
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={limpiarCola}
                    className="text-slate-500"
                  >
                    Limpiar lista
                  </Button>
                </>
              )}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

/** Notas generadas al cerrar sesiones de tutoría, visibles y descargables en la web. */
export function TablaNotasTutoria({
  notas,
  onVerNotaId,
}: {
  notas: NotaMarkdownResumen[]
  onVerNotaId: (id: string) => void
}) {
  if (notas.length === 0) return null
  return (
    <Card>
      <CardHeader>
        <CardTitle>Notas de tutoría ({notas.length})</CardTitle>
        <CardDescription>
          Resúmenes guardados al finalizar tus sesiones de tutoría; puedes leerlos o descargar su archivo .md.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <ul className="divide-y divide-slate-100 rounded-lg border border-slate-200 dark:divide-slate-800 dark:border-slate-800">
          {notas.map((n) => (
            <li key={n.id} className="flex items-center justify-between gap-3 px-4 py-3 text-sm">
              <div className="flex min-w-0 items-center gap-2.5">
                <BookOpen className="h-4 w-4 shrink-0 text-indigo-500" />
                <div className="min-w-0">
                  <p className="truncate font-medium text-slate-900 dark:text-slate-100">
                    {n.titulo || n.archivo}
                  </p>
                  <p className="truncate font-mono text-xs text-slate-500">{n.archivo}</p>
                </div>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                {n.materia && <Badge variant="outline">{n.materia}</Badge>}
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  className="gap-1.5"
                  onClick={() => onVerNotaId(n.id)}
                >
                  <Eye className="h-4 w-4" />
                  Ver nota
                </Button>
              </div>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  )
}

/** Tarjetas «Archivos encontrados en carpetas» tras revisar las carpetas. */
export function EscaneosEncontrados({ escaneos }: { escaneos: EscaneoMaterial[] }) {
  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold tracking-tight text-slate-900 dark:text-white">
        Archivos encontrados en carpetas
      </h2>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {escaneos.map((esc, i) => (
          <Card key={i} className={!esc.existe ? 'border-dashed opacity-75' : ''}>
            <CardHeader className="p-4 pb-2">
              <div className="flex items-center justify-between">
                <CardTitle as="h3" className="text-sm font-semibold">{esc.materia}</CardTitle>
                <Badge variant={esc.existe ? 'secondary' : 'destructive'}>
                  {esc.existe ? `${esc.pendientes.length} nuevos` : 'No existe la carpeta'}
                </Badge>
              </div>
            </CardHeader>
            <CardContent className="p-4 pt-1 text-xs space-y-1 text-slate-500">
              <div className="flex justify-between">
                <span>Archivos totales:</span>
                <strong className="text-slate-700 dark:text-slate-300">{esc.total}</strong>
              </div>
              <div className="flex justify-between">
                <span>Ya procesados:</span>
                <strong className="text-emerald-600">{esc.omitidos}</strong>
              </div>
              <div className="flex justify-between">
                <span>No soportados:</span>
                <strong className="text-amber-600">{esc.no_soportados}</strong>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  )
}
