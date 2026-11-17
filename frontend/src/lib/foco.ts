/** Mantener el foco del teclado dentro de un panel (menú móvil, diálogos). */

const ENFOCABLES = [
  'a[href]',
  'button:not([disabled])',
  'input:not([disabled]):not([type="hidden"])',
  'select:not([disabled])',
  'textarea:not([disabled])',
  '[tabindex]:not([tabindex="-1"])',
].join(',')

/**
 * Índice del elemento al que debe saltar el foco al pulsar Tab, o null si el navegador puede
 * moverlo solo. `actual` es la posición del elemento enfocado en la lista (-1 si está fuera
 * del panel). Del último se vuelve al primero y, con Mayús, del primero al último.
 */
export function destinoTab(total: number, actual: number, atras: boolean): number | null {
  if (total === 0) return null
  if (atras) return actual <= 0 ? total - 1 : null
  return actual === -1 || actual === total - 1 ? 0 : null
}

/** Elementos del panel que reciben foco con Tab, en orden del documento. */
export function enfocables(panel: HTMLElement): HTMLElement[] {
  return Array.from(panel.querySelectorAll<HTMLElement>(ENFOCABLES)).filter(
    (e) => !e.hidden && e.getAttribute('aria-hidden') !== 'true'
  )
}

/**
 * Con Tab no deja que el foco salga del panel hacia la página que queda detrás.
 * Retorna true si movió el foco.
 */
export function atraparTab(evento: KeyboardEvent, panel: HTMLElement): boolean {
  if (evento.key !== 'Tab') return false
  const lista = enfocables(panel)
  const actual = lista.indexOf(document.activeElement as HTMLElement)
  const destino = destinoTab(lista.length, actual, evento.shiftKey)
  if (destino === null) return false
  evento.preventDefault()
  lista[destino].focus()
  return true
}
