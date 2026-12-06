/** Etiquetas y formatos de la vista de material (tipo y parcial de un proyecto, fechas). */
import { Code, Cpu, Database, FileText, FolderGit2, Network, ShieldCheck } from 'lucide-react'

export function formatTipoProyecto(tipo: string) {
  switch (tipo) {
    case 'software':
      return {
        label: 'Software / Código',
        badgeClass: 'bg-sky-50 text-sky-700 border-sky-200 dark:bg-sky-950/40 dark:text-sky-300 dark:border-sky-800',
        icon: <Code className="h-3.5 w-3.5 text-sky-500" />,
      }
    case 'iot':
      return {
        label: 'IoT / Node-RED',
        badgeClass: 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-800',
        icon: <Cpu className="h-3.5 w-3.5 text-emerald-500" />,
      }
    case 'redes':
      return {
        label: 'Redes / Cisco',
        badgeClass: 'bg-cyan-50 text-cyan-700 border-cyan-200 dark:bg-cyan-950/40 dark:text-cyan-300 dark:border-cyan-800',
        icon: <Network className="h-3.5 w-3.5 text-cyan-500" />,
      }
    case 'datos':
      return {
        label: 'Datos / SQL',
        badgeClass: 'bg-violet-50 text-violet-700 border-violet-200 dark:bg-violet-950/40 dark:text-violet-300 dark:border-violet-800',
        icon: <Database className="h-3.5 w-3.5 text-violet-500" />,
      }
    case 'documental_auditoria':
      return {
        label: 'Documental',
        badgeClass: 'bg-indigo-50 text-indigo-700 border-indigo-200 dark:bg-indigo-950/40 dark:text-indigo-300 dark:border-indigo-800',
        icon: <ShieldCheck className="h-3.5 w-3.5 text-indigo-500" />,
      }
    case 'documento_rector':
      return {
        label: 'Doc. Rector',
        badgeClass: 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/40 dark:text-amber-300 dark:border-amber-800',
        icon: <FileText className="h-3.5 w-3.5 text-amber-500" />,
      }
    default:
      return {
        label: tipo,
        badgeClass: 'bg-slate-50 text-slate-700 border-slate-200 dark:bg-slate-900 dark:text-slate-300',
        icon: <FolderGit2 className="h-3.5 w-3.5 text-slate-500" />,
      }
  }
}

export function formatParcial(parcial: string) {
  switch (parcial) {
    case 'primer_parcial':
      return '1er Parcial'
    case 'segundo_parcial':
      return '2do Parcial'
    case 'general':
    default:
      return 'General'
  }
}

export function formatearFecha(iso: string) {
  try {
    const d = new Date(iso)
    if (isNaN(d.getTime())) return iso
    return d.toLocaleString('es-EC', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return iso
  }
}
