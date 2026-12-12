import { useEffect, useRef, useState } from 'react'
import type { CSSProperties, ReactNode } from 'react'
import {
  ArrowRight,
  BookOpen,
  CalendarDays,
  Download,
  FileText,
  GraduationCap,
  ListChecks,
  Monitor,
  RotateCw,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { ThemeToggle } from '@/components/ThemeToggle'
import { cn } from '@/lib/utils'
import './portada.css'

interface BienvenidaViewProps {
  /** El servidor permite que cada persona cree su cuenta */
  registro?: boolean
}

const URL_CODIGO = 'https://github.com/tcuenca1/modular-learning'
const URL_RELEASES = 'https://github.com/tcuenca1/modular-learning/releases/latest'
const URL_DESCARGA_ESCRITORIO =
  'https://github.com/tcuenca1/modular-learning/releases/latest/download/ModularLearning-Setup.exe'
const SEGUNDOS_POR_CAPTURA = 5

const BOTON =
  'portada-boton inline-flex h-12 items-center justify-center gap-2 rounded-md px-7 text-sm font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-400 focus-visible:ring-offset-2 focus-visible:ring-offset-slate-50 dark:focus-visible:ring-offset-slate-950'
const BOTON_PRIMARIO = `${BOTON} bg-indigo-700 text-white shadow-lg shadow-indigo-900/20 hover:bg-indigo-800 dark:bg-indigo-400 dark:text-slate-950 dark:hover:bg-indigo-300`
const BOTON_SECUNDARIO = `${BOTON} border border-slate-300 bg-white/60 hover:bg-white dark:border-slate-700 dark:bg-slate-900/60 dark:hover:bg-slate-800`

/** Capturas reales de la aplicación con los datos de ejemplo (`public/portada/`). */
const CAPTURAS = [
  {
    id: 'hoy',
    nombre: 'Hoy',
    texto: 'Qué clase te toca y cómo vas en cada asignatura.',
    alt: 'Pantalla Hoy: la siguiente clase pendiente y el avance de cada asignatura.',
  },
  {
    id: 'calendario',
    nombre: 'Calendario',
    texto: 'El semestre entero, con lo hecho y lo pendiente.',
    alt: 'Calendario del mes con las clases completadas y pendientes de dos asignaturas.',
  },
  {
    id: 'asignaturas',
    nombre: 'Asignaturas',
    texto: 'El cronograma que sale de tu sílabo, editable.',
    alt: 'Cronograma de una asignatura con fecha, tema, estado y materiales de cada clase.',
  },
  {
    id: 'estudiar',
    nombre: 'Estudiar',
    texto: 'Tutoría, repaso y guías a partir de cada clase.',
    alt: 'Pantalla de tutoría con las clases pendientes de una asignatura para elegir tema.',
  },
] as const

const FUNCIONES: { icono: ReactNode; titulo: string; texto: string }[] = [
  {
    icono: <CalendarDays className="h-5 w-5" aria-hidden />,
    titulo: 'Plan por clases',
    texto:
      'Sube el sílabo y obtén un cronograma con cada clase, su fecha y su objetivo. Puedes editarlo y marcar los cortes de parcial.',
  },
  {
    icono: <FileText className="h-5 w-5" aria-hidden />,
    titulo: 'Material en su sitio',
    texto:
      'Tus diapositivas, lecturas y apuntes se convierten en notas y quedan asociados a la clase a la que pertenecen.',
  },
  {
    icono: <GraduationCap className="h-5 w-5" aria-hidden />,
    titulo: 'Tutoría paso a paso',
    texto:
      'El tutor explica cada clase por pasos, con lo que ya viste como contexto, y responde tus dudas en el momento.',
  },
  {
    icono: <ListChecks className="h-5 w-5" aria-hidden />,
    titulo: 'Cuestionarios',
    texto:
      'Preguntas sobre los temas que ya completaste, con explicación de cada respuesta y refuerzo de lo que fallas.',
  },
  {
    icono: <RotateCw className="h-5 w-5" aria-hidden />,
    titulo: 'Repaso espaciado',
    texto:
      'Tarjetas programadas para volver a cada tema justo antes de olvidarlo, sin tener que llevar la cuenta.',
  },
  {
    icono: <BookOpen className="h-5 w-5" aria-hidden />,
    titulo: 'Guías para imprimir',
    texto:
      'Cuadernos de estudio en PDF de una o varias clases, para estudiar sin conexión o en papel.',
  },
]

const PASOS = [
  { titulo: 'Crea una asignatura', texto: 'Con su nombre basta para empezar.' },
  { titulo: 'Sube el sílabo', texto: 'La IA arma el cronograma de clases a partir de él.' },
  { titulo: 'Estudia cada clase', texto: 'Tutoría, cuestionario y repaso, clase por clase.' },
]

function retraso(ms: number): CSSProperties {
  return { animationDelay: `${ms}ms`, transitionDelay: `${ms}ms` }
}

/** Marca con `.visible` los `.portada-revelar` del contenedor cuando entran en pantalla. */
function useRevelar() {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const elementos = ref.current?.querySelectorAll('.portada-revelar') ?? []
    if (typeof IntersectionObserver === 'undefined') {
      elementos.forEach((e) => e.classList.add('visible'))
      return
    }
    const observador = new IntersectionObserver(
      (entradas) => {
        for (const entrada of entradas) {
          if (entrada.isIntersecting) {
            entrada.target.classList.add('visible')
            observador.unobserve(entrada.target)
          }
        }
      },
      { threshold: 0.15, rootMargin: '0px 0px -40px 0px' }
    )
    elementos.forEach((e) => observador.observe(e))
    return () => observador.disconnect()
  }, [])
  return ref
}

