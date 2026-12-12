import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import {
  BrowserRouter,
  Navigate,
  Outlet,
  Route,
  Routes,
  useLocation,
  useNavigate,
  useSearchParams,
} from 'react-router-dom'
import { Toaster } from 'sonner'
import { api, EVENTO_SESION_EXPIRADA } from '@/api/client'
import type { Usuario } from '@/api/types'
import { AvisoDatosDanados } from '@/components/AvisoDatosDanados'
import { BannerActualizacion } from '@/components/BannerActualizacion'
import { ConfirmacionProvider } from '@/components/Confirmacion'
import { LimiteDeErrores } from '@/components/LimiteDeErrores'
import { PantallaError } from '@/components/PantallaError'
import {
  BarraTareasSegundoPlano,
  TareasSegundoPlanoProvider,
} from '@/components/TareasSegundoPlano'
import { Sidebar } from '@/components/layout/Sidebar'
import { SesionContext } from '@/hooks/useSesion'
import { destinoTrasEntrar, rutaDeAcceso } from '@/lib/acceso'
import { resolverAtajoGlobal } from '@/lib/atajos'
import { ErrorAPI } from '@/lib/errores'
import { borrarTutoria } from '@/lib/tutoriaGuardada'
import type { ContextoSesion } from '@/hooks/useSesion'

const BienvenidaView = lazy(() =>
  import('@/views/BienvenidaView').then((m) => ({ default: m.BienvenidaView }))
)
const LegalView = lazy(() => import('@/views/LegalView').then((m) => ({ default: m.LegalView })))
const PanelAyuda = lazy(() =>
  import('@/components/PanelAyuda').then((m) => ({ default: m.PanelAyuda }))
)
const LoginView = lazy(() => import('@/views/LoginView').then((m) => ({ default: m.LoginView })))

// Cada vista se descarga al visitarla: el JS inicial solo lleva el marco y lo compartido
const AjustesView = lazy(() => import('@/views/AjustesView').then((m) => ({ default: m.AjustesView })))
const AsignaturasView = lazy(() =>
  import('@/views/AsignaturasView').then((m) => ({ default: m.AsignaturasView }))
)
const CalendarioView = lazy(() =>
  import('@/views/CalendarioView').then((m) => ({ default: m.CalendarioView }))
)
const EstudiarView = lazy(() => import('@/views/EstudiarView').then((m) => ({ default: m.EstudiarView })))
const GuiaImprimirView = lazy(() =>
  import('@/views/GuiaImprimirView').then((m) => ({ default: m.GuiaImprimirView }))
)
const UsuariosView = lazy(() =>
  import('@/views/CuentaView').then((m) => ({ default: m.UsuariosView }))
)
const HoyView = lazy(() => import('@/views/HoyView').then((m) => ({ default: m.HoyView })))
const RevisionGuiaView = lazy(() =>
  import('@/views/RevisionGuiaView').then((m) => ({ default: m.RevisionGuiaView }))
)

/** Mientras baja el código de una vista: reserva el espacio para no mover el contenido. */
function Cargando() {
  return (
    <div role="status" aria-live="polite" className="min-h-[60vh] space-y-4">
      <span className="sr-only">Cargando…</span>
      <div className="h-9 w-2/3 rounded bg-slate-200 motion-safe:animate-pulse dark:bg-slate-800" />
      <div className="h-4 w-1/3 rounded bg-slate-200 motion-safe:animate-pulse dark:bg-slate-800" />
      <div className="h-40 rounded bg-slate-200/70 motion-safe:animate-pulse dark:bg-slate-800/70" />
    </div>
  )
}

/** Redirige a una ruta conservando los parámetros de búsqueda (query) */
function RedirigirConQuery({ ruta, tab }: { ruta: string; tab?: string }) {
  const [params] = useSearchParams()
  const p = new URLSearchParams(params)
  if (tab) p.set('tab', tab)
  const query = p.toString()
  return <Navigate to={`${ruta}${query ? `?${query}` : ''}`} replace />
}

/** Ya con sesión en `/entrar`: lleva a la página que se quería abrir, o a la portada. */
function TrasEntrar() {
  const [params] = useSearchParams()
  return <Navigate to={destinoTrasEntrar(params.get('volver'))} replace />
}

