import { AlertCircle, Check, Edit2, Plus, Sparkles, Trash2, UploadCloud, X } from 'lucide-react'
import type { ClaseCronograma, MateriaItem } from '@/api/types'
import { AvisoIA } from '@/components/AvisoIA'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { describirCorte } from '@/lib/parciales'
import type { EstadoSilabos } from './useSilabos'

/** Cabecera de la asignatura activa: nombre (renombrable), número de clases y acciones. */
export function CabeceraAsignatura({
  clasesCronograma,
  handleRenombrarMateria,
  materiaSeleccionadaObj,
  mostrandoSubirSilabo,
  nuevoNombreMateria,
  renombrando,
  setMostrandoNuevaClase,
  setMostrandoSubirSilabo,
  setNuevoNombreMateria,
  setRenombrando,
}: Omit<Pick<EstadoSilabos, 'clasesCronograma' | 'handleRenombrarMateria' | 'materiaSeleccionadaObj' | 'mostrandoSubirSilabo' | 'nuevoNombreMateria' | 'renombrando' | 'setMostrandoNuevaClase' | 'setMostrandoSubirSilabo' | 'setNuevoNombreMateria' | 'setRenombrando'>, 'materiaSeleccionadaObj'> & {
  materiaSeleccionadaObj: MateriaItem
}) {
  return (
    <CardHeader className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div className="min-w-0 space-y-1">
        <div className="flex min-w-0 items-center gap-2">
          {renombrando ? (
            <div className="flex items-center gap-2">
              <Input
                value={nuevoNombreMateria}
                onChange={(e) => setNuevoNombreMateria(e.target.value)}
                className="h-8 text-sm font-semibold max-w-sm"
              />
              <Button size="sm" onClick={handleRenombrarMateria} className="h-8 gap-1">
                <Check className="h-3.5 w-3.5" /> Guardar
              </Button>
              <Button
                size="sm"
                variant="ghost"
                onClick={() => setRenombrando(false)}
                className="h-8"
              >
                <X className="h-3.5 w-3.5" />
              </Button>
            </div>
          ) : (
            <>
              <CardTitle className="min-w-0 text-xl [overflow-wrap:anywhere]">
                {materiaSeleccionadaObj.nombre}
              </CardTitle>
              <Button
                variant="ghost"
                size="icon"
                onClick={() => { setNuevoNombreMateria(materiaSeleccionadaObj?.nombre || ""); setRenombrando(true); }}
                title="Renombrar asignatura"
                className="h-7 w-7 text-slate-400 hover:text-slate-600"
              >
                <Edit2 className="h-3.5 w-3.5" />
              </Button>
            </>
          )}
        </div>
        <CardDescription>
          {clasesCronograma.length} {clasesCronograma.length === 1 ? 'clase' : 'clases'} en el cronograma
        </CardDescription>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <Button
          variant={mostrandoSubirSilabo ? 'secondary' : 'default'}
          size="sm"
          onClick={() => setMostrandoSubirSilabo(!mostrandoSubirSilabo)}
          className="gap-1.5 text-xs"
        >
          <UploadCloud className="h-3.5 w-3.5" />
          {mostrandoSubirSilabo ? 'Volver a clases' : 'Subir sílabo'}
        </Button>
        <Button
          variant="outline"
          size="sm"
          onClick={() => setMostrandoNuevaClase(true)}
          className="gap-1.5 text-xs"
        >
          <Plus className="h-3.5 w-3.5" /> Añadir clase
        </Button>
      </div>
    </CardHeader>
  )
}