/** Ventana con las capturas de la aplicación; cambia sola salvo con «menos movimiento». */
function Escaparate() {
  const [activa, setActiva] = useState(0)
  const [pausa, setPausa] = useState(false)
  const [conMovimiento] = useState(
    () =>
      typeof window !== 'undefined' &&
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-reduced-motion: no-preference)').matches
  )
  const girando = conMovimiento && !pausa

  useEffect(() => {
    if (!girando) return
    const id = window.setTimeout(
      () => setActiva((a) => (a + 1) % CAPTURAS.length),
      SEGUNDOS_POR_CAPTURA * 1000
    )
    return () => window.clearTimeout(id)
  }, [girando, activa])

  const captura = CAPTURAS[activa]

  return (
    <div
      className="portada-ventana"
      onMouseEnter={() => setPausa(true)}
      onMouseLeave={() => setPausa(false)}
      onFocus={() => setPausa(true)}
      onBlur={() => setPausa(false)}
    >
      <div className="flex flex-wrap items-center justify-center gap-2" role="group" aria-label="Pantallas de la aplicación">
        {CAPTURAS.map((c, i) => (
          <button
            key={c.id}
            type="button"
            aria-pressed={i === activa}
            onClick={() => setActiva(i)}
            className={cn(
              'relative min-h-11 cursor-pointer overflow-hidden rounded-full border px-4 text-sm font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-400',
              i === activa
                ? 'border-indigo-700 bg-indigo-700 text-white dark:border-indigo-400 dark:bg-indigo-400 dark:text-slate-950'
                : 'border-slate-300 bg-white/70 text-slate-700 hover:border-indigo-400 dark:border-slate-700 dark:bg-slate-900/70 dark:text-slate-300'
            )}
          >
            {c.nombre}
            {i === activa && girando && (
              <span
                key={activa}
                aria-hidden
                className="portada-progreso absolute inset-x-0 bottom-0 h-0.5 origin-left bg-amber-300"
                style={{ animationDuration: `${SEGUNDOS_POR_CAPTURA}s` }}
              />
            )}
          </button>
        ))}
      </div>
      <p className="mt-3 text-center text-sm text-slate-600 dark:text-slate-400" aria-live="polite">
        {captura.texto}
      </p>

      <div className="mt-5 overflow-hidden rounded-xl border border-slate-300 bg-slate-50 shadow-2xl shadow-indigo-950/20 dark:border-slate-700 dark:bg-slate-950 dark:shadow-black/60">
        <div
          className="flex items-center gap-1.5 border-b border-slate-200 bg-slate-100 px-4 py-2.5 dark:border-slate-800 dark:bg-slate-900"
          aria-hidden
        >
          <span className="h-2.5 w-2.5 rounded-full bg-slate-300 dark:bg-slate-700" />
          <span className="h-2.5 w-2.5 rounded-full bg-slate-300 dark:bg-slate-700" />
          <span className="h-2.5 w-2.5 rounded-full bg-slate-300 dark:bg-slate-700" />
          <span className="ml-3 truncate rounded bg-slate-200 px-3 py-0.5 font-mono text-[11px] text-slate-600 dark:bg-slate-800 dark:text-slate-400">
            modular-learning / {captura.id}
          </span>
        </div>
        {/* Una captura por tema: solo se descarga la del tema activo */}
        <img
          key={`${captura.id}-claro`}
          src={`/portada/${captura.id}-claro.png`}
          alt={captura.alt}
          width={1280}
          height={800}
          loading="lazy"
          className="portada-captura block h-auto w-full dark:hidden"
        />
        <img
          key={captura.id}
          src={`/portada/${captura.id}.png`}
          alt={captura.alt}
          width={1280}
          height={800}
          loading="lazy"
          className="portada-captura hidden h-auto w-full dark:block"
        />
      </div>
    </div>
  )
}

