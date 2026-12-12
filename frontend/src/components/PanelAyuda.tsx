import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { BookOpen, Compass, Download, HelpCircle, Keyboard, X } from 'lucide-react'
import { toast } from 'sonner'
import { Markdown } from '@/components/Markdown'
import { ATAJOS_TECLADO } from '@/lib/atajos'
import { descargarArchivo } from '@/lib/desktop'
import { atraparTab } from '@/lib/foco'
import { cn } from '@/lib/utils'

type PestanaAyuda = 'guia' | 'atajos' | 'manual'

interface PanelAyudaProps {
  abierto: boolean
  alCerrar: () => void
}

const PESTANAS: ReadonlyArray<{ id: PestanaAyuda; nombre: string; icono: typeof Compass }> = [
  { id: 'guia', nombre: 'Guía rápida', icono: Compass },
  { id: 'atajos', nombre: 'Atajos', icono: Keyboard },
  { id: 'manual', nombre: 'Manual completo', icono: BookOpen },
]

export function PanelAyuda({ abierto, alCerrar }: PanelAyudaProps) {
  const [pestana, setPestana] = useState<PestanaAyuda>('guia')
  const [manualTexto, setManualTexto] = useState<string | null>(null)
  const [cargandoManual, setCargandoManual] = useState(false)
  const [descargandoPdf, setDescargandoPdf] = useState(false)
  const [errorManual, setErrorManual] = useState<string | null>(null)
  const dialogRef = useRef<HTMLDivElement>(null)
  const anteriorFocoRef = useRef<HTMLElement | null>(null)

  // Trampa de foco, bloqueo de scroll, Esc y retorno de foco al elemento que abrió el modal
  useEffect(() => {
    if (!abierto) return
    anteriorFocoRef.current = document.activeElement as HTMLElement | null
    const overflowPrevio = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    requestAnimationFrame(() => dialogRef.current?.focus())

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault()
        alCerrar()
        return
      }
      if (dialogRef.current) atraparTab(e, dialogRef.current)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => {
      window.removeEventListener('keydown', onKeyDown)
      document.body.style.overflow = overflowPrevio
      anteriorFocoRef.current?.focus?.()
    }
  }, [abierto, alCerrar])

  // Carga bajo demanda del manual Markdown al abrir la pestaña
  const seleccionarPestana = (nueva: PestanaAyuda) => {
    setPestana(nueva)
    if (nueva !== 'manual' || manualTexto !== null || cargandoManual) return
    setCargandoManual(true)
    setErrorManual(null)
    fetch('/manual/MANUAL_FUNCIONAL.md')
      .then((res) => {
        if (!res.ok) throw new Error('No se pudo cargar el manual en esta instancia.')
        return res.text()
      })
      .then((texto) => setManualTexto(texto))
      .catch((err) => setErrorManual(err instanceof Error ? err.message : String(err)))
      .finally(() => setCargandoManual(false))
  }

  if (!abierto) return null

  return createPortal(
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-3 backdrop-blur-[1px] sm:p-6"
      onClick={(e) => {
        if (e.target === e.currentTarget) alCerrar()
      }}
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="panel-ayuda-titulo"
        tabIndex={-1}
        className="flex max-h-[88vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white text-slate-900 shadow-2xl outline-none dark:border-slate-800 dark:bg-slate-900 dark:text-slate-100"
      >
        {/* Cabecera */}
        <div className="flex items-center justify-between gap-3 border-b border-slate-200 px-5 py-4 dark:border-slate-800">
          <div className="flex items-center gap-2.5">
            <span className="inline-flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
              <HelpCircle className="h-5 w-5" aria-hidden />
            </span>
            <div>
              <h2 id="panel-ayuda-titulo" className="font-display text-lg font-semibold leading-tight">
                Ayuda y manual de usuario
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Guía rápida, atajos de teclado y documentación completa
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={alCerrar}
            aria-label="Cerrar panel de ayuda"
            className="toque inline-flex h-10 w-10 cursor-pointer items-center justify-center rounded-lg text-slate-500 hover:bg-slate-100 hover:text-slate-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-100"
          >
            <X className="h-5 w-5" aria-hidden />
          </button>
        </div>

        {/* Pestañas */}
        <div
          role="tablist"
          aria-label="Secciones de ayuda"
          className="flex gap-1 border-b border-slate-200 bg-slate-50/70 px-5 pt-2 dark:border-slate-800 dark:bg-slate-950/40"
        >
          {PESTANAS.map((p) => {
            const Icono = p.icono
            const activa = pestana === p.id
            return (
              <button
                key={p.id}
                type="button"
                role="tab"
                aria-selected={activa}
                onClick={() => seleccionarPestana(p.id)}
                className={cn(
                  'toque -mb-px inline-flex cursor-pointer items-center gap-2 border-b-2 px-3 py-2 text-sm transition-colors',
                  activa
                    ? 'border-indigo-600 font-medium text-slate-950 dark:border-indigo-400 dark:text-white'
                    : 'border-transparent text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-100'
                )}
              >
                <Icono className="h-4 w-4" aria-hidden />
                {p.nombre}
              </button>
            )
          })}
        </div>

        {/* Cuerpo scrollable */}
        <div className="flex-1 overflow-y-auto px-5 py-5">
          {pestana === 'guia' && (
            <div className="space-y-6 text-sm leading-relaxed text-slate-700 dark:text-slate-300">
              <section className="space-y-2">
                <h3 className="font-display text-base font-semibold text-slate-900 dark:text-slate-100">
                  1. ¿Tienes prisa o no tienes sílabo?
                </h3>
                <p>
                  Desde <strong>Hoy</strong> o <strong>Estudiar</strong> escribe cualquier tema en{' '}
                  <strong>«Estudiar ya sin sílabo»</strong> y elige el ritmo{' '}
                  <strong>Exprés (10 min)</strong> para ver 3 pasos cortos al grano y una
                  verificación rápida. Todo se guarda en <em>Estudio libre</em> sin configurar nada.
                </p>
              </section>

              <section className="space-y-2">
                <h3 className="font-display text-base font-semibold text-slate-900 dark:text-slate-100">
                  2. ¿Quieres organizar todo tu semestre?
                </h3>
                <ol className="list-decimal space-y-1.5 pl-5">
                  <li>
                    Ve a <strong>Asignaturas</strong>, crea una materia y sube tu sílabo (`.pdf`,
                    `.docx` o `.md`) para generar el cronograma clase por clase.
                  </li>
                  <li>
                    Sube tus diapositivas o apuntes en la pestaña <strong>Material</strong> para que
                    el tutor y las guías se apoyen en tus propios documentos.
                  </li>
                  <li>
                    Estudia cada clase en <strong>Estudiar → Tutoría</strong>, practica con{' '}
                    <strong>Repaso</strong> (algoritmo espaciado SM-2) y descarga{' '}
                    <strong>Guías offline en PDF</strong> para estudiar sin conexión.
                  </li>
                </ol>
              </section>

              <section className="space-y-2">
                <h3 className="font-display text-base font-semibold text-slate-900 dark:text-slate-100">
                  3. Solución de problemas frecuentes
                </h3>
                <ul className="list-disc space-y-1.5 pl-5">
                  <li>
                    <strong>La IA no responde o dice que falta clave:</strong> revisa{' '}
                    <strong>Ajustes → Configuración</strong> y comprueba tu proveedor y clave de
                    API.
                  </li>
                  <li>
                    <strong>Quiero explorar sin gastar cuota de IA:</strong> si no tienes materias,
                    pulsa <strong>«Probar con una asignatura de ejemplo»</strong> en Hoy.
                  </li>
                  <li>
                    <strong>Cerré la pestaña en mitad de una tutoría:</strong> al volver a{' '}
                    <strong>Estudiar</strong> podrás retomarla desde donde la dejaste.
                  </li>
                </ul>
              </section>
            </div>
          )}

          {pestana === 'atajos' && (
            <div className="space-y-4">
              <p className="text-sm text-slate-600 dark:text-slate-400">
                Los atajos globales se desactivan automáticamente mientras escribes en cualquier
                campo de texto (salvo <kbd className="rounded border px-1.5 py-0.5 text-xs">Esc</kbd>{' '}
                y <kbd className="rounded border px-1.5 py-0.5 text-xs">Ctrl + Enter</kbd>).
              </p>
              <div className="overflow-hidden rounded-lg border border-slate-200 dark:border-slate-800">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500 dark:bg-slate-950/60 dark:text-slate-400">
                    <tr>
                      <th className="px-4 py-2.5 font-medium">Atajo</th>
                      <th className="px-4 py-2.5 font-medium">Acción</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                    {ATAJOS_TECLADO.map((a) => (
                      <tr key={a.teclas}>
                        <td className="whitespace-nowrap px-4 py-2.5">
                          <kbd className="rounded-md border border-slate-300 bg-slate-100 px-2 py-0.5 font-mono text-xs font-medium text-slate-800 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200">
                            {a.teclas}
                          </kbd>
                        </td>
                        <td className="px-4 py-2.5 text-slate-700 dark:text-slate-300">
                          {a.descripcion}
                          {a.contexto && (
                            <span className="ml-2 rounded bg-slate-100 px-1.5 py-0.5 text-xs text-slate-500 dark:bg-slate-800 dark:text-slate-400">
                              {a.contexto}
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {pestana === 'manual' && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3 dark:border-slate-800 dark:bg-slate-950/50">
                <p className="text-xs text-slate-600 dark:text-slate-400">
                  Manual funcional completo de Modular Learning (Web, Desktop y CLI).
                </p>
                <a
                  href="/manual/MANUAL_FUNCIONAL.pdf"
                  download="Modular-Learning-Manual.pdf"
                  onClick={async (e) => {
                    e.preventDefault()
                    if (descargandoPdf) return
                    setDescargandoPdf(true)
                    try {
                      const res = await fetch('/manual/MANUAL_FUNCIONAL.pdf')
                      if (!res.ok) throw new Error('No se pudo descargar el manual PDF.')
                      const blob = await res.blob()
                      const resultado = await descargarArchivo(
                        'Modular-Learning-Manual.pdf',
                        blob,
                        'application/pdf'
                      )
                      if (resultado.ruta) {
                        const rutaGuardada = resultado.ruta
                        toast.success('Manual guardado en Descargas', {
                          description: rutaGuardada,
                          action: {
                            label: 'Abrir archivo',
                            onClick: () => void window.pywebview?.api?.abrir_archivo?.(rutaGuardada),
                          },
                        })
                      }
                    } catch (err) {
                      toast.error('No pude descargar el manual PDF', {
                        description: err instanceof Error ? err.message : String(err),
                      })
                    } finally {
                      setDescargandoPdf(false)
                    }
                  }}
                  className="toque inline-flex items-center gap-1.5 rounded-md bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
                >
                  <Download className="h-3.5 w-3.5" aria-hidden />
                  {descargandoPdf ? 'Descargando…' : 'Descargar manual (.pdf)'}
                </a>
              </div>

              {cargandoManual && (
                <p role="status" aria-live="polite" className="text-sm text-slate-500">
                  Cargando manual completo…
                </p>
              )}
              {errorManual && (
                <p role="alert" className="rounded-md bg-rose-50 px-3 py-2 text-sm text-rose-800 dark:bg-rose-950/50 dark:text-rose-200">
                  {errorManual}
                </p>
              )}
              {manualTexto && (
                <div className="prose-sm max-w-none">
                  <Markdown>{manualTexto}</Markdown>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>,
    document.body
  )
}
