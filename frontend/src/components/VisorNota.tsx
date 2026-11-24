import { useEffect, useId, useRef } from 'react'
import { Download, X } from 'lucide-react'
import type { NotaMarkdownDetalle } from '@/api/types'
import { Markdown } from '@/components/Markdown'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { atraparTab } from '@/lib/foco'

function descargarMarkdown(archivo: string, contenido: string) {
  const nombre = archivo.toLowerCase().endsWith('.md') ? archivo : `${archivo || 'nota'}.md`
  const blob = new Blob([contenido], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const enlace = document.createElement('a')
  enlace.href = url
  enlace.download = nombre
  document.body.appendChild(enlace)
  enlace.click()
  enlace.remove()
  URL.revokeObjectURL(url)
}

/** Modal de lectura y descarga de una nota Markdown (material convertido o cierre de tutoría). */
export function VisorNota({
  nota,
  cargando,
  onCerrar,
}: {
  nota: NotaMarkdownDetalle | null
  cargando: boolean
  onCerrar: () => void
}) {
  const panelRef = useRef<HTMLDivElement | null>(null)
  const cerrarRef = useRef<HTMLButtonElement | null>(null)
  const tituloId = useId()
  const abierto = cargando || nota !== null

  useEffect(() => {
    if (!abierto) return
    const previo = document.activeElement as HTMLElement | null
    cerrarRef.current?.focus()

    const manejarTecla = (ev: KeyboardEvent) => {
      if (ev.key === 'Escape') {
        ev.preventDefault()
        onCerrar()
        return
      }
      if (panelRef.current) {
        atraparTab(ev, panelRef.current)
      }
    }

    document.addEventListener('keydown', manejarTecla)
    return () => {
      document.removeEventListener('keydown', manejarTecla)
      if (previo && typeof previo.focus === 'function') {
        previo.focus()
      }
    }
  }, [abierto, onCerrar])

  if (!abierto) return null

  return (
    <div
      className="animar-velo fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]"
      onMouseDown={(ev) => {
        if (ev.target === ev.currentTarget) onCerrar()
      }}
    >
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={tituloId}
        className="flex max-h-[85vh] w-full max-w-3xl flex-col rounded-xl border border-slate-200 bg-white shadow-xl dark:border-slate-800 dark:bg-slate-900"
      >
        <div className="flex items-start justify-between gap-3 border-b border-slate-200 px-5 py-4 dark:border-slate-800">
          <div className="min-w-0 space-y-1">
            <h2
              id={tituloId}
              className="truncate font-display text-lg font-semibold text-slate-950 dark:text-white"
            >
              {cargando ? 'Cargando nota…' : nota?.titulo || nota?.archivo || 'Nota'}
            </h2>
            {nota && (
              <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
                {nota.materia && <Badge variant="outline">{nota.materia}</Badge>}
                <Badge variant="secondary">
                  {nota.tipo === 'tutoria' ? 'Cierre de tutoría' : 'Material'}
                </Badge>
                {nota.archivo && <span className="font-mono">{nota.archivo}</span>}
              </div>
            )}
          </div>
          <div className="flex shrink-0 items-center gap-2">
            {nota && (
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="toque gap-1.5"
                onClick={() => descargarMarkdown(nota.archivo || nota.titulo, nota.contenido)}
              >
                <Download className="h-4 w-4" />
                Descargar .md
              </Button>
            )}
            <Button
              ref={cerrarRef}
              type="button"
              variant="ghost"
              size="icon"
              className="toque h-9 w-9"
              onClick={onCerrar}
              aria-label="Cerrar nota"
            >
              <X className="h-4 w-4" />
            </Button>
          </div>
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto px-5 py-4">
          {cargando ? (
            <p role="status" className="py-8 text-center text-sm text-slate-500">
              Cargando contenido de la nota…
            </p>
          ) : nota ? (
            <Markdown>{nota.contenido}</Markdown>
          ) : null}
        </div>
      </div>
    </div>
  )
}