/** Una dirección que no existe en la aplicación: lo dice en lugar de llevar a Hoy sin avisar. */
function PaginaNoEncontrada() {
  const { pathname } = useLocation()
  return <PantallaError error={new ErrorAPI(404, `La página «${pathname}» no existe.`)} />
}

/** Marco de la aplicación: barra lateral, atajos globales, panel de ayuda y columna de contenido. */
function Marco() {
  const { pathname } = useLocation()
  const navigate = useNavigate()
  const [ayudaAbierta, setAyudaAbierta] = useState(false)

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const accion = resolverAtajoGlobal(e)
      if (!accion) return
      e.preventDefault()
      if (accion.tipo === 'ayuda') {
        setAyudaAbierta((v) => !v)
      } else {
        navigate(accion.ruta)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [navigate])

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 antialiased dark:bg-slate-950 dark:text-slate-100">
      <a
        href="#contenido"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[60] focus:rounded-md focus:bg-indigo-700 focus:px-3 focus:py-2 focus:text-sm focus:font-medium focus:text-white"
      >
        Saltar al contenido
      </a>
      <Sidebar onAbrirAyuda={() => setAyudaAbierta(true)} />
      {ayudaAbierta && (
        <Suspense fallback={null}>
          <PanelAyuda abierto alCerrar={() => setAyudaAbierta(false)} />
        </Suspense>
      )}
      <main id="contenido" tabIndex={-1} className="min-w-0 outline-none md:pl-60">
        <div className="mx-auto max-w-5xl px-4 py-8 sm:px-8 md:py-12">
          {/* key={pathname}: cada vista entra con un fundido; las pestañas (?tab=) no la reinician */}
          <BannerActualizacion />
          <AvisoDatosDanados />
          <BarraTareasSegundoPlano />
          <div key={pathname} className="animar-entrada">
            <LimiteDeErrores>
              <Suspense fallback={<Cargando />}>
                <Outlet />
              </Suspense>
            </LimiteDeErrores>
          </div>
        </div>
      </main>
    </div>
  )
}

type EstadoAcceso =
  | { fase: 'cargando' }
  | { fase: 'error'; error: unknown }
  | {
      fase: 'listo'
      autenticacion: boolean
      usuario: Usuario | null
      registro?: boolean
      registroConCodigo?: boolean
    }

/** Pantalla a página completa mientras se consulta la sesión: reserva el espacio, sin parpadeo. */
function PantallaCompleta({ children }: { children?: ReactNode }) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 dark:bg-slate-950">
      {children}
    </div>
  )
}

/** Consulta la sesión al arrancar y decide entre login y aplicación. */
function PuertaAcceso({ children }: { children: ReactNode }) {
  const [estado, setEstado] = useState<EstadoAcceso>({ fase: 'cargando' })
  const { pathname, search } = useLocation()

  const consultar = useCallback(() => {
    api
      .getSesion()
      .then((s) =>
        setEstado({
          fase: 'listo',
          autenticacion: s.autenticacion,
          usuario: s.usuario,
          registro: s.registro,
          registroConCodigo: s.registro_con_codigo,
        })
      )
      .catch((err) =>
        setEstado({
          fase: 'error',
          error: err,
        })
      )
  }, [])

  useEffect(() => {
    consultar()
  }, [consultar])

  // Cualquier 401 posterior (sesión caducada) devuelve al login
  useEffect(() => {
    const alExpirar = () =>
      setEstado((e) => (e.fase === 'listo' && e.autenticacion ? { ...e, usuario: null } : e))
    window.addEventListener(EVENTO_SESION_EXPIRADA, alExpirar)
    return () => window.removeEventListener(EVENTO_SESION_EXPIRADA, alExpirar)
  }, [])

  const salir = useCallback(async () => {
    try {
      await api.logout()
    } catch {
      // Aunque falle la red, se vuelve al login; el servidor decide si la cookie sigue viva
    }
    borrarTutoria() // la tutoría en curso es de la cuenta que sale
    // Recarga completa en la portada: borra el estado en memoria y la URL (con su tema, asignatura
    // o clase) de la cuenta anterior, para que la siguiente persona no vea nada suyo.
    window.location.replace('/')
  }, [])

  const valor = useMemo<ContextoSesion>(
    () => ({
      autenticacion: estado.fase === 'listo' && estado.autenticacion,
      usuario: estado.fase === 'listo' ? estado.usuario : null,
      registro:
        estado.fase !== 'listo' || !estado.registro
          ? 'cerrado'
          : estado.registroConCodigo
            ? 'codigo'
            : 'abierto',
      salir,
    }),
    [estado, salir]
  )

  if (estado.fase === 'cargando') {
    return (
      <PantallaCompleta>
        <div role="status" aria-live="polite">
          <span className="sr-only">Cargando…</span>
        </div>
      </PantallaCompleta>
    )
  }

  if (estado.fase === 'error') {
    return (
      <PantallaError
        pantallaCompleta
        error={estado.error}
        alReintentar={() => {
          setEstado({ fase: 'cargando' })
          consultar()
        }}
      />
    )
  }

  if (estado.autenticacion && !estado.usuario) {
    // Sin sesión: portada en `/`, páginas legales públicas, acceso en `/entrar` y el resto redirige
    if (pathname === '/') {
      return (
        <Suspense fallback={<PantallaCompleta />}>
          <BienvenidaView registro={Boolean(estado.registro)} />
        </Suspense>
      )
    }
    if (pathname === '/privacidad' || pathname === '/terminos') {
      return (
        <Suspense fallback={<PantallaCompleta />}>
          <LegalView
            pagina={pathname === '/privacidad' ? 'privacidad' : 'terminos'}
            independiente
          />
        </Suspense>
      )
    }
    if (pathname !== '/entrar') {
      return <Navigate to={rutaDeAcceso(pathname, search)} replace />
    }
    const consulta = new URLSearchParams(search)
    return (
      <Suspense fallback={<PantallaCompleta />}>
        <LoginView
          registro={Boolean(estado.registro)}
          registroConCodigo={Boolean(estado.registroConCodigo)}
          crear={Boolean(estado.registro) && consulta.has('crear')}
          alAcceder={(usuario) => setEstado({ ...estado, usuario })}
        />
      </Suspense>
    )
  }

  return <SesionContext.Provider value={valor}>{children}</SesionContext.Provider>
}

