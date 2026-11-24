import { createContext, useContext } from 'react'
import type { Guia } from '@/api/types'
import type { ArchivoEnCola } from '@/lib/material'

export type EstadoClaseGuia = 'espera' | 'generando' | 'lista' | 'error'

export interface ProgresoSubidaMaterial {
  actual: number
  total: number
  nombre: string
  materia: string
}

export interface ContextoTareasSegundoPlano {
  // Cola global de subida múltiple de material
  colaSubida: ArchivoEnCola[]
  uploadTipo: string
  setUploadTipo: (tipo: string) => void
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
}

export const TareasSegundoPlanoContext = createContext<ContextoTareasSegundoPlano | null>(null)

export function useTareasSegundoPlano(): ContextoTareasSegundoPlano | null {
  return useContext(TareasSegundoPlanoContext)
}
