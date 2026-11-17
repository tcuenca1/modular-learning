import type { ReactNode } from 'react'
import {
  BookOpen,
  CalendarDays,
  FileText,
  GraduationCap,
  ListChecks,
  RotateCw,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { ThemeToggle } from '@/components/ThemeToggle'

interface BienvenidaViewProps {
  /** El servidor permite que cada persona cree su cuenta */
  registro?: boolean
}

const URL_CODIGO = 'https://github.com/tcuenca1/modular-learning'

const BOTON =
  'inline-flex h-11 items-center justify-center rounded-md px-6 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-400 focus-visible:ring-offset-2 focus-visible:ring-offset-slate-50 dark:focus-visible:ring-offset-slate-950'
const BOTON_PRIMARIO = `${BOTON} bg-indigo-700 text-white hover:bg-indigo-800 dark:bg-indigo-400 dark:text-slate-950 dark:hover:bg-indigo-300`
const BOTON_SECUNDARIO = `${BOTON} border border-slate-300 hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800`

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

/** Portada pública: se muestra en `/` cuando el servidor pide iniciar sesión y no hay sesión. */
export function BienvenidaView({ registro = false }: BienvenidaViewProps) {
  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900 antialiased dark:bg-slate-950 dark:text-slate-100">
      <header className="mx-auto flex w-full max-w-5xl items-center justify-between gap-3 px-4 py-3 sm:px-8">
        <div className="flex min-w-0 items-center gap-2.5">
          <img src="/favicon.svg" alt="" className="h-8 w-8 shrink-0" />
          <span className="truncate font-display text-lg font-semibold">Modular Learning</span>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          <ThemeToggle compacto />
          <Link to="/entrar" className={`${BOTON_SECUNDARIO} px-4`}>
            Iniciar sesión
          </Link>
        </div>
      </header>

      <main className="mx-auto w-full max-w-5xl flex-1 px-4 pb-16 sm:px-8">
        <section className="py-12 sm:py-20">
          <p className="text-sm font-medium uppercase tracking-wider text-indigo-700 dark:text-indigo-300">
            Cuaderno de estudio
          </p>
          <h1 className="mt-3 max-w-3xl font-display text-4xl font-semibold leading-tight text-slate-900 sm:text-5xl dark:text-slate-50">
            Tu semestre dividido en clases, con tutoría y repaso de cada una.
          </h1>
          <p className="mt-5 max-w-2xl text-base text-slate-600 sm:text-lg dark:text-slate-400">
            Modular Learning lee el sílabo de tu asignatura y lo convierte en un plan clase por
            clase. De cada clase cuelga todo lo demás: tu material, la tutoría con IA, los
            cuestionarios y el repaso.
          </p>
          <div className="mt-8 flex flex-col gap-3 sm:flex-row">
            {registro && (
              <Link to="/entrar?crear=1" className={BOTON_PRIMARIO}>
                Crear cuenta
              </Link>
            )}
            <Link to="/entrar" className={registro ? BOTON_SECUNDARIO : BOTON_PRIMARIO}>
              Iniciar sesión
            </Link>
          </div>
          {!registro && (
            <p className="mt-4 text-sm text-slate-600 dark:text-slate-400">
              ¿No tienes cuenta? Pídela a quien administra este servidor.
            </p>
          )}
        </section>

        <section aria-labelledby="bienvenida-funciones">
          <h2 id="bienvenida-funciones" className="font-display text-2xl font-semibold">
            Qué puedes hacer
          </h2>
          <ul className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FUNCIONES.map((f) => (
              <li
                key={f.titulo}
                className="rounded-lg border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900"
              >
                <div className="flex h-9 w-9 items-center justify-center rounded-md bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
                  {f.icono}
                </div>
                <h3 className="mt-3 font-semibold text-slate-900 dark:text-slate-50">{f.titulo}</h3>
                <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-400">{f.texto}</p>
              </li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="bienvenida-pasos" className="mt-14">
          <h2 id="bienvenida-pasos" className="font-display text-2xl font-semibold">
            Cómo se empieza
          </h2>
          <ol className="mt-6 grid gap-4 sm:grid-cols-3">
            {PASOS.map((p, i) => (
              <li key={p.titulo} className="flex gap-3">
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-indigo-700 text-sm font-semibold text-white dark:bg-indigo-400 dark:text-slate-950">
                  {i + 1}
                </span>
                <div>
                  <h3 className="font-semibold text-slate-900 dark:text-slate-50">{p.titulo}</h3>
                  <p className="mt-0.5 text-sm text-slate-600 dark:text-slate-400">{p.texto}</p>
                </div>
              </li>
            ))}
          </ol>
        </section>
      </main>

      <footer className="border-t border-slate-200 dark:border-slate-800">
        <p className="mx-auto max-w-5xl px-4 py-5 text-sm text-slate-600 sm:px-8 dark:text-slate-400">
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
      </footer>
    </div>
  )
}
