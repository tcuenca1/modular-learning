import { ArrowLeft, ExternalLink, FileText, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'
import { ThemeToggle } from '@/components/ThemeToggle'

const URL_CODIGO = 'https://github.com/tcuenca1/modular-learning'

export type PaginaLegal = 'privacidad' | 'terminos'

interface LegalViewProps {
  pagina: PaginaLegal
  /** Muestra la cabecera completa cuando se visita fuera del marco de la aplicación (sin sesión). */
  independiente?: boolean
}

function Seccion({ titulo, children }: { titulo: string; children: React.ReactNode }) {
  return (
    <section className="space-y-2.5">
      <h2 className="font-display text-xl font-semibold text-slate-900 dark:text-slate-100">
        {titulo}
      </h2>
      <div className="space-y-2.5 text-sm leading-relaxed text-slate-700 sm:text-[0.95rem] dark:text-slate-300">
        {children}
      </div>
    </section>
  )
}

function ContenidoPrivacidad() {
  return (
    <div className="space-y-8">
      <Seccion titulo="1. Dos modos de uso: web administrada o equipo local">
        <p>
          <strong>Modular Learning</strong> es software libre autoalojado. El lugar donde se guardan
          tus datos depende de cómo lo estés utilizando:
        </p>
        <ul className="list-disc space-y-1.5 pl-5">
          <li>
            <strong>En tu propio equipo (App Desktop o instalación local):</strong> tus asignaturas,
            cronogramas, material de estudio y progreso permanecen en la carpeta local de datos de
            tu ordenador. No existe telemetría ni envío a servidores propios del proyecto.
          </li>
          <li>
            <strong>En una instancia web con cuentas:</strong> los datos se almacenan en el servidor
            y base de datos que opera quien administra esta instancia, aislados por cuenta de
            usuario.
          </li>
        </ul>
      </Seccion>

      <Seccion titulo="2. Qué datos se guardan">
        <ul className="list-disc space-y-1.5 pl-5">
          <li>
            <strong>Cuenta y sesión (solo si el acceso por cuentas está activo):</strong> tu correo
            electrónico, una contraseña cifrada con <em>scrypt</em> (nunca en texto plano) y el
            registro de sesiones abiertas para que puedas cerrarlas una a una.
          </li>
          <li>
            <strong>Contenido académico que subes o generas:</strong> asignaturas, sílabos,
            cronogramas, archivos de material, sesiones de tutoría, resultados de cuestionarios,
            repaso espaciado y guías de estudio.
          </li>
          <li>
            <strong>Registro básico de seguridad y actividad:</strong> en instancias con login se
            conserva un registro acotado (30 días) de accesos, acciones por cuenta y dirección IP
            para proteger el servicio frente a abusos y permitir auditoría administrativa.
          </li>
        </ul>
      </Seccion>

      <Seccion titulo="3. Qué se envía al proveedor de inteligencia artificial">
        <p>
          Solo cuando solicitas una función asistida por IA (lectura de sílabo, tutoría paso a paso,
          generación de cuestionarios, procesamiento de material o guías de estudio), el texto
          necesario para esa consulta se envía al proveedor de IA configurado en esta instancia
          (por defecto <strong>Google Gemini</strong>, o una API compatible con OpenAI si así fue
          configurada).
        </p>
        <p>
          El tratamiento que ese proveedor realice de las solicitudes se rige por sus propias
          condiciones de servicio y privacidad. Te recomendamos no incluir datos personales
          sensibles, contraseñas ni documentos confidenciales en los archivos que subas para
          estudiar.
        </p>
      </Seccion>

      <Seccion titulo="4. Cookies y almacenamiento en el navegador">
        <p>
          La aplicación utiliza únicamente cookies técnicas estrictamente necesarias para mantener tu
          sesión iniciada (cuando el acceso por cuentas está habilitado) y almacenamiento local del
          navegador para preferencias como el tema claro/oscuro o el borrador de una tutoría en
          curso. No se utilizan cookies publicitarias ni rastreadores de terceros.
        </p>
      </Seccion>

      <Seccion titulo="5. Borrado de cuenta y control de tus datos">
        <p>
          Puedes eliminar tus asignaturas, materiales y guías directamente desde la aplicación en
          cualquier momento. Si usas una instancia web con cuentas y deseas eliminar tu cuenta y
          todos los datos asociados, solicítalo a quien administra este servidor (o elimínala desde
          el panel de cuentas si tienes permisos de administración). En uso local o Desktop basta
          con borrar tu carpeta de datos.
        </p>
      </Seccion>
    </div>
  )
}

function ContenidoTerminos() {
  return (
    <div className="space-y-8">
      <Seccion titulo="1. Naturaleza del proyecto y licencia">
        <p>
          <strong>Modular Learning</strong> es una herramienta académica de código abierto publicada
          bajo la licencia{' '}
          <a
            href={URL_CODIGO}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 font-medium text-indigo-700 underline underline-offset-2 hover:text-indigo-900 dark:text-indigo-300 dark:hover:text-indigo-100"
          >
            GNU AGPL-3.0
            <ExternalLink className="h-3.5 w-3.5" aria-hidden />
          </a>
          . Puedes consultar el código fuente, ejecutar tu propia instancia o contribuir al
          proyecto libremente respetando los términos de dicha licencia.
        </p>
      </Seccion>

      <Seccion titulo="2. Uso académico responsable y límites de la IA">
        <p>
          Las explicaciones, resúmenes, cuestionarios y guías generadas con inteligencia artificial
          son material de apoyo al estudio. La IA puede cometer errores, omitir matices o
          interpretar de forma imprecisa un sílabo o documento.
        </p>
        <p>
          El uso de Modular Learning no sustituye las clases, la bibliografía oficial ni el criterio
          de tu profesorado. Verifica siempre fechas de exámenes, fórmulas y definiciones críticas
          frente a tus fuentes oficiales.
        </p>
      </Seccion>

      <Seccion titulo="3. Contenido que subes a la plataforma">
        <p>
          Eres responsable de los sílabos, diapositivas, apuntes y demás archivos que cargues en la
          aplicación, así como de asegurarte de contar con derecho a utilizarlos para tu estudio
          personal. Queda prohibido utilizar la instancia para almacenar contenido ilícito o
          intentar comprometer la seguridad o disponibilidad del servicio.
        </p>
      </Seccion>

      <Seccion titulo="4. Cuotas, disponibilidad y ausencia de garantías">
        <p>
          En instancias web compartidas, el administrador puede establecer límites diarios de
          consultas a la IA, topes de tamaño de archivo o suspender cuentas que hagan un uso abusivo
          del servicio.
        </p>
        <p>
          El software se ofrece «tal cual», sin garantía de disponibilidad ininterrumpida ni de
          idoneidad para un fin particular. Mantén siempre una copia de tus apuntes y documentos
          importantes fuera de la plataforma.
        </p>
      </Seccion>
    </div>
  )
}

export function LegalView({ pagina, independiente = false }: LegalViewProps) {
  const esPrivacidad = pagina === 'privacidad'
  const Icono = esPrivacidad ? ShieldCheck : FileText

  const cuerpo = (
    <article className="mx-auto w-full max-w-3xl space-y-8">
      <div className="space-y-4 border-b border-slate-200 pb-6 dark:border-slate-800">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Link
            to="/"
            className="toque inline-flex items-center gap-1.5 rounded-md text-sm font-medium text-indigo-700 hover:text-indigo-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 dark:text-indigo-300 dark:hover:text-indigo-100"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden />
            Volver al inicio
          </Link>
          <nav aria-label="Documentos legales" className="flex items-center gap-2 text-sm">
            <Link
              to="/privacidad"
              aria-current={esPrivacidad ? 'page' : undefined}
              className={`toque inline-flex items-center rounded-md px-3 py-1.5 font-medium transition-colors ${
                esPrivacidad
                  ? 'bg-indigo-100 text-indigo-900 dark:bg-indigo-950 dark:text-indigo-200'
                  : 'text-slate-600 hover:bg-slate-200/60 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-100'
              }`}
            >
              Privacidad
            </Link>
            <Link
              to="/terminos"
              aria-current={!esPrivacidad ? 'page' : undefined}
              className={`toque inline-flex items-center rounded-md px-3 py-1.5 font-medium transition-colors ${
                !esPrivacidad
                  ? 'bg-indigo-100 text-indigo-900 dark:bg-indigo-950 dark:text-indigo-200'
                  : 'text-slate-600 hover:bg-slate-200/60 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-100'
              }`}
            >
              Términos
            </Link>
          </nav>
        </div>

        <div className="flex items-start gap-3 pt-2">
          <span className="mt-1 inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
            <Icono className="h-5 w-5" aria-hidden />
          </span>
          <div>
            <h1 className="font-display text-3xl font-semibold text-slate-900 dark:text-slate-50">
              {esPrivacidad ? 'Política de privacidad' : 'Términos de uso'}
            </h1>
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
              {esPrivacidad
                ? 'Cómo se almacenan tus datos y qué información se envía al proveedor de IA.'
                : 'Condiciones básicas de uso de Modular Learning y licencia de software libre.'}
            </p>
          </div>
        </div>
      </div>

      {esPrivacidad ? <ContenidoPrivacidad /> : <ContenidoTerminos />}
    </article>
  )

  if (!independiente) {
    return cuerpo
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900 antialiased dark:bg-slate-950 dark:text-slate-100">
      <header className="mx-auto flex w-full max-w-5xl items-center justify-between gap-3 px-4 py-4 sm:px-8">
        <Link to="/" className="toque flex min-w-0 items-center gap-2.5">
          <img src="/favicon.svg" alt="" className="h-8 w-8 shrink-0" />
          <span className="truncate font-display text-lg font-semibold">Modular Learning</span>
        </Link>
        <ThemeToggle compacto />
      </header>
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8 sm:px-8 sm:py-12">{cuerpo}</main>
      <footer className="border-t border-slate-200 dark:border-slate-800">
        <p className="mx-auto max-w-5xl px-4 py-5 text-sm text-slate-600 sm:px-8 dark:text-slate-400">
          Modular Learning · Software libre bajo licencia AGPL-3.0.{' '}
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
