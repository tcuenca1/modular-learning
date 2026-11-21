import { useEffect, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { FileWarning } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { AvisoDatos } from '@/api/types'
import { Button } from '@/components/ui/button'
import { formatoCorto } from '@/lib/asignaturas'

function fechaAviso(iso: string): string {
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? '' : formatoCorto.format(d)
}

/**
 * Avisa de documentos de datos que no se pudieron leer (JSON dañado). La app siguió como si
 * estuvieran vacíos y guardó una copia de cada uno: aquí se dice qué pasó y qué hacer. Se
 * consulta al cambiar de página y desaparece al pulsar «Entendido».
 */
export function AvisoDatosDanados() {
  const { pathname } = useLocation()
  const [avisos, setAvisos] = useState<AvisoDatos[]>([])
  const [enviando, setEnviando] = useState(false)

  useEffect(() => {
    let activo = true
    api
      .getAvisosDatos()
      .then((r) => activo && setAvisos(r.avisos))
      .catch(() => undefined) // es un aviso secundario: si falla, no se molesta al usuario
    return () => {
      activo = false
    }
  }, [pathname])

  if (avisos.length === 0) return null

  const entendido = async () => {
    try {
      setEnviando(true)
      const r = await api.marcarAvisosDatosVistos(avisos.map((a) => a.respaldo))
      setAvisos(r.avisos)
    } catch (err) {
      toast.error('No pude guardar que lo viste', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setEnviando(false)
    }
  }

  const uno = avisos.length === 1
  return (
    <section
      role="status"
      aria-labelledby="aviso-datos-titulo"
      className="mb-6 rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950 dark:border-amber-900 dark:bg-amber-950/30 dark:text-amber-100"
    >
      <div className="flex items-start gap-3">
        <FileWarning className="mt-0.5 h-5 w-5 shrink-0 text-amber-600 dark:text-amber-400" aria-hidden="true" />
        <div className="min-w-0 flex-1 space-y-2">
          <h2 id="aviso-datos-titulo" className="font-semibold">
            {uno ? 'Un archivo de tus datos estaba dañado' : `${avisos.length} archivos de tus datos estaban dañados`}
          </h2>
          <ul className="texto-partible list-disc space-y-0.5 pl-5">
            {avisos.map((a) => (
              <li key={a.respaldo}>
                {a.nombre}
                {fechaAviso(a.fecha) && (
                  <span className="text-amber-800 dark:text-amber-300"> · {fechaAviso(a.fecha)}</span>
                )}
              </li>
            ))}
          </ul>
          <p className="text-amber-900 dark:text-amber-200">
            No {uno ? 'se pudo' : 'se pudieron'} leer y la aplicación siguió como si {uno ? 'estuviera vacío' : 'estuvieran vacíos'}.
            No se ha perdido: se guardó una copia en la carpeta <code>respaldos/</code> de tus datos.
            Si notas que falta información ahí, pide a quien administra el servidor que la restaure.
          </p>
          <Button onClick={entendido} disabled={enviando} variant="outline" className="h-11">
            Entendido
          </Button>
        </div>
      </div>
    </section>
  )
}
