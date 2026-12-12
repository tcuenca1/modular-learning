export interface AtajoTeclado {
  teclas: string
  descripcion: string
  contexto?: string
}

export const ATAJOS_TECLADO: readonly AtajoTeclado[] = [
  { teclas: '?', descripcion: 'Abrir o cerrar el panel de Ayuda y atajos' },
  { teclas: 'Esc', descripcion: 'Cerrar el diálogo, visor o panel abierto' },
  { teclas: 'Alt + 1', descripcion: 'Ir a Hoy' },
  { teclas: 'Alt + 2', descripcion: 'Ir a Estudiar (Tutoría, Repaso, Guía)' },
  { teclas: 'Alt + 3', descripcion: 'Ir a Calendario' },
  { teclas: 'Alt + 4', descripcion: 'Ir a Asignaturas' },
  { teclas: 'Alt + 5', descripcion: 'Ir a Ajustes' },
  { teclas: 'Ctrl + Enter', descripcion: 'Enviar duda al tutor', contexto: 'Tutoría' },
]

export type AccionAtajoGlobal =
  | { tipo: 'ayuda' }
  | { tipo: 'navegar'; ruta: string }

const RUTAS_ALT: Record<string, string> = {
  '1': '/',
  '2': '/estudiar',
  '3': '/calendario',
  '4': '/asignaturas',
  '5': '/ajustes',
}

export type ObjetivoEvento =
  | EventTarget
  | { tagName?: string; isContentEditable?: boolean }
  | null

/** Devuelve true si el foco actual está en un campo donde el usuario escribe texto. */
export function esElementoEditable(target: ObjetivoEvento): boolean {
  if (!target || typeof target !== 'object') return false
  const el = target as { tagName?: string; isContentEditable?: boolean }
  if (el.isContentEditable) return true
  const tag = (el.tagName || '').toUpperCase()
  return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT'
}

export interface EventoTecladoMinimo {
  key: string
  altKey: boolean
  ctrlKey: boolean
  metaKey: boolean
  target: ObjetivoEvento
}

/** Traduce un evento de teclado en una acción global si corresponde (ignorando campos editables). */
export function resolverAtajoGlobal(evento: EventoTecladoMinimo): AccionAtajoGlobal | null {
  if (esElementoEditable(evento.target)) return null

  if (!evento.ctrlKey && !evento.metaKey && !evento.altKey && evento.key === '?') {
    return { tipo: 'ayuda' }
  }

  if (evento.altKey && !evento.ctrlKey && !evento.metaKey) {
    const ruta = RUTAS_ALT[evento.key]
    if (ruta) return { tipo: 'navegar', ruta }
  }

  return null
}