/** «Fin de cada parcial»: cortes guardados y formulario para añadir uno. */
export function PanelParciales({
  clasesCronograma,
  editandoParciales,
  handleEliminarParcial,
  handleGuardarParcial,
  nuevoParcialHasta,
  nuevoParcialNombre,
  parciales,
  setEditandoParciales,
  setNuevoParcialHasta,
  setNuevoParcialNombre,
}: Pick<EstadoSilabos, 'clasesCronograma' | 'editandoParciales' | 'handleEliminarParcial' | 'handleGuardarParcial' | 'nuevoParcialHasta' | 'nuevoParcialNombre' | 'parciales' | 'setEditandoParciales' | 'setNuevoParcialHasta' | 'setNuevoParcialNombre'>) {
  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50/50 p-4 dark:border-slate-800 dark:bg-slate-900/50 space-y-3">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div className="min-w-0">
          <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
            Fin de cada parcial
          </h3>
          <p className="text-xs text-slate-500">
            Elige la última clase de cada parcial: sirve para generar guías de todo el parcial.
          </p>
        </div>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setEditandoParciales(!editandoParciales)}
          className="text-xs h-7"
        >
          {editandoParciales ? 'Cerrar' : '+ Añadir / editar parciales'}
        </Button>
      </div>

      {parciales.length > 0 && (
        <div className="flex flex-wrap gap-2 pt-1">
          {parciales.map((p) => (
            <div
              key={p.nombre}
              className="flex items-center gap-1.5 rounded-full border border-indigo-200 bg-white px-3 py-1 text-xs font-medium text-indigo-900 dark:border-indigo-800 dark:bg-slate-950 dark:text-indigo-200"
            >
              <span>{p.nombre}: hasta {describirCorte(clasesCronograma, p.hasta)}</span>
              <button
                type="button"
                onClick={() => handleEliminarParcial(p.nombre)}
                className="ml-1 text-slate-400 hover:text-red-600"
              >
                <X className="h-3 w-3" />
              </button>
            </div>
          ))}
        </div>
      )}

      {editandoParciales && (
        <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-200 dark:border-slate-800">
          <Input
            value={nuevoParcialNombre}
            onChange={(e) => setNuevoParcialNombre(e.target.value)}
            placeholder="Ej. Parcial 1"
            className="h-8 text-xs w-36"
          />
          <select
            value={nuevoParcialHasta}
            onChange={(e) => setNuevoParcialHasta(e.target.value)}
            className="h-8 rounded-md border border-slate-200 bg-white px-2 text-xs font-medium text-slate-900 shadow-sm focus:outline-none focus:ring-1 focus:ring-indigo-500 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-200 max-w-xs"
          >
            <option value="">Selecciona clase límite…</option>
            {clasesCronograma.map((c, i) => (
              <option key={c.id || i} value={c.id ? String(c.id) : String(i)}>
                {c.fecha ? `[${c.fecha}] ` : ''}{c.tema}
              </option>
            ))}
          </select>
          <Button size="sm" onClick={handleGuardarParcial} disabled={!nuevoParcialNombre.trim() || !nuevoParcialHasta.trim()} className="h-8 text-xs">
            Guardar parcial
          </Button>
        </div>
      )}
    </div>
  )
}

/** Formulario para añadir una clase a mano. */
export function FormularioNuevaClase({
  guardandoClase,
  handleAgregarNuevaClase,
  materiaSeleccionadaObj,
  nuevaClaseFecha,
  nuevaClaseSemana,
  nuevaClaseTema,
  setMostrandoNuevaClase,
  setNuevaClaseFecha,
  setNuevaClaseSemana,
  setNuevaClaseTema,
}: Omit<Pick<EstadoSilabos, 'guardandoClase' | 'handleAgregarNuevaClase' | 'materiaSeleccionadaObj' | 'nuevaClaseFecha' | 'nuevaClaseSemana' | 'nuevaClaseTema' | 'setMostrandoNuevaClase' | 'setNuevaClaseFecha' | 'setNuevaClaseSemana' | 'setNuevaClaseTema'>, 'materiaSeleccionadaObj'> & {
  materiaSeleccionadaObj: MateriaItem
}) {
  return (
    <div className="rounded-lg border border-indigo-200 bg-indigo-50/40 p-4 dark:border-indigo-900 dark:bg-indigo-950/20 space-y-3">
      <h4 className="text-xs font-semibold text-indigo-900 dark:text-indigo-200">
        Nueva clase para {materiaSeleccionadaObj.nombre}
      </h4>
      <div className="grid gap-3 sm:grid-cols-4">
        <div className="sm:col-span-2">
          <Input
            placeholder="Tema de la clase"
            value={nuevaClaseTema}
            onChange={(e) => setNuevaClaseTema(e.target.value)}
            className="h-8 text-xs"
          />
        </div>
        <div>
          <Input
            placeholder="Fecha (dd/mm/aaaa)"
            value={nuevaClaseFecha}
            onChange={(e) => setNuevaClaseFecha(e.target.value)}
            className="h-8 text-xs"
          />
        </div>
        <div>
          <Input
            placeholder="Semana (ej. 1)"
            value={nuevaClaseSemana}
            onChange={(e) => setNuevaClaseSemana(e.target.value)}
            className="h-8 text-xs"
          />
        </div>
      </div>
      <div className="flex justify-end gap-2">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setMostrandoNuevaClase(false)}
          className="h-8 text-xs"
        >
          Cancelar
        </Button>
        <Button
          size="sm"
          onClick={handleAgregarNuevaClase}
          disabled={guardandoClase}
          className="h-8 text-xs bg-indigo-600 hover:bg-indigo-500 text-white"
        >
          Guardar clase
        </Button>
      </div>
    </div>
  )
}

