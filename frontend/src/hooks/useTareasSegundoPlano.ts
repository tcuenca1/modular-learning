import { createContext, useContext } from 'react'
import type {
  ClaseCronograma,
  ComprobacionPreguntaResponse,
  DetalleEvaluacion,
  Guia,
  PreguntaQuiz,
} from '@/api/types'
import type { ArchivoEnCola } from '@/lib/material'

export type TipoAlertaTarea = 'guia' | 'repaso' | 'silabo' | 'material'

export type EstadoClaseGuia = 'espera' | 'generando' | 'lista' | 'error'

export interface ProgresoSubidaMaterial {
  actual: number
  total: number
  nombre: string
  materia: string
}

export interface SilaboEnCurso {
  tipo: 'extraer' | 'generar'
  etiqueta: string
  materia?: string
}

export interface BorradorSilabo {
  clases: ClaseCronograma[]
  origen: 'silabo' | 'ia'
  materiaSugerida?: string
  materiaSolicitada?: string
}

export type ModoQuiz = 'nuevas' | 'vencidas'

export interface QuizGenerando {
  modo: ModoQuiz
  materia: string
  cantidad: number
}

export interface ResultadoQuiz {
  aciertos: number
  total: number
  porcentaje: number
  detalle: DetalleEvaluacion[]
}

export interface EstadoQuizActivo {
  quizId: string | null
  preguntas: PreguntaQuiz[]
  respuestasUsuario: Record<number, string>
  comprobadas: Record<number, ComprobacionPreguntaResponse>
  preguntaActual: number
  resultado: ResultadoQuiz | null
  errorMensaje: string | null
}

export interface ContextoTareasSegundoPlano {
  // Cola global de subida múltiple de material
  colaSubida: ArchivoEnCola[]
  uploadTipo: string
  setUploadTipo: (tipo: string) => void
  uploadAlcance: 'automatico' | 'toda_la_asignatura'
  setUploadAlcance: (alcance: 'automatico' | 'toda_la_asignatura') => void
  subiendoMaterial: boolean
  progresoSubida: ProgresoSubidaMaterial | null
  versionMaterial: number
  agregarArchivos: (lista: FileList | File[] | null) => void
  quitarArchivo: (id: string) => void
  limpiarCola: () => void
  detenerSubida: () => void
  subirCola: (materiaDestino: string, soloFallidos?: boolean) => Promise<void>
  forzarArchivo: (materiaDestino: string, id: string) => Promise<void>

  // Generación global de guías offline
  guiaEnCurso: Guia | null
  estadosGuia: EstadoClaseGuia[]
  generandoGuia: boolean
  versionGuias: number
  iniciarGuia: (g: Guia) => void
  reintentarGuia: () => void
  limpiarGuia: () => void

  // Lectura / generación de sílabos y cronogramas con IA
  silaboEnCurso: SilaboEnCurso | null
  borradorSilabo: BorradorSilabo | null
  extraerSilabo: (file: File, materia: string) => Promise<BorradorSilabo | null>
  generarCronogramaIA: (materia: string) => Promise<BorradorSilabo | null>
  actualizarBorradorSilabo: (
    updater: (prev: ClaseCronograma[]) => ClaseCronograma[]
  ) => void
  limpiarBorradorSilabo: () => void

  // Generación y estado de cuestionarios (Repaso)
  quizGenerando: QuizGenerando | null
  quizActivo: EstadoQuizActivo
  generarQuiz: (
    modo: ModoQuiz,
    opciones: { materia?: string; cantidad?: number }
  ) => Promise<void>
  actualizarQuizActivo: (
    updater: (prev: EstadoQuizActivo) => EstadoQuizActivo
  ) => void
  limpiarQuizActivo: () => void

  // Alertas de tareas terminadas aún no vistas por el usuario
  alertasListas: ReadonlySet<TipoAlertaTarea>
}

export const TareasSegundoPlanoContext = createContext<ContextoTareasSegundoPlano | null>(null)

export function useTareasSegundoPlano(): ContextoTareasSegundoPlano | null {
  return useContext(TareasSegundoPlanoContext)
}
