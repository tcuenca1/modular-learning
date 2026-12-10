import { useEffect, useState } from 'react'
import { Download, ExternalLink, Sparkles, X } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { ActualizacionDesktopResponse } from '@/api/types'
import { Button } from '@/components/ui/button'
import { abrirEnlaceExterno, cerrarAppDesktop, esEscritorio } from '@/lib/desktop'

function claveOculta(version: string): string {
  return `ml_actualizacion_oculta_${version}`
}

/** Banner discreto de actualización disponible (solo activo dentro de la app de escritorio). */
export function BannerActualizacion() {
  const [info, setInfo] = useState<ActualizacionDesktopResponse | null>(null)
  const [oculto, setOculto] = useState(false)
  const [instalando, setInstalando] = useState(false)

  useEffect(() => {
    if (!esEscritorio()) return
    let activo = true
    api
      .getActualizacionDesktop()
      .then((res) => {
        if (!activo || !res.disponible || !res.version_nueva) return
        try {
          if (sessionStorage.getItem(claveOculta(res.version_nueva)) === '1') {
            return
          }
        } catch {
          // sessionStorage puede no estar disponible
        }
        setInfo(res)
      })
      .catch(() => {
        // Sin conexión o error de red: no interrumpir al usuario
      })
    return () => {
      activo = false
    }
  }, [])

  if (!info || !info.disponible || oculto) return null

  const versionNueva = info.version_nueva || ''

  const handleDescartar = () => {
    setOculto(true)
    if (versionNueva) {
      try {
        sessionStorage.setItem(claveOculta(versionNueva), '1')
      } catch {
        // sin storage
      }
    }
  }

  const handleActualizar = async () => {
    if (instalando) return
    setInstalando(true)
    try {
      const res = await api.instalarActualizacionDesktop()
      toast.success('Instalador listo', {
        description: res.mensaje,
      })
      setTimeout(() => {
        void cerrarAppDesktop()
      }, 1200)
    } catch (err) {
      toast.error('No se pudo iniciar la actualización', {
        description: err instanceof Error ? err.message : String(err),
      })
      setInstalando(false)
    }
  }

  const handleVerNovedades = () => {
    const url = info.url_release || 'https://github.com/tcuenca1/modular-learning/releases/latest'
    if (!abrirEnlaceExterno(url)) {
      window.open(url, '_blank', 'noopener,noreferrer')
    }
  }

  return (
    <div
      role="status"
      aria-live="polite"
      className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-indigo-200 bg-indigo-50/80 px-4 py-3 text-xs text-indigo-950 dark:border-indigo-900 dark:bg-indigo-950/40 dark:text-indigo-100"
    >
      <div className="flex min-w-0 items-center gap-2.5">
        <Sparkles className="h-4 w-4 shrink-0 text-indigo-600 dark:text-indigo-400" />
        <p className="leading-snug">
          <strong>Nueva versión disponible: v{versionNueva}</strong>{' '}
          <span className="text-indigo-700/80 dark:text-indigo-300/80">
            (instalada: v{info.version_actual})
          </span>
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {info.descarga_url && (
          <Button
            type="button"
            size="sm"
            disabled={instalando}
            onClick={() => void handleActualizar()}
            className="h-8 gap-1.5 bg-indigo-600 text-xs text-white hover:bg-indigo-500"
          >
            <Download className="h-3.5 w-3.5" />
            {instalando ? 'Descargando y verificando…' : 'Actualizar ahora'}
          </Button>
        )}
        <Button
          type="button"
          variant="outline"
          size="sm"
          disabled={instalando}
          onClick={handleVerNovedades}
          className="h-8 gap-1 text-xs"
        >
          <ExternalLink className="h-3.5 w-3.5" />
          Ver novedades
        </Button>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          disabled={instalando}
          onClick={handleDescartar}
          aria-label="Recordar más tarde"
          className="h-8 gap-1 text-xs text-slate-600 dark:text-slate-300"
        >
          <X className="h-3.5 w-3.5" />
          Más tarde
        </Button>
      </div>
    </div>
  )
}