export default function App() {
  return (
    <BrowserRouter>
      <ConfirmacionProvider>
        <TareasSegundoPlanoProvider>
          <PuertaAcceso>
        <Routes>
          {/* Sin barra lateral: es la hoja que se imprime o guarda como PDF */}
          <Route
            path="/guia/:id/imprimir"
            element={
              <LimiteDeErrores>
                <Suspense fallback={<Cargando />}>
                  <GuiaImprimirView />
                </Suspense>
              </LimiteDeErrores>
            }
          />
          <Route path="/entrar" element={<TrasEntrar />} />
          <Route element={<Marco />}>
            <Route path="/" element={<HoyView />} />
            <Route path="/estudiar" element={<EstudiarView />} />
            <Route path="/calendario" element={<CalendarioView />} />
            <Route path="/asignaturas" element={<AsignaturasView />} />
            <Route path="/ajustes" element={<AjustesView />} />
            <Route path="/usuarios" element={<UsuariosView />} />
            <Route path="/privacidad" element={<LegalView pagina="privacidad" />} />
            <Route path="/terminos" element={<LegalView pagina="terminos" />} />
            <Route path="/guia/:id/revision" element={<RevisionGuiaView />} />
  
            {/* Rutas anteriores con redirección y conservación de query */}
            <Route path="/tutoria" element={<RedirigirConQuery ruta="/estudiar" tab="tutoria" />} />
            <Route path="/repaso" element={<RedirigirConQuery ruta="/estudiar" tab="repaso" />} />
            <Route path="/guia" element={<RedirigirConQuery ruta="/estudiar" tab="guia" />} />
            <Route path="/quiz" element={<RedirigirConQuery ruta="/estudiar" tab="repaso" />} />
            <Route path="/progreso" element={<Navigate to="/" replace />} />
            <Route path="/plugins" element={<RedirigirConQuery ruta="/ajustes" tab="plugins" />} />
            <Route path="/config" element={<RedirigirConQuery ruta="/ajustes" tab="config" />} />
            <Route path="/silabos" element={<RedirigirConQuery ruta="/asignaturas" />} />
            <Route path="/material" element={<RedirigirConQuery ruta="/asignaturas" tab="material" />} />
            <Route path="*" element={<PaginaNoEncontrada />} />
          </Route>
        </Routes>
      </PuertaAcceso>
        </TareasSegundoPlanoProvider>
      </ConfirmacionProvider>
      <Toaster position="bottom-right" closeButton />
    </BrowserRouter>
  )
}
