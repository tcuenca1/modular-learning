import { FileText, Save, Trash2, UploadCloud } from 'lucide-react'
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
import { Input } from '@/components/ui/input'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import type { EstadoSilabos } from './useSilabos'

/** «Subir e importar sílabo»: arrastrar o elegir el archivo, asignatura y extraer. */
export function PanelSubirSilabo({
  extracting,
  file,
  handleDragLeave,
  handleDragOver,
  handleDrop,
  handleExtraer,
  handleFileInput,
  handleSelectMateriaSubida,
  isDragging,
  materiaSelect,
  materias,
  setSubidaMateria,
  subidaMateria,
}: Pick<EstadoSilabos, 'extracting' | 'file' | 'handleDragLeave' | 'handleDragOver' | 'handleDrop' | 'handleExtraer' | 'handleFileInput' | 'handleSelectMateriaSubida' | 'isDragging' | 'materiaSelect' | 'materias' | 'setSubidaMateria' | 'subidaMateria'>) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Subir e importar sílabo</CardTitle>
        <CardDescription>
          PDF, Word (.docx), Markdown o texto plano. La IA estructurará las sesiones de clase automáticamente.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          className={`relative flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 text-center transition-all ${
            isDragging
              ? 'border-indigo-600 bg-indigo-50/50 dark:border-indigo-400 dark:bg-indigo-950/20'
              : 'border-slate-200 hover:border-slate-300 dark:border-slate-800 dark:hover:border-slate-700'
          }`}
        >
          <input
            type="file"
            accept=".pdf,.docx,.md,.txt"
            onChange={handleFileInput}
            className="absolute inset-0 h-full w-full cursor-pointer opacity-0"
            id="file-upload"
          />
          <div className="flex h-12 w-12 items-center justify-center rounded-full bg-indigo-50 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-400">
            <UploadCloud className="h-6 w-6" />
          </div>
          <p className="mt-3 text-sm font-medium text-slate-900 dark:text-white">
            {file ? file.name : 'Arrastra el sílabo aquí o haz clic para elegirlo'}
          </p>
          <p className="mt-1 text-xs text-slate-400">
            {file ? `${(file.size / 1024).toFixed(1)} KB` : 'Hasta 20 MB'}
          </p>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-2">
            <div>
              <label htmlFor="silabo-asignatura" className="text-xs font-medium text-slate-600 dark:text-slate-400">
                Asignatura
              </label>
              <select
                id="silabo-asignatura"
                value={materiaSelect}
                onChange={(e) => handleSelectMateriaSubida(e.target.value)}
                className="mt-1 h-9 w-full rounded-md border border-slate-200 bg-white px-3 text-xs font-medium text-slate-900 shadow-sm focus:outline-none focus:ring-1 focus:ring-indigo-500 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-200"
              >
                {materias.map((m) => (
                  <option key={m.slug} value={m.nombre}>
                    {m.nombre}
                  </option>
                ))}
                <option value="__nueva__">Nueva asignatura…</option>
              </select>
            </div>
            {materiaSelect === '__nueva__' && (
              <div>
                <Input
                  placeholder="Nombre de la nueva asignatura"
                  value={subidaMateria}
                  onChange={(e) => setSubidaMateria(e.target.value)}
                  className="mt-1"
                  autoFocus
                />
              </div>
            )}
          </div>
          <div className="flex items-end">
            <Button
              onClick={handleExtraer}
              disabled={!file || extracting}
              className="w-full gap-2"
            >
              {extracting ? (
                <>
                  <div className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
                  Leyendo el sílabo…
                </>
              ) : (
                <>
                  <FileText className="h-4 w-4" />
                  Extraer clases <AvisoIA />
                </>
              )}
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

/** Revisión editable de las clases extraídas (o del borrador de la IA) antes de guardar. */
export function RevisionClasesExtraidas({
  clasesExtraidas,
  handleGuardarSilaboExtraido,
  origenBorrador,
  saving,
  setClasesExtraidas,
}: Pick<EstadoSilabos, 'clasesExtraidas' | 'handleGuardarSilaboExtraido' | 'origenBorrador' | 'saving' | 'setClasesExtraidas'>) {
  return (
    <Card>
      <CardHeader className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <CardTitle>
              {origenBorrador === 'ia'
                ? 'Revisa el borrador generado por IA'
                : 'Revisa las clases extraídas'}
            </CardTitle>
            <Badge variant="outline">{clasesExtraidas.length} clases</Badge>
          </div>
          <CardDescription>
            {origenBorrador === 'ia'
              ? 'Es un plan general de introducción, sin fechas ni datos de tu curso. Edita, quita o corrige lo que haga falta antes de guardar.'
              : 'Corrige lo que haga falta antes de guardar en el cronograma.'}
          </CardDescription>
        </div>
        <div className="flex items-center gap-2">
          <Button
            size="sm"
            onClick={handleGuardarSilaboExtraido}
            disabled={saving}
            className="gap-1.5 bg-emerald-600 hover:bg-emerald-500 text-white"
          >
            {saving ? (
              <>
                <div className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-white border-t-transparent" />
                Guardando…
              </>
            ) : (
              <>
                <Save className="h-4 w-4" /> Guardar cronograma
              </>
            )}
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        <div className="rounded-lg border border-slate-200 dark:border-slate-800">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-16">#</TableHead>
                <TableHead className="w-28">Semana</TableHead>
                <TableHead>Tema académico</TableHead>
                <TableHead className="w-32">Estado</TableHead>
                <TableHead className="w-16 text-right">Acción</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {clasesExtraidas.map((clase, idx) => (
                <TableRow key={idx}>
                  <TableCell className="font-semibold text-slate-500">
                    {clase.clase ?? idx + 1}
                  </TableCell>
                  <TableCell>
                    <Input
                      value={clase.semana ?? ''}
                      onChange={(e) => {
                        const val = e.target.value
                        setClasesExtraidas((prev) =>
                          prev.map((c, i) => (i === idx ? { ...c, semana: val } : c))
                        )
                      }}
                      className="h-8 text-xs"
                      placeholder="1"
                    />
                  </TableCell>
                  <TableCell>
                    <Input
                      value={clase.tema}
                      onChange={(e) => {
                        const val = e.target.value
                        setClasesExtraidas((prev) =>
                          prev.map((c, i) => (i === idx ? { ...c, tema: val } : c))
                        )
                      }}
                      className="h-8 text-sm"
                    />
                    {typeof clase.fin_parcial === 'string' && clase.fin_parcial.trim() && (
                      <p className="mt-1 flex items-center gap-2 text-xs text-amber-800 dark:text-amber-300">
                        <span>Aquí termina: {clase.fin_parcial.trim()}</span>
                        <button
                          type="button"
                          onClick={() =>
                            setClasesExtraidas((prev) =>
                              prev.map((c, i) => (i === idx ? { ...c, fin_parcial: '' } : c))
                            )
                          }
                          className="cursor-pointer underline underline-offset-2 hover:text-amber-950 dark:hover:text-amber-100"
                        >
                          quitar
                        </button>
                      </p>
                    )}
                  </TableCell>
                  <TableCell>
                    <Badge
                      variant={
                        clase.estado?.toLowerCase() === 'completado' ? 'success' : 'secondary'
                      }
                    >
                      {clase.estado || 'pendiente'}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() =>
                        setClasesExtraidas((prev) => prev.filter((_, i) => i !== idx))
                      }
                      className="h-8 w-8 text-slate-400 hover:text-red-600"
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </CardContent>
    </Card>
  )
}
