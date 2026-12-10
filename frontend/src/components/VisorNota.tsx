import { useCallback, useEffect, useId, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { Download, Eye, Pencil, Save, X } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { NotaMarkdownDetalle } from '@/api/types'
import { Markdown } from '@/components/Markdown'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { abrirArchivoLocal, descargarArchivo } from '@/lib/desktop'
import { atraparTab } from '@/lib/foco'
import { cn } from '@/lib/utils'

async function descargarMarkdown(archivo: string, contenido: string) {
  const nombre = archivo.toLowerCase().endsWith('.md') ? archivo : `${archivo || 'nota'}.md`
  try {
    const res = await descargarArchivo(nombre, contenido, 'text/markdown;charset=utf-8')
    if (!res.guardado) {
      toast.error('No se pudo guardar la nota en Descargas.')
      return
    }
    if (res.ruta) {
      toast.success('Nota descargada', {
        description: `Guardado en ${res.ruta}`,
        action: {
          label: 'Abrir archivo',
          onClick: () => void abrirArchivoLocal(res.ruta!),
        },
      })
    }
  } catch (err) {
    toast.error('No se pudo descargar la nota', {
      description: err instanceof Error ? err.message : String(err),
    })
  }
}

/** Modal de lectura, edición y descarga de una nota Markdown (material o cierre de tutoría). */
export function VisorNota({
  nota,
  cargando,
  onCerrar,
  onGuardar,
}: {
  nota: NotaMarkdownDetalle | null
  cargando: boolean
  onCerrar: () => void
  onGuardar?: (notaActualizada: NotaMarkdownDetalle) => void
}) {
  const panelRef = useRef<HTMLDivElement | null>(null)
  const cerrarRef = useRef<HTMLButtonElement | null>(null)
  const tituloId = useId()
  const abierto = cargando || nota !== null

  const [editando, setEditando] = useState(false)
  const [pestanaEditor, setPestanaEditor] = useState<'escribir' | 'vista_previa'>('escribir')
  const [borrador, setBorrador] = useState('')
  const [guardando, setGuardando] = useState(false)
  const [notaIdEditada, setNotaIdEditada] = useState<string | null>(null)

  const editandoNotaActual = editando && nota !== null && notaIdEditada === nota.id
  const hayCambios = editandoNotaActual && nota !== null && borrador !== nota.contenido

  const intentarCerrar = useCallback(() => {
    if (guardando) return
    if (hayCambios) {
      const ok = window.confirm('Tienes cambios sin guardar. ¿Quieres descartarlos y cerrar?')
      if (!ok) return
    }
    setEditando(false)
    onCerrar()
  }, [guardando, hayCambios, onCerrar])

  const guardarCambios = useCallback(async () => {
    if (!nota || guardando || borrador === nota.contenido) return
    setGuardando(true)
    try {
      const actualizada = await api.actualizarNotaMarkdown(nota.id, borrador)
      setEditando(false)
      onGuardar?.(actualizada)
      toast.success('Nota guardada', {
        description: `Se actualizaron los cambios en ${actualizada.archivo || actualizada.titulo}.`,
      })
    } catch (err) {
      toast.error('No se pudieron guardar los cambios', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setGuardando(false)
    }
  }, [nota, guardando, borrador, onGuardar])

  useEffect(() => {
    if (!abierto) return
    const overflowPrevio = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.body.style.overflow = overflowPrevio
    }
  }, [abierto])

  useEffect(() => {
    if (!abierto) return
    const previo = document.activeElement as HTMLElement | null
    cerrarRef.current?.focus()

    const manejarTecla = (ev: KeyboardEvent) => {
      if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 's' && editandoNotaActual) {
        ev.preventDefault()
        void guardarCambios()
        return
      }
      if (ev.key === 'Escape') {
        ev.preventDefault()
        intentarCerrar()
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
  }, [abierto, editandoNotaActual, guardarCambios, intentarCerrar])

  if (!abierto) return null

  const contenidoModal = (
    <div
      className="animar-velo fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]"
      onMouseDown={(ev) => {
        if (ev.target === ev.currentTarget) intentarCerrar()
      }}
    >
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={tituloId}
        className="flex max-h-[85vh] w-full max-w-3xl flex-col rounded-xl border border-slate-200 bg-white shadow-xl dark:border-slate-800 dark:bg-slate-900"
      >
        <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-200 px-5 py-4 dark:border-slate-800">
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
                {hayCambios && (
                  <Badge className="bg-amber-500/15 text-amber-700 border border-amber-300 dark:text-amber-300 dark:border-amber-800">
                    Sin guardar
                  </Badge>
                )}
              </div>
            )}
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-2">
            {nota && !editandoNotaActual && (
              <>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  className="toque gap-1.5"
                  onClick={() => {
                    setNotaIdEditada(nota.id)
                    setBorrador(nota.contenido)
                    setPestanaEditor('escribir')
                    setEditando(true)
                  }}
                >
                  <Pencil className="h-4 w-4" />
                  Editar
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  className="toque gap-1.5"
                  onClick={() => void descargarMarkdown(nota.archivo || nota.titulo, nota.contenido)}
                >
                  <Download className="h-4 w-4" />
                  Descargar .md
                </Button>
              </>
            )}
            {nota && editandoNotaActual && (
              <>
                <Button
                  type="button"
                  size="sm"
                  className="toque gap-1.5 bg-indigo-600 text-white hover:bg-indigo-500"
                  disabled={guardando || !hayCambios}
                  onClick={() => void guardarCambios()}
                >
                  <Save className="h-4 w-4" />
                  {guardando ? 'Guardando…' : 'Guardar'}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  className="toque"
                  disabled={guardando}
                  onClick={() => {
                    setBorrador(nota.contenido)
                    setEditando(false)
                  }}
                >
                  Cancelar
                </Button>
              </>
            )}
            <Button
              ref={cerrarRef}
              type="button"
              variant="ghost"
              size="icon"
              className="toque h-9 w-9"
              onClick={intentarCerrar}
              aria-label="Cerrar nota"
            >
              <X className="h-4 w-4" />
            </Button>
          </div>
        </div>

        {nota && editandoNotaActual && (
          <div className="flex items-center justify-between border-b border-slate-200 px-5 py-2 dark:border-slate-800">
            <div className="flex items-center gap-1" role="tablist" aria-label="Modo de edición">
              <button
                type="button"
                role="tab"
                aria-selected={pestanaEditor === 'escribir'}
                onClick={() => setPestanaEditor('escribir')}
                className={cn(
                  'inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition-colors',
                  pestanaEditor === 'escribir'
                    ? 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300'
                    : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200'
                )}
              >
                <Pencil className="h-3.5 w-3.5" />
                Escribir
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={pestanaEditor === 'vista_previa'}
                onClick={() => setPestanaEditor('vista_previa')}
                className={cn(
                  'inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition-colors',
                  pestanaEditor === 'vista_previa'
                    ? 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300'
                    : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200'
                )}
              >
                <Eye className="h-3.5 w-3.5" />
                Vista previa
              </button>
            </div>
            <span className="text-[11px] text-slate-400">Ctrl+S para guardar</span>
          </div>
        )}

        <div className="min-h-0 flex-1 overflow-y-auto px-5 py-4">
          {cargando ? (
            <p role="status" className="py-8 text-center text-sm text-slate-500">
              Cargando contenido de la nota…
            </p>
          ) : nota && editandoNotaActual ? (
            pestanaEditor === 'escribir' ? (
              <textarea
                aria-label="Contenido Markdown de la nota"
                value={borrador}
                onChange={(e) => setBorrador(e.target.value)}
                disabled={guardando}
                rows={18}
                className="min-h-[45vh] w-full resize-y rounded-lg border border-slate-200 bg-slate-50 p-3 font-mono text-xs leading-relaxed text-slate-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-100"
              />
            ) : (
              <Markdown>{borrador}</Markdown>
            )
          ) : nota ? (
            <Markdown>{nota.contenido}</Markdown>
          ) : null}
        </div>
      </div>
    </div>
  )

  return typeof document !== 'undefined' ? createPortal(contenidoModal, document.body) : contenidoModal
}
