import type React from 'react'
import { AlertCircle, CheckCircle2, FileText, FileUp, RotateCw, Trash2 } from 'lucide-react'
import type { EscaneoMaterial, IngestarResponse, MaterialRegistrado } from '@/api/types'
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
import { ultimoTramo } from '@/lib/rutas'

/** Tabla «Materiales convertidos en notas», con los botones de subir y actualizar. */
export function TablaMateriales({
  registradosFiltrados,
  mostrarSubida,
  setMostrarSubida,
  cargandoRegistrados,
  setCargandoRegistrados,
  cargarRegistrados,
  eliminandoArchivo,
  handleEliminarMaterial,
}: {
  registradosFiltrados: MaterialRegistrado[]
  mostrarSubida: boolean
  setMostrarSubida: React.Dispatch<React.SetStateAction<boolean>>
  cargandoRegistrados: boolean
  setCargandoRegistrados: (cargando: boolean) => void
  cargarRegistrados: () => Promise<void>
  eliminandoArchivo: string | null
  handleEliminarMaterial: (archivo: string) => void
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
            variant={mostrarSubida ? 'secondary' : 'default'}
            size="sm"
            onClick={() => setMostrarSubida((v) => !v)}
            className="gap-1.5"
          >
            <FileUp className="h-4 w-4" />
            {mostrarSubida ? 'Cerrar subida' : 'Subir un archivo'}
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => { setCargandoRegistrados(true); void cargarRegistrados(); }}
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
          <div className="rounded-lg border border-slate-200 dark:border-slate-800">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Archivo</TableHead>
                  <TableHead className="w-40">Asignatura</TableHead>
                  <TableHead className="w-32">Tipo</TableHead>
                  <TableHead>Nota de Obsidian</TableHead>
                  <TableHead className="w-16 text-right">Acción</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {registradosFiltrados.map((m, idx) => {
                  const nombreArchivo = m.archivo || m.nombre || `material_${idx}`
                  const estaEliminando = eliminandoArchivo === nombreArchivo
                  return (
                    <TableRow key={idx}>
                      <TableCell className="font-medium text-slate-900 dark:text-slate-100 flex items-center gap-2">
                        <FileText className="h-4 w-4 text-indigo-500 shrink-0" />
                        <span className="truncate max-w-xs">{nombreArchivo}</span>
                      </TableCell>
                      <TableCell>
                        <Badge variant="outline">{m.materia}</Badge>
                      </TableCell>
                      <TableCell className="text-xs text-slate-500">
                        {m.tipo || 'complementario'}
                      </TableCell>
                      <TableCell className="font-mono text-xs text-slate-500 truncate max-w-xs">
                        <span title={m.nota || undefined}>{ultimoTramo(m.nota) || '—'}</span>
                      </TableCell>
                      <TableCell className="text-right">
                        <Button
                          variant="ghost"
                          size="icon"
                          disabled={estaEliminando}
                          onClick={() => handleEliminarMaterial(nombreArchivo)}
                          title="Desvincular y eliminar nota en Obsidian"
                          className="h-8 w-8 text-slate-400 hover:text-red-600"
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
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

/** Formulario «Subir un archivo suelto» y el resultado de la última subida. */
export function FormularioSubida({
  materias,
  handleUploadIndividual,
  uploadMateria,
  setUploadMateria,
  uploadTipo,
  setUploadTipo,
  uploadFile,
  setUploadFile,
  subiendo,
  resultadoSubida,
}: {
  materias: string[]
  handleUploadIndividual: (e: React.FormEvent) => void
  uploadMateria: string
  setUploadMateria: (materia: string) => void
  uploadTipo: string
  setUploadTipo: (tipo: string) => void
  uploadFile: File | null
  setUploadFile: (archivo: File | null) => void
  subiendo: boolean
  resultadoSubida: IngestarResponse | null
}) {
  return (
    <Card>
    <CardHeader>
      <CardTitle>Subir un archivo suelto</CardTitle>
      <CardDescription>
        Se convierte en nota, se quitan los datos personales y se asigna a la clase que corresponda.
      </CardDescription>
    </CardHeader>
    <CardContent>
      <form onSubmit={handleUploadIndividual} className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label htmlFor="subida-asignatura" className="text-xs font-medium text-slate-600 dark:text-slate-400">
              Asignatura
            </label>
            <select
              id="subida-asignatura"
              value={uploadMateria}
              onChange={(e) => setUploadMateria(e.target.value)}
              className="mt-1 h-9 w-full rounded-md border border-slate-200 bg-white px-3 text-xs font-medium text-slate-900 shadow-sm focus:outline-none focus:ring-1 focus:ring-indigo-500 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-200"
              required
            >
              {materias.length === 0 ? (
                <option value="">Sin asignaturas registradas</option>
              ) : (
                materias.map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))
              )}
            </select>
          </div>

          <div>
            <label htmlFor="subida-tipo" className="text-xs font-medium text-slate-600 dark:text-slate-400">
              Tipo
            </label>
            <select
              id="subida-tipo"
              value={uploadTipo}
              onChange={(e) => setUploadTipo(e.target.value)}
              className="mt-1 h-9 w-full rounded-md border border-slate-200 bg-white px-3 text-xs font-medium text-slate-900 shadow-sm focus:outline-none focus:ring-1 focus:ring-indigo-500 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-200"
            >
              <option value="material_complementario">Material de Estudio / Complementario</option>
              <option value="actividad">Actividad o práctica</option>
              <option value="diapositiva">Diapositivas</option>
              <option value="lectura">Lectura o artículo</option>
            </select>
          </div>

          <div>
            <label htmlFor="subida-archivo" className="text-xs font-medium text-slate-600 dark:text-slate-400">
              Archivo (.pdf, .docx, .pptx, .txt, .md)
            </label>
            <Input
              id="subida-archivo"
              type="file"
              accept=".pdf,.docx,.pptx,.txt,.md"
              onChange={(e) => {
                if (e.target.files && e.target.files[0]) {
                  setUploadFile(e.target.files[0])
                }
              }}
              className="mt-1"
              required
            />
          </div>
        </div>

        <Button
          type="submit"
          disabled={subiendo || !uploadFile}
          className="gap-2 bg-indigo-600 hover:bg-indigo-500 text-white"
        >
          {subiendo ? (
            <>
              <div className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
              Procesando…
            </>
          ) : (
            <>
              <FileUp className="h-4 w-4" /> Convertir en nota
            </>
          )}
        </Button>
      </form>

      {/* Resultado de la Subida */}
      {resultadoSubida && (
        <div className="mt-6 rounded-lg border border-emerald-200 bg-emerald-50/50 p-4 dark:border-emerald-900 dark:bg-emerald-950/20">
          <div className="flex items-center gap-2 text-sm font-semibold text-emerald-800 dark:text-emerald-300">
            <CheckCircle2 className="h-4 w-4" />
            Material convertido en nota: {resultadoSubida.archivo}
          </div>
          {resultadoSubida.aviso && (
            <div className="mt-2 flex items-start gap-1.5 rounded border border-amber-300 bg-amber-50 p-2 text-xs text-amber-800 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-300">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-amber-600" />
              <span>{resultadoSubida.aviso}</span>
            </div>
          )}
          <div className="mt-2 grid gap-2 sm:grid-cols-2 text-xs text-emerald-700 dark:text-emerald-400">
            <div>
              <span className="font-medium">Alineación Curricular:</span> Clase{' '}
              {resultadoSubida.alineacion?.clase_asignada ?? 'X'} (Afinidad:{' '}
              {resultadoSubida.alineacion?.peso_afinidad ?? 0}%)
            </div>
            <div>
              <span className="font-medium">Destino Obsidian:</span>{' '}
              <span className="font-mono text-[11px] truncate block" title={resultadoSubida.ruta_salida}>
                {ultimoTramo(resultadoSubida.ruta_salida)}
              </span>
            </div>
          </div>
        </div>
      )}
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