/** Portada pública: se muestra en `/` cuando el servidor pide iniciar sesión y no hay sesión. */
export function BienvenidaView({ registro = false }: BienvenidaViewProps) {
  const ref = useRevelar()

  return (
    <div
      ref={ref}
      className="relative flex min-h-screen flex-col overflow-x-clip bg-slate-50 text-slate-900 antialiased dark:bg-slate-950 dark:text-slate-100"
    >
      {/* Halos de fondo: decorativos, se mueven muy despacio */}
      <div aria-hidden className="pointer-events-none absolute inset-x-0 top-0 h-[900px] overflow-hidden">
        <div className="portada-halo-a absolute -left-40 -top-40 h-[520px] w-[520px] rounded-full bg-indigo-400/25 blur-3xl dark:bg-indigo-400/15" />
        <div className="portada-halo-b absolute -right-32 top-24 h-[460px] w-[460px] rounded-full bg-amber-300/30 blur-3xl dark:bg-amber-300/10" />
      </div>

      <header className="portada-sube relative mx-auto flex w-full max-w-6xl items-center justify-between gap-3 px-4 py-4 sm:px-8">
        <div className="flex min-w-0 items-center gap-2.5">
          <img src="/favicon.svg" alt="" className="h-9 w-9 shrink-0" />
          <span className="truncate font-display text-xl font-semibold">Modular Learning</span>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          <ThemeToggle compacto />
          <Link
            to="/entrar"
            className="inline-flex h-11 items-center rounded-md border border-slate-300 bg-white/60 px-4 text-sm font-medium hover:bg-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-400 dark:border-slate-700 dark:bg-slate-900/60 dark:hover:bg-slate-800"
          >
            Iniciar sesión
          </Link>
        </div>
      </header>

      <main className="relative mx-auto w-full max-w-6xl flex-1 px-4 pb-20 sm:px-8">
        <section className="pt-12 text-center sm:pt-20">
          <p
            className="portada-sube text-sm font-medium uppercase tracking-[0.18em] text-indigo-700 dark:text-indigo-300"
            style={retraso(80)}
          >
            Cuaderno de estudio con IA
          </p>
          <h1
            className="portada-sube mx-auto mt-4 max-w-4xl font-display text-4xl font-semibold leading-[1.1] text-slate-900 sm:text-6xl dark:text-slate-50"
            style={retraso(160)}
          >
            Tu semestre dividido en{' '}
            <span className="relative inline-block whitespace-nowrap">
              <span
                aria-hidden
                className="portada-marcador absolute inset-x-0 bottom-1 h-[0.38em] origin-left rounded-sm bg-amber-300/80 dark:bg-amber-300/30"
              />
              <span className="relative">clases</span>
            </span>
            , con tutoría y repaso de cada una.
          </h1>
          <p
            className="portada-sube mx-auto mt-6 max-w-2xl text-base text-slate-600 sm:text-lg dark:text-slate-400"
            style={retraso(260)}
          >
            Modular Learning lee el sílabo de tu asignatura y lo convierte en un plan clase por
            clase. De cada clase cuelga todo lo demás: tu material, la tutoría con IA, los
            cuestionarios y el repaso.
          </p>
          <div
            className="portada-sube mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row"
            style={retraso(360)}
          >
            {registro && (
              <Link to="/entrar?crear=1" className={BOTON_PRIMARIO}>
                Crear cuenta gratis <ArrowRight className="h-4 w-4" aria-hidden />
              </Link>
            )}
            <Link to="/entrar" className={registro ? BOTON_SECUNDARIO : BOTON_PRIMARIO}>
              Iniciar sesión
            </Link>
          </div>
          {!registro && (
            <p className="portada-sube mt-4 text-sm text-slate-600 dark:text-slate-400" style={retraso(420)}>
              ¿No tienes cuenta? Pídela a quien administra este servidor.
            </p>
          )}
        </section>

        <section aria-label="La aplicación por dentro" className="mt-14 sm:mt-20">
          <Escaparate />
        </section>

        <section aria-labelledby="bienvenida-funciones" className="mt-24">
          <div className="portada-revelar text-center">
            <h2 id="bienvenida-funciones" className="font-display text-3xl font-semibold sm:text-4xl">
              Todo cuelga de la clase
            </h2>
            <p className="mx-auto mt-3 max-w-xl text-slate-600 dark:text-slate-400">
              No es un chat suelto: cada explicación, pregunta y tarjeta sabe a qué clase pertenece
              y qué viste antes.
            </p>
          </div>
          <ul className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FUNCIONES.map((f, i) => (
              <li key={f.titulo} className="portada-revelar" style={retraso((i % 3) * 90)}>
                <div className="portada-tarjeta h-full rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
                  <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
                    {f.icono}
                  </div>
                  <h3 className="mt-4 text-lg font-semibold text-slate-900 dark:text-slate-50">
                    {f.titulo}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                    {f.texto}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="bienvenida-pasos" className="mt-24">
          <h2
            id="bienvenida-pasos"
            className="portada-revelar text-center font-display text-3xl font-semibold sm:text-4xl"
          >
            Empiezas en tres pasos
          </h2>
          <ol className="mt-10 grid gap-6 sm:grid-cols-3">
            {PASOS.map((p, i) => (
              <li key={p.titulo} className="portada-revelar text-center" style={retraso(i * 120)}>
                <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-indigo-700 font-display text-xl font-semibold text-white dark:bg-indigo-400 dark:text-slate-950">
                  {i + 1}
                </span>
                <h3 className="mt-4 text-lg font-semibold text-slate-900 dark:text-slate-50">
                  {p.titulo}
                </h3>
                <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{p.texto}</p>
              </li>
            ))}
          </ol>
        </section>

        <section
          aria-labelledby="bienvenida-escritorio"
          className="portada-revelar mt-24 rounded-2xl border border-slate-200 bg-white px-6 py-10 shadow-sm sm:px-10 dark:border-slate-800 dark:bg-slate-900"
        >
          <div className="flex flex-col items-start justify-between gap-6 md:flex-row md:items-center">
            <div className="max-w-xl">
              <div className="inline-flex items-center gap-2 rounded-full bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
                <Monitor className="h-3.5 w-3.5" aria-hidden />
                App de escritorio
              </div>
              <h2
                id="bienvenida-escritorio"
                className="mt-3 font-display text-2xl font-semibold text-slate-900 sm:text-3xl dark:text-slate-50"
              >
                ¿Prefieres conectar tus carpetas locales y Obsidian?
              </h2>
              <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                Usa la versión web desde cualquier dispositivo, o instala la app de escritorio en tu
                equipo para sincronizar directamente tu carpeta de material, tus proyectos y tu
                bóveda de Obsidian sin salir de tu ordenador.
              </p>
            </div>
            <div className="flex shrink-0 flex-col items-start gap-2 md:items-end">
              <a
                href={URL_DESCARGA_ESCRITORIO}
                target="_blank"
                rel="noreferrer"
                className={BOTON_PRIMARIO}
              >
                <Download className="h-4 w-4" aria-hidden />
                Descargar para Windows (.exe)
              </a>
              <a
                href={URL_RELEASES}
                target="_blank"
                rel="noreferrer"
                className="text-xs font-medium text-indigo-700 underline underline-offset-2 hover:text-indigo-900 dark:text-indigo-300 dark:hover:text-indigo-100"
              >
                Versión portable (.zip), SHA-256 y otras versiones
              </a>
              <p className="max-w-xs text-[11px] leading-snug text-slate-500 md:text-right dark:text-slate-400">
                Software libre sin firma comercial: si Windows muestra SmartScreen, pulsa{' '}
                <em>Más información → Ejecutar de todas formas</em>.
              </p>
            </div>
          </div>
        </section>

        <section className="portada-revelar mt-12 rounded-2xl border border-indigo-200 bg-indigo-50 px-6 py-12 text-center dark:border-indigo-900 dark:bg-indigo-950/40">
          <h2 className="font-display text-3xl font-semibold text-slate-900 dark:text-slate-50">
            Organiza tu semestre hoy
          </h2>
          <p className="mx-auto mt-3 max-w-lg text-slate-600 dark:text-slate-400">
            Es software libre: puedes usarlo aquí o instalarlo en tu propio equipo.
          </p>
          <div className="mt-7 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <Link to={registro ? '/entrar?crear=1' : '/entrar'} className={BOTON_PRIMARIO}>
              {registro ? 'Crear cuenta gratis' : 'Iniciar sesión'}
              <ArrowRight className="h-4 w-4" aria-hidden />
            </Link>
            <a href={URL_CODIGO} target="_blank" rel="noreferrer" className={BOTON_SECUNDARIO}>
              Ver el código
            </a>
          </div>
        </section>
      </main>

      <footer className="relative border-t border-slate-200 dark:border-slate-800">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-5 text-sm text-slate-600 sm:px-8 dark:text-slate-400">
          <p>
            Software libre bajo licencia AGPL-3.0.{' '}
            <a
              href={URL_CODIGO}
              target="_blank"
              rel="noreferrer"
              className="font-medium text-indigo-700 underline underline-offset-2 hover:text-indigo-900 dark:text-indigo-300 dark:hover:text-indigo-100"
            >
              Código fuente
            </a>
          </p>
          <nav aria-label="Información legal" className="flex items-center gap-4">
            <Link
              to="/privacidad"
              className="font-medium text-slate-600 underline underline-offset-2 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-100"
            >
              Privacidad
            </Link>
            <Link
              to="/terminos"
              className="font-medium text-slate-600 underline underline-offset-2 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-100"
            >
              Términos
            </Link>
          </nav>
        </div>
      </footer>
    </div>
  )
}
