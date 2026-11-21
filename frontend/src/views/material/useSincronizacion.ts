import { useState } from 'react'
import { toast } from 'sonner'
import type { SincronizarEvento } from '@/api/types'
import { useEventStream } from '@/hooks/useEventStream'

export interface ProgresoSincronizacion {
  total: number
  hecho: number
  archivoActual: string
  exitosos: number
  fallidos: number
  avisos: { archivo: string; aviso: string }[]
}

/**
 * Procesa por SSE el material nuevo de las carpetas y lleva la cuenta del progreso. `alTerminar`
 * se llama al recibir el evento `fin` (para volver a revisar carpetas y la lista de materiales).
 */
export function useSincronizacion(materiaSeleccionada: string, alTerminar: () => void) {
  // Stream de sincronización en tiempo real
  const [streamProgress, setStreamProgress] = useState<ProgresoSincronizacion>({
    total: 0,
    hecho: 0,
    archivoActual: '',
    exitosos: 0,
    fallidos: 0,
    avisos: [],
  })

  const {
    isStreaming,
    events,
    startStream,
    stopStream,
    clearEvents,
  } = useEventStream<SincronizarEvento>({
    url: '/api/material/sincronizar/stream',
    method: 'POST',
    onMessage: (ev) => {
      if (ev.evento === 'inicio') {
        setStreamProgress((prev) => ({
          ...prev,
          total: ev.total || 0,
          hecho: 0,
          exitosos: 0,
          fallidos: 0,
          avisos: [],
        }))
      } else if (ev.evento === 'archivo') {
        setStreamProgress((prev) => ({
          ...prev,
          hecho: ev.indice || prev.hecho + 1,
          archivoActual: ev.archivo || '',
          exitosos: ev.ok ? prev.exitosos + 1 : prev.exitosos,
          fallidos: !ev.ok ? prev.fallidos + 1 : prev.fallidos,
          avisos: ev.aviso
            ? [...prev.avisos, { archivo: ev.archivo || '', aviso: ev.aviso }]
            : prev.avisos,
        }))
      } else if (ev.evento === 'fin') {
        toast.success('Material procesado', {
          description: `Completados con éxito: ${ev.exitosos || 0}, Fallidos: ${ev.fallidos || 0}`,
        })
        alTerminar()
      }
    },
    onError: (err) => {
      toast.error('Se interrumpió el procesamiento', {
        description: err.message,
      })
    },
  })

  const handleStartSync = () => {
    clearEvents()
    setStreamProgress({
      total: 0,
      hecho: 0,
      archivoActual: 'Preparando análisis...',
      exitosos: 0,
      fallidos: 0,
      avisos: [],
    })
    startStream({ materia: materiaSeleccionada })
  }

  const pctSincronizacion =
    streamProgress.total > 0
      ? Math.round((streamProgress.hecho / streamProgress.total) * 100)
      : 0

  return { isStreaming, events, stopStream, handleStartSync, streamProgress, pctSincronizacion }
}