/** Formulario para editar la clase elegida. */
export function FormularioEditarClase({
  claseEnEdicion,
  guardandoClase,
  handleGuardarEdicionClase,
  setClaseEnEdicion,
}: Omit<
  Pick<EstadoSilabos, 'claseEnEdicion' | 'guardandoClase' | 'handleGuardarEdicionClase' | 'setClaseEnEdicion'>,
  'claseEnEdicion'
> & { claseEnEdicion: ClaseCronograma }) {
  return (
    <div className="rounded-lg border border-amber-200 bg-amber-50/50 p-4 dark:border-amber-900 dark:bg-amber-950/20 space-y-3">
      <h4 className="text-xs font-semibold text-amber-900 dark:text-amber-200">
        Editar Clase: {claseEnEdicion.tema}
      </h4>
      <div className="grid gap-3 sm:grid-cols-3">
        <div className="sm:col-span-2">
          <label className="text-[11px] text-slate-500">Tema</label>
          <Input
            value={claseEnEdicion.tema}
            onChange={(e) =>
              setClaseEnEdicion({ ...claseEnEdicion, tema: e.target.value })
            }
            className="h-8 text-xs mt-1"
          />
        </div>
        <div>
          <label className="text-[11px] text-slate-500">Fecha</label>
          <Input
            value={claseEnEdicion.fecha || ''}
            onChange={(e) =>
              setClaseEnEdicion({ ...claseEnEdicion, fecha: e.target.value })
            }
            className="h-8 text-xs mt-1"
          />
        </div>
      </div>
      <div>
        <label className="text-[11px] text-slate-500">Contenido o Resumen</label>
        <Input
          value={claseEnEdicion.contenido || ''}
          onChange={(e) =>
            setClaseEnEdicion({ ...claseEnEdicion, contenido: e.target.value })
          }
          placeholder="Contenido teórico abordado"
          className="h-8 text-xs mt-1"
        />
      </div>
      <div className="flex justify-end gap-2 pt-1">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setClaseEnEdicion(null)}
          className="h-8 text-xs"
        >
          Cancelar
        </Button>
        <Button
          size="sm"
          onClick={handleGuardarEdicionClase}
          disabled={guardandoClase}
          className="h-8 text-xs bg-amber-600 hover:bg-amber-500 text-white"
        >
          Actualizar
        </Button>
      </div>
    </div>
  )
}

