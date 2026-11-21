/**
 * Errores de la API explicados para el estudiante: cada código HTTP común tiene su título, su
 * explicación y la acción que tiene sentido. Lo usan los avisos (vía `ErrorAPI.message`) y la
 * pantalla de error (`PantallaError`).
 */

/** Error de una llamada a la API con su código (0 = no se pudo contactar con el servidor). */
export class ErrorAPI extends Error {
  readonly estado: number
  /** Lo que dijo el servidor (`detail`), si dijo algo */
  readonly detalle: string
  /** Segundos que pide esperar (`Retry-After`), si los pide */
  readonly esperaSegundos: number | null

  constructor(estado: number, detalle = '', esperaSegundos: number | null = null) {
    super(mensajeParaAviso(estado, detalle))
    this.name = 'ErrorAPI'
    this.estado = estado
    this.detalle = detalle
    this.esperaSegundos = esperaSegundos
  }
}

export type AccionError = 'reintentar' | 'entrar' | 'inicio' | 'ajustes'
export type TipoError =
  | 'sin_conexion'
  | 'datos'
  | 'sesion'
  | 'permiso'
  | 'no_encontrado'
  | 'conflicto'
  | 'muy_grande'
  | 'cuota_ia'
  | 'demasiados_intentos'
  | 'ia_no_disponible'
  | 'servidor_lento'
  | 'servidor'
  | 'interfaz'

export interface ErrorExplicado {
  tipo: TipoError
  titulo: string
  explicacion: string
  /** El motivo concreto que dio el servidor, si aporta algo más que el título */
  detalle?: string
  acciones: AccionError[]
}

// Mensajes que el servidor da cuando no hay nada más concreto que decir
const DETALLES_GENERICOS = [/error interno/i, /^error \d{3}/i, /failed to fetch/i, /networkerror/i, /load failed/i]

function esGenerico(detalle: string): boolean {
  return !detalle.trim() || DETALLES_GENERICOS.some((p) => p.test(detalle))
}

function esperaLegible(segundos: number | null): string {
  if (!segundos || segundos <= 0) return 'un momento'
  if (segundos < 60) return `${segundos} s`
  return `${Math.ceil(segundos / 60)} min`
}

/** Título, explicación y acciones para un error de la API (o de la propia interfaz). */
export function explicarError(error: unknown): ErrorExplicado {
  if (error instanceof ErrorAPI) {
    return explicarEstado(error.estado, error.detalle, error.esperaSegundos)
  }
  return {
    tipo: 'interfaz',
    titulo: 'Algo se rompió en esta pantalla',
    explicacion:
      'Es un fallo de la aplicación, no de tus datos. Recarga la página; si vuelve a pasar, ' +
      'avisa a quien administra el servidor y cuéntale qué estabas haciendo.',
    acciones: ['reintentar', 'inicio'],
  }
}

function explicarEstado(
  estado: number,
  detalle: string,
  esperaSegundos: number | null
): ErrorExplicado {
  const concreto = esGenerico(detalle) ? undefined : detalle
  switch (true) {
    case estado === 0:
      return {
        tipo: 'sin_conexion',
        titulo: 'No hay conexión con el servidor',
        explicacion:
          'Comprueba tu conexión a internet. Si el servidor estaba dormido (pasa tras un rato sin ' +
          'uso), tarda alrededor de un minuto en despertar: espera y vuelve a intentarlo.',
        acciones: ['reintentar'],
      }
    case estado === 401:
      return {
        tipo: 'sesion',
        titulo: 'Tu sesión terminó',
        explicacion:
          'Por seguridad, la sesión se cierra tras un tiempo o al salir desde otro dispositivo. ' +
          'Vuelve a entrar y sigue donde ibas.',
        acciones: ['entrar'],
      }
    case estado === 403:
      return {
        tipo: 'permiso',
        titulo: 'No tienes permiso para esto',
        explicacion: 'Esta acción es solo para quien administra el servidor.',
        detalle: concreto,
        acciones: ['inicio'],
      }
    case estado === 404:
      return {
        tipo: 'no_encontrado',
        titulo: 'No encuentro lo que buscas',
        explicacion:
          'Puede que se haya borrado, cambiado de nombre o que el enlace esté incompleto.',
        detalle: concreto,
        acciones: ['inicio'],
      }
    case estado === 409:
      return {
        tipo: 'conflicto',
        titulo: 'Eso ya existe',
        explicacion: 'Hay otro elemento con el mismo nombre. Elige uno distinto.',
        detalle: concreto,
        acciones: [],
      }
    case estado === 413:
      return {
        tipo: 'muy_grande',
        titulo: 'El archivo es demasiado grande',
        explicacion: 'Prueba con un archivo más pequeño o divídelo en partes.',
        detalle: concreto,
        acciones: [],
      }
    case estado === 429 && /\bIA\b|cuota|consultas/i.test(detalle):
      return {
        tipo: 'cuota_ia',
        titulo: 'Ya usaste las consultas de IA de hoy',
        explicacion:
          'Cada cuenta tiene un tope diario de consultas a la IA. Mientras tanto puedes repasar ' +
          'lo que ya tienes, ver tus clases y tus guías.',
        detalle: concreto,
        acciones: ['inicio'],
      }
    case estado === 429:
      return {
        tipo: 'demasiados_intentos',
        titulo: 'Demasiados intentos seguidos',
        explicacion: `Espera ${esperaLegible(esperaSegundos)} y vuelve a intentarlo.`,
        acciones: ['reintentar'],
      }
    case estado === 503:
      return {
        tipo: 'ia_no_disponible',
        titulo: 'La IA no responde ahora',
        explicacion:
          'El servicio de IA está saturado o no está configurado. Espera unos segundos y ' +
          'vuelve a intentarlo; lo que no usa IA sigue funcionando.',
        detalle: concreto,
        acciones: ['reintentar'],
      }
    case estado === 502 || estado === 504:
      return {
        tipo: 'servidor_lento',
        titulo: 'El servidor tardó demasiado',
        explicacion: 'Puede estar arrancando o muy ocupado. Vuelve a intentarlo en un momento.',
        acciones: ['reintentar'],
      }
    case estado >= 500:
      return {
        tipo: 'servidor',
        titulo: 'Algo falló en el servidor',
        explicacion:
          'No es culpa tuya ni se ha perdido nada de lo guardado. Vuelve a intentarlo; si se ' +
          'repite, avisa a quien administra el servidor.',
        acciones: ['reintentar', 'inicio'],
      }
    default:
      // 400, 422 y otros 4xx: el servidor suele decir exactamente qué revisar
      return {
        tipo: 'datos',
        titulo: estado === 422 ? 'Revisa los datos' : 'No se pudo hacer',
        explicacion: concreto ?? 'Revisa lo que escribiste o elegiste y vuelve a intentarlo.',
        acciones: [],
      }
  }
}

/**
 * Texto para los avisos (`toast`): el motivo concreto del servidor si lo hay, y si no, la
 * explicación amable del código. Así los avisos existentes mejoran sin cambiar su código.
 */
export function mensajeParaAviso(estado: number, detalle: string): string {
  if (!esGenerico(detalle) && estado !== 0) return detalle
  const e = explicarEstado(estado, detalle, null)
  return `${e.titulo}. ${e.explicacion}`
}
