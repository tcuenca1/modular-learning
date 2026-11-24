import type { IngestarResponse } from '@/api/types'

export const EXTENSIONES_MATERIAL = ['.pdf', '.docx', '.pptx', '.txt', '.md'] as const

export type EstadoArchivoCola = 'pendiente' | 'procesando' | 'ok' | 'error'

export interface ArchivoEnCola {
  id: string
  file: File
  estado: EstadoArchivoCola
  materia?: string
  resultado?: IngestarResponse
  error?: string
  duplicado?: boolean
}

export function esExtensionSoportada(nombre: string): boolean {
  const punto = nombre.lastIndexOf('.')
  if (punto < 0) return false
  const ext = nombre.slice(punto).toLowerCase()
  return (EXTENSIONES_MATERIAL as readonly string[]).includes(ext)
}

export function idArchivo(file: File): string {
  return `${file.name}::${file.size}::${file.lastModified}`
}

export function agregarArchivosACola(
  colaActual: ArchivoEnCola[],
  nuevos: Iterable<File>
): { cola: ArchivoEnCola[]; rechazados: string[]; duplicados: number } {
  const existentes = new Set(colaActual.map((item) => item.id))
  const agregados: ArchivoEnCola[] = []
  const rechazados: string[] = []
  let duplicados = 0

  for (const file of nuevos) {
    if (!esExtensionSoportada(file.name)) {
      rechazados.push(file.name)
      continue
    }
    const id = idArchivo(file)
    if (existentes.has(id)) {
      duplicados++
      continue
    }
    existentes.add(id)
    agregados.push({ id, file, estado: 'pendiente' })
  }

  return {
    cola: [...colaActual, ...agregados],
    rechazados,
    duplicados,
  }
}

export function quitarArchivoDeCola(cola: ArchivoEnCola[], id: string): ArchivoEnCola[] {
  return cola.filter((item) => item.id !== id)
}

export function formatearTamano(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return '0 B'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export function resumenCola(cola: ArchivoEnCola[]): {
  total: number
  pendientes: number
  procesando: number
  exitosos: number
  fallidos: number
} {
  let pendientes = 0
  let procesando = 0
  let exitosos = 0
  let fallidos = 0
  for (const item of cola) {
    if (item.estado === 'pendiente') pendientes++
    else if (item.estado === 'procesando') procesando++
    else if (item.estado === 'ok') exitosos++
    else if (item.estado === 'error') fallidos++
  }
  return { total: cola.length, pendientes, procesando, exitosos, fallidos }
}
