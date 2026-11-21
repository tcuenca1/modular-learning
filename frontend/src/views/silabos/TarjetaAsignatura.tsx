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
import type { CatalogoAsignaturas } from './useCatalogoAsignaturas'
import type { CronogramaAsignatura } from './useCronogramaAsignatura'
import type { SubidaSilabo } from './useSubidaSilabo'

/** Cabecera de la asignatura activa: nombre (renombrable), número de clases y acciones. */
export function CabeceraAsignatura({
  asignatura,
  renombre,
  totalClases,
  subidaAbierta,
  alAlternarSubida,
  alAnadirClase,
}: {
  asignatura: MateriaItem
  renombre: CatalogoAsignaturas['renombre']
  totalClases: number
  subidaAbierta: boolean
  alAlternarSubida: () => void
  alAnadirClase: () => void
}) {
  return (
    <CardHeader className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div className="min-w-0 space-y-1">
        <div className="flex min-w-0 items-center gap-2">
          {renombre.activo ? (
            <div className="flex items-center gap-2">
              <Input
                value={renombre.nombre}
                onChange={(e) => renombre.setNombre(e.target.value)}
                aria-label="Nuevo nombre de la asignatura"
                className="h-8 text-sm font-semibold max-w-sm"
              />
              <Button size="sm" onClick={renombre.renombrar} className="h-8 gap-1">
                <Check className="h-3.5 w-3.5" /> Guardar
              </Button>
              <Button
                size="sm"
                variant="ghost"
                onClick={renombre.cancelar}
                className="h-8"
                aria-label="Cancelar el cambio de nombre"
              >
                <X className="h-3.5 w-3.5" />
              </Button>
            </div>
          ) : (
            <>
              <CardTitle className="min-w-0 text-xl [overflow-wrap:anywhere]">
                {asignatura.nombre}
              </CardTitle>
              <Button
                variant="ghost"
                size="icon"
                onClick={renombre.empezar}
                title="Renombrar asignatura"
                className="h-7 w-7 text-slate-400 hover:text-slate-600"
              >
                <Edit2 className="h-3.5 w-3.5" />
              </Button>
            </>
          )}
        </div>
        <CardDescription>
          {totalClases} {totalClases === 1 ? 'clase' : 'clases'} en el cronograma
        </CardDescription>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <Button
          variant={subidaAbierta ? 'secondary' : 'default'}
          size="sm"
          onClick={alAlternarSubida}
          className="gap-1.5 text-xs"
        >
          <UploadCloud className="h-3.5 w-3.5" />
          {subidaAbierta ? 'Volver a clases' : 'Subir sílabo'}
        </Button>
        <Button
          variant="outline"
          size="sm"
          onClick={alAnadirClase}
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
  parciales,
  clases: clasesCronograma,
}: {
  parciales: CronogramaAsignatura['parciales']
  clases: ClaseCronograma[]
}) {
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
          onClick={parciales.alternarEdicion}
          className="text-xs h-7"
        >
          {parciales.editando ? 'Cerrar' : '+ Añadir / editar parciales'}
        </Button>
      </div>

      {parciales.lista.length > 0 && (
        <div className="flex flex-wrap gap-2 pt-1">
          {parciales.lista.map((p) => (
            <div
              key={p.nombre}
              className="flex items-center gap-1.5 rounded-full border border-indigo-200 bg-white px-3 py-1 text-xs font-medium text-indigo-900 dark:border-indigo-800 dark:bg-slate-950 dark:text-indigo-200"
            >
              <span>{p.nombre}: hasta {describirCorte(clasesCronograma, p.hasta)}</span>
              <button
                type="button"
                onClick={() => parciales.eliminar(p.nombre)}
                className="ml-1 text-slate-400 hover:text-red-600"
                aria-label={`Quitar ${p.nombre}`}
              >
                <X className="h-3 w-3" />
              </button>
            </div>
          ))}
        </div>
      )}

      {parciales.editando && (
        <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-200 dark:border-slate-800">
          <Input
            value={parciales.nombre}
            onChange={(e) => parciales.setNombre(e.target.value)}
            placeholder="Ej. Parcial 1"
            aria-label="Nombre del parcial"
            className="h-8 text-xs w-36"
          />
          <select
            value={parciales.hasta}
            onChange={(e) => parciales.setHasta(e.target.value)}
            aria-label="Última clase del parcial"
            className="h-8 rounded-md border border-slate-200 bg-white px-2 text-xs font-medium text-slate-900 shadow-sm focus:outline-none focus:ring-1 focus:ring-indigo-500 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-200 w-full min-w-0 sm:w-auto sm:max-w-xs"
          >
            <option value="">Selecciona clase límite…</option>
            {clasesCronograma.map((c, i) => (
              <option key={c.id || i} value={c.id ? String(c.id) : String(i)}>
                {c.fecha ? `[${c.fecha}] ` : ''}{c.tema}
              </option>
            ))}
          </select>
          <Button size="sm" onClick={parciales.guardar} disabled={!parciales.nombre.trim() || !parciales.hasta.trim()} className="h-8 text-xs">
            Guardar parcial
          </Button>
        </div>
      )}
    </div>
  )
}

