import type { LucideIcon } from 'lucide-react'
import {
  Ban,
  Clock,
  CloudOff,
  FileWarning,
  Hourglass,
  KeyRound,
  Lock,
  RefreshCw,
  SearchX,
  ServerCrash,
  Sparkles,
  TriangleAlert,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { explicarError, type AccionError, type TipoError } from '@/lib/errores'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

const ICONOS: Record<TipoError, LucideIcon> = {
  sin_conexion: CloudOff,
  datos: TriangleAlert,
  sesion: KeyRound,
  permiso: Lock,
  no_encontrado: SearchX,
  conflicto: Ban,
  muy_grande: FileWarning,
  cuota_ia: Sparkles,
  demasiados_intentos: Hourglass,
  ia_no_disponible: Clock,
  servidor_lento: Hourglass,
  servidor: ServerCrash,
  interfaz: TriangleAlert,
}

// Tono de cada tipo: ámbar para lo pasajero, rosa para los fallos, índigo para lo informativo
const TONO: Record<TipoError, string> = {
  sin_conexion: 'bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300',
  datos: 'bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300',
  sesion: 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/40 dark:text-indigo-300',
  permiso: 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/40 dark:text-indigo-300',
  no_encontrado: 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/40 dark:text-indigo-300',
  conflicto: 'bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300',
  muy_grande: 'bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300',
  cuota_ia: 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/40 dark:text-indigo-300',
  demasiados_intentos: 'bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300',
  ia_no_disponible: 'bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300',
  servidor_lento: 'bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300',
  servidor: 'bg-rose-50 text-rose-700 dark:bg-rose-950/40 dark:text-rose-300',
  interfaz: 'bg-rose-50 text-rose-700 dark:bg-rose-950/40 dark:text-rose-300',
}

const ETIQUETA_ACCION: Record<AccionError, string> = {
  reintentar: 'Volver a intentar',
  entrar: 'Iniciar sesión',
  inicio: 'Ir a Hoy',
  ajustes: 'Abrir Ajustes',
}

const RUTA_ACCION: Partial<Record<AccionError, string>> = {
  entrar: '/entrar',
  inicio: '/',
  ajustes: '/ajustes',
}

/**
 * Pantalla de error con su icono, un título claro, qué ha pasado y qué hacer. Sirve para un
 * error de la API (`ErrorAPI`, con su código), para un fallo de la interfaz o para una página
 * que no existe. `alReintentar` sustituye a recargar la página en «Volver a intentar».
 */
export function PantallaError({
  error,
  alReintentar,
  pantallaCompleta = false,
  className,
}: {
  error: unknown
  alReintentar?: () => void
  pantallaCompleta?: boolean
  className?: string
}) {
  const e = explicarError(error)
  const Icono = ICONOS[e.tipo]
  const reintentar = alReintentar ?? (() => window.location.reload())
  return (
    <div
      className={cn(
        'flex items-center justify-center px-4 py-10',
        pantallaCompleta && 'min-h-screen bg-slate-50 dark:bg-slate-950',
        className
      )}
    >
      <section
        role="alert"
        aria-labelledby="pantalla-error-titulo"
        className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 text-center shadow-sm dark:border-slate-800 dark:bg-slate-900"
      >
        <span
          className={cn('mx-auto flex h-12 w-12 items-center justify-center rounded-full', TONO[e.tipo])}
          aria-hidden="true"
        >
          <Icono className="h-6 w-6" />
        </span>
        <h1
          id="pantalla-error-titulo"
          className="mt-4 font-display text-2xl font-semibold text-slate-900 dark:text-white"
        >
          {e.titulo}
        </h1>
        <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
          {e.explicacion}
        </p>
        {e.detalle && (
          <p className="texto-partible mt-3 rounded-md bg-slate-100 px-3 py-2 text-xs text-slate-600 dark:bg-slate-800 dark:text-slate-300">
            {e.detalle}
          </p>
        )}
        {e.acciones.length > 0 && (
          <div className="mt-6 flex flex-col-reverse justify-center gap-2 sm:flex-row">
            {e.acciones.map((accion, i) => {
              const principal = i === 0
              if (accion === 'reintentar') {
                return (
                  <Button
                    key={accion}
                    variant={principal ? 'default' : 'outline'}
                    onClick={reintentar}
                    className="h-11 gap-2"
                  >
                    <RefreshCw className="h-4 w-4" aria-hidden="true" /> {ETIQUETA_ACCION[accion]}
                  </Button>
                )
              }
              return (
                <Link
                  key={accion}
                  to={RUTA_ACCION[accion] ?? '/'}
                  className={cn(
                    'inline-flex h-11 items-center justify-center rounded-md px-4 text-sm font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500',
                    principal
                      ? 'bg-indigo-700 text-white hover:bg-indigo-800 dark:bg-indigo-400 dark:text-slate-950 dark:hover:bg-indigo-300'
                      : 'border border-slate-300 text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800'
                  )}
                >
                  {ETIQUETA_ACCION[accion]}
                </Link>
              )
            })}
          </div>
        )}
      </section>
    </div>
  )
}
