import { Plus, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import type { EstadoSilabos } from './useSilabos'

/** Tarjeta «Tus asignaturas»: elegir la activa o crear una nueva. */
export function PanelAsignaturas({
  cambiarMateria,
  creandoMateria,
  handleCrearMateria,
  materiaActiva,
  materias,
  nombreNuevaMateria,
  setCreandoMateria,
  setNombreNuevaMateria,
}: Pick<EstadoSilabos, 'cambiarMateria' | 'creandoMateria' | 'handleCrearMateria' | 'materiaActiva' | 'materias' | 'nombreNuevaMateria' | 'setCreandoMateria' | 'setNombreNuevaMateria'>) {
  return (
    <Card>
    <CardHeader className="p-4 pb-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <CardTitle className="text-base font-semibold">Tus asignaturas</CardTitle>
        <div className="flex items-center gap-2">
          {creandoMateria ? (
            <div className="flex items-center gap-2">
              <Input
                value={nombreNuevaMateria}
                onChange={(e) => setNombreNuevaMateria(e.target.value)}
                placeholder="Nombre de la nueva asignatura"
                className="h-8 text-xs w-56"
              />
              <Button size="sm" onClick={handleCrearMateria} className="h-8 px-2 text-xs">
                Guardar
              </Button>
              <Button
                size="sm"
                variant="ghost"
                onClick={() => setCreandoMateria(false)}
                className="h-8 px-2"
              >
                <X className="h-4 w-4" />
              </Button>
            </div>
          ) : (
            <Button
              variant="outline"
              size="sm"
              onClick={() => setCreandoMateria(true)}
              className="h-8 gap-1.5 text-xs"
            >
              <Plus className="h-3.5 w-3.5" /> Nueva asignatura
            </Button>
          )}
        </div>
      </div>
    </CardHeader>
    <CardContent className="p-4 pt-1">
      <div className="flex flex-wrap gap-2">
        {materias.map((m) => {
          const activa = m.slug === materiaActiva
          return (
            <button
              key={m.slug}
              type="button"
              onClick={() => cambiarMateria(m.slug)}
              className={`cursor-pointer rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                activa
                  ? 'border-indigo-600 bg-indigo-50 text-indigo-900 dark:border-indigo-400 dark:bg-indigo-950/60 dark:text-indigo-200'
                  : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800'
              }`}
            >
              {m.nombre}
            </button>
          )
        })}
      </div>
    </CardContent>
    </Card>
  )
}