/** Formulario para añadir una clase a mano. */
export function FormularioNuevaClase({
  asignatura,
  nuevaClase,
}: {
  asignatura: MateriaItem
  nuevaClase: CronogramaAsignatura['nuevaClase']
}) {
  return (
    <div className="rounded-lg border border-indigo-200 bg-indigo-50/40 p-4 dark:border-indigo-900 dark:bg-indigo-950/20 space-y-3">
      <h4 className="text-xs font-semibold text-indigo-900 dark:text-indigo-200">
        Nueva clase para {asignatura.nombre}
      </h4>
      <div className="grid gap-3 sm:grid-cols-4">
        <div className="sm:col-span-2">
          <Input
            placeholder="Tema de la clase"
            aria-label="Tema de la clase"
            value={nuevaClase.tema}
            onChange={(e) => nuevaClase.setTema(e.target.value)}
            className="h-8 text-xs"
          />
        </div>
        <div>
          <Input
            placeholder="Fecha (dd/mm/aaaa)"
            aria-label="Fecha (dd/mm/aaaa)"
            value={nuevaClase.fecha}
            onChange={(e) => nuevaClase.setFecha(e.target.value)}
            className="h-8 text-xs"
          />
        </div>
        <div>
          <Input
            placeholder="Semana (ej. 1)"
            aria-label="Semana (ej. 1)"
            value={nuevaClase.semana}
            onChange={(e) => nuevaClase.setSemana(e.target.value)}
            className="h-8 text-xs"
          />
        </div>
      </div>
      <div className="flex justify-end gap-2">
        <Button
          variant="ghost"
          size="sm"
          onClick={nuevaClase.cerrar}
          className="h-8 text-xs"
        >
          Cancelar
        </Button>
        <Button
          size="sm"
          onClick={nuevaClase.agregar}
          disabled={nuevaClase.guardando}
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
  clase: claseEnEdicion,
  edicion,
}: {
  clase: ClaseCronograma
  edicion: CronogramaAsignatura['edicion']
}) {
  return (
    <div className="rounded-lg border border-amber-200 bg-amber-50/50 p-4 dark:border-amber-900 dark:bg-amber-950/20 space-y-3">
      <h4 className="text-xs font-semibold text-amber-900 dark:text-amber-200">
        Editar Clase: {claseEnEdicion.tema}
      </h4>
      <div className="grid gap-3 sm:grid-cols-3">
        <div className="sm:col-span-2">
          <label htmlFor="editar-clase-tema" className="text-[11px] text-slate-500">Tema</label>
          <Input
            id="editar-clase-tema"
            value={claseEnEdicion.tema}
            onChange={(e) =>
              edicion.actualizar({ tema: e.target.value })
            }
            className="h-8 text-xs mt-1"
          />
        </div>
        <div>
          <label htmlFor="editar-clase-fecha" className="text-[11px] text-slate-500">Fecha</label>
          <Input
            id="editar-clase-fecha"
            value={claseEnEdicion.fecha || ''}
            onChange={(e) =>
              edicion.actualizar({ fecha: e.target.value })
            }
            className="h-8 text-xs mt-1"
          />
        </div>
      </div>
      <div>
        <label htmlFor="editar-clase-contenido" className="text-[11px] text-slate-500">Contenido o Resumen</label>
        <Input
          id="editar-clase-contenido"
          value={claseEnEdicion.contenido || ''}
          onChange={(e) =>
            edicion.actualizar({ contenido: e.target.value })
          }
          placeholder="Contenido teórico abordado"
          className="h-8 text-xs mt-1"
        />
      </div>
      <div className="flex justify-end gap-2 pt-1">
        <Button
          variant="ghost"
          size="sm"
          onClick={edicion.cancelar}
          className="h-8 text-xs"
        >
          Cancelar
        </Button>
        <Button
          size="sm"
          onClick={edicion.guardar}
          disabled={edicion.guardando}
          className="h-8 text-xs bg-amber-700 hover:bg-amber-800 text-white"
        >
          Actualizar
        </Button>
      </div>
    </div>
  )
}

