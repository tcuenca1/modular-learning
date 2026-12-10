import { useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ArrowLeft, Download, Printer } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { Guia } from '@/api/types'
import { Markdown } from '@/components/Markdown'
import { PantallaError } from '@/components/PantallaError'
import { formatoCorto, parsearFecha } from '@/lib/asignaturas'
import { abrirArchivoLocal, descargarArchivo } from '@/lib/desktop'
import { NOMBRE_EXTENSION, PARAMETRO_GUARDAR_PDF } from '@/lib/guias'

const formatoLargo = new Intl.DateTimeFormat('es', { day: 'numeric', month: 'long', year: 'numeric' })

function fechaCorta(valor: string): string {
  const f = parsearFecha(valor)
  return f ? formatoCorto.format(f) : ''
}

/**
 * Guía lista para imprimir o guardar como PDF en formato A4, siempre en claro aunque el sistema
 * esté en modo oscuro, una clase por página.
 */
export function GuiaImprimirView() {
  const { id = '' } = useParams()
  const [guia, setGuia] = useState<Guia | null>(null)
  const [error, setError] = useState<unknown>(null)
  const [descargandoPdf, setDescargandoPdf] = useState(false)
  const [parametros, setParametros] = useSearchParams()
  const guardarAlCargar = parametros.get(PARAMETRO_GUARDAR_PDF) === '1'

  useEffect(() => {
    api
      .getGuia(id)
      .then(setGuia)
      .catch(setError)
  }, [id])

  // El título es el nombre de archivo que propone el diálogo de "Guardar como PDF"
  useEffect(() => {
    if (!guia) return
    const anterior = document.title
    const fecha = new Date().toISOString().slice(0, 10)
    document.title = `Guia ${guia.materia} ${fecha}`
    return () => {
      document.title = anterior
    }
  }, [guia])

  // «Descargar PDF»: abre el diálogo de imprimir cuando la guía y sus fuentes están listas. Se
  // quita el parámetro para que recargar o volver atrás no lo abra otra vez.
  useEffect(() => {
    if (!guardarAlCargar || !guia?.completa) return
    let cancelado = false
    const listas = document.fonts?.ready ?? Promise.resolve()
    void listas.then(() => {
      if (cancelado) return
      setParametros({}, { replace: true })
      window.print()
    })
    return () => {
      cancelado = true
    }
  }, [guardarAlCargar, guia, setParametros])

  if (error) {
    return <PantallaError pantallaCompleta error={error} />
  }

  if (guia && !guia.completa) {
    return (
      <div className="hoja-fondo flex min-h-screen items-center justify-center p-4">
        <div className="max-w-md space-y-3 rounded-lg bg-white p-6 text-slate-800">
          <p>Esta guía todavía no está generada por completo.</p>
          <Link to="/estudiar?tab=guia" className="text-indigo-700 underline underline-offset-4">
            Volver a Guía offline
          </Link>
        </div>
      </div>
    )
  }

  if (!guia) {
    return <div className="hoja-fondo min-h-screen" />
  }

  const creada = parsearFecha(guia.creada)
  const conRespuestas = guia.clases.some((c) => c.respuestas)

  const handleDescargarPdfDirecto = async () => {
    if (descargandoPdf) return
    try {
      setDescargandoPdf(true)
      const { blob, filename } = await api.descargarPdfGuia(guia.id)
      const res = await descargarArchivo(filename, blob, 'application/pdf')
      if (!res.guardado) {
        toast.error('No se pudo guardar el PDF en Descargas.')
        return
      }
      toast.success('PDF descargado', {
        description: res.ruta ? `Guardado en ${res.ruta}` : `Se descargó ${filename}.`,
        ...(res.ruta
          ? {
              action: {
                label: 'Abrir archivo',
                onClick: () => void abrirArchivoLocal(res.ruta!),
              },
            }
          : {}),
      })
    } catch (err) {
      toast.error('No se pudo descargar el PDF', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setDescargandoPdf(false)
    }
  }

  return (
    <div className="hoja-fondo min-h-screen">
      <div className="no-imprimir sticky top-0 z-10 border-b border-slate-300 bg-slate-100/95 backdrop-blur">
        <div className="mx-auto flex max-w-[210mm] flex-wrap items-center justify-between gap-3 px-4 py-3">
          <Link to="/estudiar?tab=guia" className="inline-flex items-center gap-1.5 text-sm text-slate-700 hover:text-slate-950">
            <ArrowLeft className="h-4 w-4" /> Guía offline
          </Link>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={descargandoPdf}
              onClick={() => void handleDescargarPdfDirecto()}
              className="inline-flex cursor-pointer items-center gap-2 rounded-md bg-indigo-700 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-800 disabled:opacity-60"
            >
              <Download className="h-4 w-4" />
              {descargandoPdf ? 'Descargando…' : 'Descargar PDF (A4)'}
            </button>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex cursor-pointer items-center gap-2 rounded-md border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              <Printer className="h-4 w-4" /> Imprimir
            </button>
          </div>
          <p className="w-full text-xs text-slate-600">
            «Descargar PDF (A4)» guarda el archivo directamente en tu carpeta de Descargas. También
            puedes usar «Imprimir» o abrir el{' '}
            <a href={`/api/guias/${guia.id}/pdf`} download className="underline underline-offset-2">
              PDF sencillo
            </a>
            .
          </p>
        </div>
      </div>

      <article className="hoja mx-auto max-w-[210mm] px-4 py-6 sm:py-10 print:max-w-none print:px-0 print:py-0">
        {/* Portada */}
        <section className="pagina">
          <p className="cifra text-xs text-slate-500">Modular Learning · guía offline</p>
          <h1 className="mt-6 text-[2rem] leading-tight text-slate-950">{guia.materia}</h1>
          <p className="mt-2 text-sm text-slate-600">
            {guia.clases.length === 1 ? '1 clase' : `${guia.clases.length} clases`} · versión{' '}
            {NOMBRE_EXTENSION[guia.extension]}
            {creada && ` · ${formatoLargo.format(creada)}`}
          </p>

          <ol className="mt-8 space-y-2 border-t border-slate-200 pt-6">
            {guia.clases.map((c, i) => (
              <li key={c.tema} className="grid grid-cols-[1.5rem_minmax(0,1fr)_auto] gap-2 text-sm">
                <span className="cifra text-slate-500">{i + 1}</span>
                <span className="text-slate-900">{c.tema}</span>
                <span className="cifra text-xs text-slate-500">{fechaCorta(c.fecha)}</span>
              </li>
            ))}
          </ol>

          <div className="mt-10 space-y-2 text-sm text-slate-700">
            <p className="font-display italic text-slate-500">Cómo usarla</p>
            <ol className="list-decimal space-y-1 pl-5">
              <li>Lee cada clase en orden y responde su autoevaluación sin mirar las respuestas.</li>
              <li>Apunta en el teléfono lo que no te quede claro.</li>
              <li>Comprueba tus respuestas al final del documento.</li>
              <li>Al volver, abre Modular Learning y confirma qué clases entendiste.</li>
            </ol>
          </div>
        </section>

        {guia.clases.map((c, i) => (
          <section key={c.tema} className="pagina salto">
            <p className="cifra text-xs text-slate-500">
              Clase {i + 1} de {guia.clases.length}
              {fechaCorta(c.fecha) && ` · ${fechaCorta(c.fecha)}`}
            </p>
            <h1 className="mt-2 mb-6 text-2xl leading-tight text-slate-950">{c.tema}</h1>
            <Markdown>{c.contenido}</Markdown>
          </section>
        ))}

        {conRespuestas && (
          <section className="pagina salto">
            <h1 className="mb-6 text-2xl text-slate-950">Respuestas</h1>
            <div className="space-y-8">
              {guia.clases.map(
                (c, i) =>
                  c.respuestas && (
                    <div key={c.tema}>
                      <h2 className="mb-2 text-lg text-slate-950">
                        {i + 1}. {c.tema}
                      </h2>
                      <Markdown>{c.respuestas}</Markdown>
                    </div>
                  )
              )}
            </div>
          </section>
        )}
      </article>
    </div>
  )
}
