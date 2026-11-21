import { Trash2 } from 'lucide-react'
import { Button } from '@/components/ui/button'

/** Zona peligrosa: vaciar todo el material y los proyectos convertidos en notas. */
export function ZonaPeligrosa({
  handleVaciarTodo,
  vaciando,
  isStreaming,
}: {
  handleVaciarTodo: () => void
  vaciando: boolean
  isStreaming: boolean
}) {
  return (
    <div className="rounded-lg border border-rose-200 bg-rose-50/20 p-5 dark:border-rose-950 dark:bg-rose-950/10">
      <h3 className="text-sm font-semibold text-rose-900 dark:text-rose-200">
        Zona peligrosa
      </h3>
      <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
        Acciones destructivas que afectan al registro de documentos y notas en Obsidian.
      </p>
      <div className="mt-4">
        <Button
          variant="outline"
          size="sm"
          onClick={handleVaciarTodo}
          disabled={vaciando || isStreaming}
          className="gap-1.5 text-xs text-rose-600 border-rose-200 hover:bg-rose-50 dark:border-rose-900/60 dark:hover:bg-rose-950/40"
          title="Vacía de forma segura el registro y notas de Obsidian de Material, Actividades y Proyectos"
        >
          <Trash2 className={`h-4 w-4 ${vaciando ? 'animate-spin' : ''}`} />
          {vaciando ? 'Vaciando…' : 'Vaciar todo el material'}
        </Button>
      </div>
    </div>
  )
}
