import { useEffect, useRef, useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import {
  BookMarked,
  CalendarDays,
  GraduationCap,
  HelpCircle,
  Menu,
  ListChecks,
  LogOut,
  Settings,
  Users,
  X,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { api } from '@/api/client'
import { PuntoNotificacion } from '@/components/PuntoNotificacion'
import { ThemeToggle } from '@/components/ThemeToggle'
import { useSesion } from '@/hooks/useSesion'
import { useTareasSegundoPlano } from '@/hooks/useTareasSegundoPlano'
import { atraparTab } from '@/lib/foco'
import { cn } from '@/lib/utils'

interface ItemNav {
  nombre: string
  ruta: string
  icono: LucideIcon
}

const ITEMS_NAV: ItemNav[] = [
  { nombre: 'Hoy', ruta: '/', icono: ListChecks },
  { nombre: 'Estudiar', ruta: '/estudiar', icono: GraduationCap },
  { nombre: 'Calendario', ruta: '/calendario', icono: CalendarDays },
  { nombre: 'Asignaturas', ruta: '/asignaturas', icono: BookMarked },
  { nombre: 'Ajustes', ruta: '/ajustes', icono: Settings },
]

/** Solo para el administrador, con acceso por cuentas */
const ITEM_USUARIOS: ItemNav = { nombre: 'Usuarios', ruta: '/usuarios', icono: Users }

function Marca({ className }: { className?: string }) {
  return (
    <Link to="/" className={cn('toque flex items-center gap-3 min-w-0', className)}>
      <img src="/favicon.svg" alt="" className="h-8 w-8 shrink-0" />
      <span className="min-w-0 leading-tight">
        <span className="block truncate font-display text-[1.05rem] font-semibold text-slate-900 dark:text-slate-50">
          Modular Learning
        </span>
        <span className="block truncate text-xs text-slate-500 dark:text-slate-400">
          cuaderno de estudio
        </span>
      </span>
    </Link>
  )
}

function EnlaceNav({
  item,
  onNavegar,
  indicador,
}: {
  item: ItemNav
  onNavegar?: () => void
  indicador?: 'lista' | 'curso' | null
}) {
  const Icono = item.icono
  return (
    <NavLink
      to={item.ruta}
      end={item.ruta === '/'}
      onClick={onNavegar}
      className={({ isActive }) =>
        cn(
          'toque group relative flex items-center gap-3 rounded-md px-3 py-1.5 text-[0.9rem] transition-colors',
          isActive
            ? 'bg-slate-200/60 font-medium text-slate-950 dark:bg-slate-800/70 dark:text-white'
            : 'text-slate-600 hover:bg-slate-200/40 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800/40 dark:hover:text-slate-100'
        )
      }
    >
      {({ isActive }) => (
        <>
          <span
            aria-hidden
            className={cn(
              'absolute -left-3 top-1.5 bottom-1.5 w-[3px] rounded-r bg-indigo-600 transition-opacity dark:bg-indigo-400',
              isActive ? 'opacity-100' : 'opacity-0'
            )}
          />
          <Icono
            className={cn(
              'h-4 w-4 shrink-0',
              isActive ? 'text-indigo-700 dark:text-indigo-300' : 'text-slate-400 group-hover:text-slate-600'
            )}
            strokeWidth={1.75}
          />
          <span className="flex-1 truncate">{item.nombre}</span>
          {indicador && (
            <PuntoNotificacion
              variante={indicador}
              etiqueta={
                indicador === 'lista'
                  ? `Novedad lista en ${item.nombre}`
                  : `Tarea en curso en ${item.nombre}`
              }
            />
          )}
        </>
      )}
    </NavLink>
  )
}

/** Correo del usuario y botón «Salir»; solo con autenticación activa. */
function CuentaSidebar() {
  const { autenticacion, usuario, salir } = useSesion()
  const [saliendo, setSaliendo] = useState(false)
  if (!autenticacion || !usuario) return null
  return (
    <div className="space-y-1 border-t border-slate-200 px-3 pt-3 dark:border-slate-800">
      <p className="truncate px-3 text-xs text-slate-600 dark:text-slate-400" title={usuario.correo}>
        {usuario.correo}
      </p>
      <button
        type="button"
        disabled={saliendo}
        onClick={() => {
          setSaliendo(true)
          void salir()
        }}
        className="toque flex w-full cursor-pointer items-center gap-3 rounded-md px-3 py-1.5 text-[0.9rem] text-slate-600 transition-colors hover:bg-slate-200/40 hover:text-slate-900 disabled:opacity-50 dark:text-slate-400 dark:hover:bg-slate-800/40 dark:hover:text-slate-100"
      >
        <LogOut className="h-4 w-4 shrink-0" strokeWidth={1.75} aria-hidden />
        {saliendo ? 'Saliendo…' : 'Salir'}
      </button>
    </div>
  )
}

function ContenidoSidebar({
  onNavegar,
  onAbrirAyuda,
}: {
  onNavegar?: () => void
  onAbrirAyuda?: () => void
}) {
  const [online, setOnline] = useState<boolean | null>(null)
  const { autenticacion, usuario } = useSesion()
  const tareas = useTareasSegundoPlano()
  const items = autenticacion && usuario?.es_admin ? [...ITEMS_NAV, ITEM_USUARIOS] : ITEMS_NAV

  const indicadorDe = (ruta: string): 'lista' | 'curso' | null => {
    if (!tareas) return null
    if (ruta === '/estudiar') {
      if (tareas.alertasListas.has('guia') || tareas.alertasListas.has('repaso')) return 'lista'
      if (tareas.generandoGuia || tareas.quizGenerando) return 'curso'
    }
    if (ruta === '/asignaturas') {
      if (tareas.alertasListas.has('silabo') || tareas.alertasListas.has('material')) return 'lista'
      if (tareas.silaboEnCurso || tareas.subiendoMaterial) return 'curso'
    }
    return null
  }

  useEffect(() => {
    api
      .getConfig()
      .then(() => setOnline(true))
      .catch(() => setOnline(false))
  }, [])

  return (
    <div className="flex h-full flex-col py-5">
      <Marca className="px-3" />

      <nav className="mt-8 flex-1 space-y-1 px-3">
        {items.map((item) => (
          <EnlaceNav
            key={item.ruta}
            item={item}
            onNavegar={onNavegar}
            indicador={indicadorDe(item.ruta)}
          />
        ))}
      </nav>

      <div className="space-y-3 px-3">
        {online === false && (
          <p className="rounded-md bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:bg-rose-950/50 dark:text-rose-300">
            No hay conexión con el servidor local.
          </p>
        )}
        <div className="flex items-center justify-between gap-2 px-3">
          {onAbrirAyuda ? (
            <button
              type="button"
              onClick={() => {
                onNavegar?.()
                onAbrirAyuda()
              }}
              aria-label="Abrir ayuda y atajos de teclado"
              className="toque inline-flex cursor-pointer items-center gap-2 rounded-md px-2.5 py-1.5 text-xs font-medium text-slate-600 transition-colors hover:bg-slate-200/60 hover:text-slate-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-100"
            >
              <HelpCircle className="h-4 w-4 shrink-0" aria-hidden />
              <span>Ayuda</span>
              <kbd className="hidden rounded border border-slate-300 bg-slate-100 px-1 py-0.5 font-mono text-[10px] text-slate-500 sm:inline dark:border-slate-700 dark:bg-slate-800 dark:text-slate-400">
                ?
              </kbd>
            </button>
          ) : (
            <span />
          )}
          <ThemeToggle compacto />
        </div>
        <CuentaSidebar />
      </div>
    </div>
  )
}

export function Sidebar({ onAbrirAyuda }: { onAbrirAyuda?: () => void } = {}) {
  const [abierto, setAbierto] = useState(false)
  const { autenticacion, usuario, salir } = useSesion()
  const botonMenu = useRef<HTMLButtonElement>(null)
  const botonCerrar = useRef<HTMLButtonElement>(null)
  const cajon = useRef<HTMLElement>(null)

  const cerrar = () => {
    setAbierto(false)
    botonMenu.current?.focus()
  }

  // Con el cajón abierto: foco dentro (Tab no sale a la página de detrás) y Escape lo cierra
  // devolviendo el foco al botón
  useEffect(() => {
    if (!abierto) return
    botonCerrar.current?.focus()
    const alPulsar = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setAbierto(false)
        botonMenu.current?.focus()
      } else if (cajon.current) {
        atraparTab(e, cajon.current)
      }
    }
    document.addEventListener('keydown', alPulsar)
    return () => document.removeEventListener('keydown', alPulsar)
  }, [abierto])

  return (
    <>
      {/* Escritorio: barra fija */}
      <aside className="fixed inset-y-0 left-0 z-40 hidden w-60 border-r border-slate-200 bg-slate-100/60 md:block dark:border-slate-800 dark:bg-slate-900/40">
        <ContenidoSidebar onAbrirAyuda={onAbrirAyuda} />
      </aside>

      {/* Móvil: cabecera + cajón */}
      <header className="sticky top-0 z-40 flex h-14 items-center justify-between border-b border-slate-200 bg-slate-50/95 px-4 backdrop-blur md:hidden dark:border-slate-800 dark:bg-slate-950/95">
        <Marca />
        <div className="flex shrink-0 items-center gap-2">
          <ThemeToggle variante="icono" />
          {autenticacion && usuario && (
            <button
              type="button"
              onClick={() => void salir()}
              className="rounded-md p-2 text-slate-600 hover:bg-slate-200/60 dark:text-slate-300 dark:hover:bg-slate-800"
              aria-label={`Salir (${usuario.correo})`}
            >
              <LogOut className="h-5 w-5" aria-hidden />
            </button>
          )}
          <button
            ref={botonMenu}
            type="button"
            onClick={() => setAbierto(true)}
            className="rounded-md p-2 text-slate-600 hover:bg-slate-200/60 dark:text-slate-300 dark:hover:bg-slate-800"
            aria-label="Abrir menú"
            aria-expanded={abierto}
            aria-controls="menu-movil"
          >
            <Menu className="h-5 w-5" />
          </button>
        </div>
      </header>

      {abierto && (
        <div className="fixed inset-0 z-50 md:hidden">
          <div className="animar-velo absolute inset-0 bg-slate-950/40" onClick={cerrar} />
          <aside
            ref={cajon}
            id="menu-movil"
            role="dialog"
            aria-modal="true"
            aria-label="Menú principal"
            className="animar-cajon absolute inset-y-0 left-0 w-64 border-r border-slate-200 bg-slate-50 dark:border-slate-800 dark:bg-slate-950"
          >
            <button
              ref={botonCerrar}
              type="button"
              onClick={cerrar}
              className="absolute right-3 top-5 rounded-md p-1.5 text-slate-500 hover:bg-slate-200/60 dark:hover:bg-slate-800"
              aria-label="Cerrar menú"
            >
              <X className="h-4 w-4" />
            </button>
            {/* Cerrar el cajón al navegar */}
            <ContenidoSidebar onNavegar={() => setAbierto(false)} onAbrirAyuda={onAbrirAyuda} />
          </aside>
        </div>
      )}
    </>
  )
}
