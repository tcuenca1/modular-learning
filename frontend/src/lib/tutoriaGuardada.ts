/**
 * Tutoría en curso guardada en el navegador: permite cambiar de pantalla o recargar la página
 * sin perder la ruta, las explicaciones ya generadas ni las dudas resueltas.
 *
 * Vive en `sessionStorage` (por pestaña; se borra al cerrarla) y va ligada a la cuenta que la
 * creó, para que otra persona en el mismo equipo no la vea.
 */
import type { SesionTutoriaResponse } from '@/api/types'

export const CLAVE_TUTORIA = 'ml.tutoria.en_curso'

export interface DudaGuardada {
  duda: string
  respuesta: string
}

export interface TutoriaGuardada {
  /** id de la cuenta, o '' en modo local sin login */
  cuenta: string
  sesion: SesionTutoriaResponse
  pasoActual: number
  /** Solo las explicaciones de pasos terminados: una a medias se vuelve a generar */
  explicaciones: Record<number, string>
  pasosCompletados: number[]
  dudasPorPaso: Record<number, DudaGuardada[]>
}

type Almacen = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>

function almacen(): Almacen | null {
  try {
    return window.sessionStorage
  } catch {
    return null // almacenamiento bloqueado: la tutoría sigue funcionando, solo no se conserva
  }
}

/** Deja solo las explicaciones de los pasos que terminaron de generarse. */
export function soloTerminadas(
  explicaciones: Record<number, string>,
  completados: Iterable<number>
): Record<number, string> {
  const resultado: Record<number, string> = {}
  for (const paso of completados) {
    if (explicaciones[paso]) resultado[paso] = explicaciones[paso]
  }
  return resultado
}

export function guardarTutoria(datos: TutoriaGuardada, donde: Almacen | null = almacen()): void {
  try {
    donde?.setItem(CLAVE_TUTORIA, JSON.stringify(datos))
  } catch {
    // cuota llena o almacenamiento bloqueado: no es motivo para interrumpir la clase
  }
}

export function borrarTutoria(donde: Almacen | null = almacen()): void {
  try {
    donde?.removeItem(CLAVE_TUTORIA)
  } catch {
    // nada que hacer
  }
}

/** La tutoría guardada de `cuenta`, o null si no hay, es de otra cuenta o está dañada. */
export function leerTutoria(cuenta: string, donde: Almacen | null = almacen()): TutoriaGuardada | null {
  try {
    const texto = donde?.getItem(CLAVE_TUTORIA)
    if (!texto) return null
    const datos = JSON.parse(texto) as Partial<TutoriaGuardada>
    const sesion = datos.sesion
    if (
      datos.cuenta !== cuenta ||
      !sesion ||
      typeof sesion.sesion_id !== 'string' ||
      !Array.isArray(sesion.pasos) ||
      sesion.pasos.length === 0
    ) {
      return null
    }
    const ultimo = sesion.pasos.length - 1
    const paso = Number.isInteger(datos.pasoActual) ? (datos.pasoActual as number) : 0
    return {
      cuenta,
      sesion,
      pasoActual: Math.min(Math.max(paso, 0), ultimo),
      explicaciones: datos.explicaciones ?? {},
      pasosCompletados: Array.isArray(datos.pasosCompletados) ? datos.pasosCompletados : [],
      dudasPorPaso: datos.dudasPorPaso ?? {},
    }
  } catch {
    return null
  }
}