/** Tabla de clases del cronograma (o el aviso de cronograma vacío con sus atajos). */
export function TablaClases({
  clases,
  generacion,
  alEditar,
  alAnadirClase,
  alSubirSilabo,
}: {
  clases: CronogramaAsignatura['clases']
  generacion: SubidaSilabo['generacion']
  alEditar: (clase: ClaseCronograma) => void
  alAnadirClase: () => void
  alSubirSilabo: () => void
}) {
  const { lista: clasesCronograma } = clases
  return (
    <>
      {clases.cargando ? (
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
              onClick={alSubirSilabo}
              className="gap-1.5 text-xs bg-indigo-600 hover:bg-indigo-500 text-white"
            >
              <UploadCloud className="h-3.5 w-3.5" /> Subir sílabo
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={alAnadirClase}
              className="gap-1.5 text-xs"
            >
              <Plus className="h-3.5 w-3.5" /> Añadir clase
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={generacion.generar}
              disabled={generacion.generando}
              className="gap-1.5 text-xs"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {generacion.generando ? (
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
                        onClick={() => clases.alternarEstado(c)}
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
                          onClick={() => alEditar(c)}
                          title="Editar clase"
                          className="h-7 w-7 text-slate-400 hover:text-slate-700"
                        >
                          <Edit2 className="h-3.5 w-3.5" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => clases.eliminar(c)}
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
  asignatura,
  alVaciarCronograma,
  alEliminarAsignatura,
}: {
  asignatura: MateriaItem
  alVaciarCronograma: () => void
  alEliminarAsignatura: () => void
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
          onClick={alVaciarCronograma}
          className="h-auto max-w-full gap-1.5 whitespace-normal break-words py-1.5 text-left text-xs text-amber-700 border-amber-300 hover:bg-amber-50 dark:text-amber-400 dark:border-amber-900/60 dark:hover:bg-amber-950/40"
        >
          <span className="min-w-0 [overflow-wrap:anywhere]">
            Vaciar cronograma de {asignatura.nombre}
          </span>
        </Button>
        <Button
          variant="outline"
          size="sm"
          onClick={alEliminarAsignatura}
          className="h-auto max-w-full gap-1.5 whitespace-normal break-words py-1.5 text-left text-xs text-rose-600 border-rose-200 hover:bg-rose-50 dark:border-rose-900/60 dark:hover:bg-rose-950/40"
        >
          <Trash2 className="h-3.5 w-3.5 shrink-0" />
          <span className="min-w-0 [overflow-wrap:anywhere]">
            Eliminar asignatura {asignatura.nombre}
          </span>
        </Button>
      </div>
    </div>
  )
}
