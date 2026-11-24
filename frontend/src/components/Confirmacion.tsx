import { useCallback, useEffect, useId, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { AlertTriangle, HelpCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  ConfirmacionContext,
  type ConfirmarFn,
  type OpcionesConfirmacion,
} from '@/hooks/useConfirmar'
import { atraparTab } from '@/lib/foco'

interface SolicitudPendiente {
  opciones: OpcionesConfirmacion
  resolver: (aceptado: boolean) => void
}

/** Proveedor global montado en App para renderizar el diálogo de confirmación accesible. */
export function ConfirmacionProvider({ children }: { children: ReactNode }) {
  const [solicitud, setSolicitud] = useState<SolicitudPendiente | null>(null)
  const panelRef = useRef<HTMLDivElement | null>(null)
  const cancelarRef = useRef<HTMLButtonElement | null>(null)
  const focoPrevioRef = useRef<HTMLElement | null>(null)
  const tituloId = useId()
  const descripcionId = useId()

  const confirmar = useCallback<ConfirmarFn>((opciones) => {
    return new Promise<boolean>((resolver) => {
      focoPrevioRef.current = document.activeElement as HTMLElement | null
      setSolicitud({ opciones, resolver })
    })
  }, [])

  const cerrar = useCallback((aceptado: boolean) => {
    setSolicitud((actual) => {
      if (actual) actual.resolver(aceptado)
      return null
    })
    const previo = focoPrevioRef.current
    focoPrevioRef.current = null
    if (previo && typeof previo.focus === 'function') {
      previo.focus()
    }
  }, [])

  useEffect(() => {
    if (!solicitud) return
    cancelarRef.current?.focus()

    const manejarTecla = (ev: KeyboardEvent) => {
      if (ev.key === 'Escape') {
        ev.preventDefault()
        cerrar(false)
        return
      }
      if (panelRef.current) {
        atraparTab(ev, panelRef.current)
      }
    }

    document.addEventListener('keydown', manejarTecla)
    return () => document.removeEventListener('keydown', manejarTecla)
  }, [solicitud, cerrar])

  const destructivo = Boolean(solicitud?.opciones.destructivo)

  return (
    <ConfirmacionContext.Provider value={confirmar}>
      {children}
      {solicitud && (
        <div
          className="animar-velo fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]"
          onMouseDown={(ev) => {
            if (ev.target === ev.currentTarget) cerrar(false)
          }}
        >
          <div
            ref={panelRef}
            role="alertdialog"
            aria-modal="true"
            aria-labelledby={tituloId}
            aria-describedby={descripcionId}
            className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-xl dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="flex items-start gap-3">
              <div
                className={
                  destructivo
                    ? 'flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-rose-100 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300'
                    : 'flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300'
                }
              >
                {destructivo ? (
                  <AlertTriangle className="h-5 w-5" aria-hidden="true" />
                ) : (
                  <HelpCircle className="h-5 w-5" aria-hidden="true" />
                )}
              </div>
              <div className="min-w-0 flex-1 space-y-2">
                <h2
                  id={tituloId}
                  className="font-display text-base font-semibold leading-snug text-slate-950 dark:text-white"
                >
                  {solicitud.opciones.titulo}
                </h2>
                <p
                  id={descripcionId}
                  className="text-sm leading-relaxed text-slate-600 dark:text-slate-300"
                >
                  {solicitud.opciones.descripcion}
                </p>
                {solicitud.opciones.detalles && solicitud.opciones.detalles.length > 0 && (
                  <ul className="list-disc space-y-1 pl-4 text-xs text-slate-600 dark:text-slate-400">
                    {solicitud.opciones.detalles.map((linea, i) => (
                      <li key={i}>{linea}</li>
                    ))}
                  </ul>
                )}
              </div>
            </div>

            <div className="mt-6 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
              <Button
                ref={cancelarRef}
                type="button"
                variant="outline"
                className="toque"
                onClick={() => cerrar(false)}
              >
                {solicitud.opciones.textoCancelar ?? 'Cancelar'}
              </Button>
              <Button
                type="button"
                variant={destructivo ? 'destructive' : 'default'}
                className="toque"
                onClick={() => cerrar(true)}
              >
                {solicitud.opciones.textoConfirmar ?? 'Confirmar'}
              </Button>
            </div>
          </div>
        </div>
      )}
    </ConfirmacionContext.Provider>
  )
}