/** Tabla de clases del cronograma (o el aviso de cronograma vacío con sus atajos). */
export function TablaClases({
  cargandoClases,
  clasesCronograma,
  generando,
  handleEliminarClase,
  handleGenerarConIA,
  handleToggleEstadoClase,
  setClaseEnEdicion,
  setMostrandoNuevaClase,
  setMostrandoSubirSilabo,
}: Pick<EstadoSilabos, 'cargandoClases' | 'clasesCronograma' | 'generando' | 'handleEliminarClase' | 'handleGenerarConIA' | 'handleToggleEstadoClase' | 'setClaseEnEdicion' | 'setMostrandoNuevaClase' | 'setMostrandoSubirSilabo'>) {
  return (
    <>
      {cargandoClases ? (
        <div className="py-8 text-center text-sm text-slate-500">
          Cargando clases del cronograma…
        </div>
      ) : clasesCronograma.length === 0 ? (
        <div className="rounded-lg border border-slate-200/80 bg-slate-50/50 p-6 text-center text-slate-500 dark:border-slate-800 dark:bg-slate-900/50">
          <AlertCircle className="mx-auto h-8 w-8 text-slate-400" />
          <p className="mt-2 text-sm font-medium text-slate-800 dark:text-slate-200">
            No hay clases registradas en este cronograma
          </p>
          <p className="mt-1 text-xs text-slate-400">
            Sube el sílabo oficial para estructurar las sesiones automáticamente o añade clases manualmente.
          </p>
          <div className="mt-4 flex flex-wrap justify-center gap-3">
            <Button
              size="sm"
              onClick={() => setMostrandoSubirSilabo(true)}
              className="gap-1.5 text-xs bg-indigo-600 hover:bg-indigo-500 text-white"
            >
              <UploadCloud className="h-3.5 w-3.5" /> Subir sílabo
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setMostrandoNuevaClase(true)}
              className="gap-1.5 text-xs"
            >
              <Plus className="h-3.5 w-3.5" /> Añadir clase
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={handleGenerarConIA}
              disabled={generando}
              className="gap-1.5 text-xs"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {generando ? (
                'Generando…'
              ) : (
                <>
                  Generar con IA <AvisoIA />
                </>
              )}
            </Button>
          </div>
          <p className="mt-3 text-xs text-slate-500">
            «Generar con IA» propone unas 10 clases de introducción a la materia (nivel medio) que
            puedes revisar antes de guardar.
          </p>
        </div>
      ) : (
        <div className="rounded-lg border border-slate-200 dark:border-slate-800">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-12 text-center">#</TableHead>
                <TableHead className="w-24">Fecha</TableHead>
                <TableHead>Tema académico</TableHead>
                <TableHead className="w-28 text-center">Estado</TableHead>
                <TableHead className="w-24 text-center">Materiales</TableHead>
                <TableHead className="w-20 text-right">Acción</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {clasesCronograma.map((c, idx) => {
                const completada = c.estado?.toLowerCase() === 'completado'
                return (
                  <TableRow key={c.id || idx}>
                    <TableCell className="text-center font-mono text-xs text-slate-400">
                      {c.clase ?? idx + 1}
                    </TableCell>
                    <TableCell className="text-xs text-slate-500">
                      {c.fecha || '—'}
                    </TableCell>
                    <TableCell>
                      <span className="font-medium text-slate-900 dark:text-slate-100 text-sm">
                        {c.tema}
                      </span>
                      {c.contenido && (
                        <p className="text-xs text-slate-500 truncate max-w-md">
                          {c.contenido}
                        </p>
                      )}
                    </TableCell>
                    <TableCell className="text-center">
                      <button
                        type="button"
                        onClick={() => handleToggleEstadoClase(c)}
                        className="cursor-pointer transition-transform hover:scale-105"
                        title="Haz clic para alternar entre pendiente y completado"
                      >
                        <Badge variant={completada ? 'success' : 'secondary'}>
                          {completada ? 'Completado' : 'Pendiente'}
                        </Badge>
                      </button>
                    </TableCell>
                    <TableCell className="text-center text-xs text-slate-500">
                      {c.materiales_asociados?.length || 0}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex items-center justify-end gap-1">
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => setClaseEnEdicion(c)}
                          title="Editar clase"
                          className="h-7 w-7 text-slate-400 hover:text-slate-700"
                        >
                          <Edit2 className="h-3.5 w-3.5" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => handleEliminarClase(c)}
                          title="Eliminar clase"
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
    </>
  )
}

/** Zona peligrosa: vaciar el cronograma o eliminar la asignatura. */
export function ZonaPeligrosaAsignatura({
  handleEliminarCronograma,
  handleEliminarMateria,
  materiaSeleccionadaObj,
}: Omit<Pick<EstadoSilabos, 'handleEliminarCronograma' | 'handleEliminarMateria' | 'materiaSeleccionadaObj'>, 'materiaSeleccionadaObj'> & {
  materiaSeleccionadaObj: MateriaItem
}) {
  return (
    <div className="rounded-lg border border-rose-200 bg-rose-50/20 p-5 dark:border-rose-950 dark:bg-rose-950/10">
      <h3 className="text-sm font-semibold text-rose-900 dark:text-rose-200">
        Zona peligrosa
      </h3>
      <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
        Acciones destructivas e irreversibles para los datos de esta asignatura.
      </p>
      <div className="mt-4 flex flex-wrap items-center gap-3">
        <Button
          variant="outline"
          size="sm"
          onClick={handleEliminarCronograma}
          className="h-auto max-w-full gap-1.5 whitespace-normal break-words py-1.5 text-left text-xs text-amber-700 border-amber-300 hover:bg-amber-50 dark:text-amber-400 dark:border-amber-900/60 dark:hover:bg-amber-950/40"
        >
          <span className="min-w-0 [overflow-wrap:anywhere]">
            Vaciar cronograma de {materiaSeleccionadaObj.nombre}
          </span>
        </Button>
        <Button
          variant="outline"
          size="sm"
          onClick={handleEliminarMateria}
          className="h-auto max-w-full gap-1.5 whitespace-normal break-words py-1.5 text-left text-xs text-rose-600 border-rose-200 hover:bg-rose-50 dark:border-rose-900/60 dark:hover:bg-rose-950/40"
        >
          <Trash2 className="h-3.5 w-3.5 shrink-0" />
          <span className="min-w-0 [overflow-wrap:anywhere]">
            Eliminar asignatura {materiaSeleccionadaObj.nombre}
          </span>
        </Button>
      </div>
    </div>
  )
}
