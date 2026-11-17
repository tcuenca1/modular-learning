/** Textos y cálculos del registro de actividad y de las sesiones abiertas. */

export const ETIQUETAS_EVENTO: Record<string, string> = {
  acceso: 'Inició sesión',
  acceso_fallido: 'Intento fallido',
  acceso_bloqueado: 'Bloqueado por intentos',
  registro: 'Creó su cuenta',
  salida: 'Cerró sesión',
  contrasena: 'Cambió su contraseña',
}

export function etiquetaEvento(tipo: string): string {
  return ETIQUETAS_EVENTO[tipo] ?? tipo
}

/** Eventos que conviene destacar (posibles intentos de entrar sin permiso). */
export function esAlerta(tipo: string): boolean {
  return tipo === 'acceso_fallido' || tipo === 'acceso_bloqueado'
}

/** «14:05» en la hora del equipo de quien mira, a partir de una fecha ISO. */
export function horaLocal(iso: string): string {
  const fecha = new Date(iso)
  if (Number.isNaN(fecha.getTime())) return ''
  return fecha.toLocaleTimeString('es', { hour: '2-digit', minute: '2-digit' })
}

/** «lunes 17 de noviembre» para la cabecera de un día (AAAA-MM-DD). */
export function diaLegible(dia: string, hoy: string): string {
  if (dia === hoy) return 'Hoy'
  const [a, m, d] = dia.split('-').map(Number)
  const fecha = new Date(a, (m || 1) - 1, d || 1)
  const texto = fecha.toLocaleDateString('es', { weekday: 'long', day: 'numeric', month: 'long' })
  return texto.charAt(0).toUpperCase() + texto.slice(1)
}

/** Suma de todas las acciones de un resumen ({accion: n}). */
export function totalAcciones(acciones: Record<string, number>): number {
  return Object.values(acciones).reduce((total, n) => total + (Number(n) || 0), 0)
}

/** Cuántas IP distintas aparecen en los accesos correctos: si es 1 con varias personas, el
 * servidor está viendo la IP del proxy y hay que revisar ML_PROXIES_CONFIABLES. */
export function origenesDistintos(eventos: { tipo: string; origen: string }[]): number {
  return new Set(eventos.filter((e) => e.tipo === 'acceso' && e.origen).map((e) => e.origen)).size
}
