/**
 * Integración opcional con el puente nativo de la App Desktop (`window.pywebview.api`).
 * En navegador web normal todas las funciones degradan limpiamente sin hacer nada.
 */

export interface PuentePyWebView {
  elegir_carpeta: (titulo?: string) => Promise<string | null>
  abrir_externo: (url: string) => Promise<boolean>
  cerrar_app?: () => Promise<boolean>
}

declare global {
  interface Window {
    pywebview?: {
      api?: PuentePyWebView
    }
  }
}

export function esEscritorio(): boolean {
  return typeof window !== 'undefined' && Boolean(window.pywebview?.api)
}

export async function elegirCarpetaNativa(titulo?: string): Promise<string | null> {
  const api = typeof window !== 'undefined' ? window.pywebview?.api : undefined
  if (!api || typeof api.elegir_carpeta !== 'function') {
    return null
  }
  try {
    const ruta = await api.elegir_carpeta(titulo)
    return ruta && typeof ruta === 'string' ? ruta : null
  } catch {
    return null
  }
}

export function abrirEnlaceExterno(url: string): boolean {
  const api = typeof window !== 'undefined' ? window.pywebview?.api : undefined
  if (!api || typeof api.abrir_externo !== 'function') {
    return false
  }
  void api.abrir_externo(url)
  return true
}

export async function cerrarAppDesktop(): Promise<boolean> {
  const api = typeof window !== 'undefined' ? window.pywebview?.api : undefined
  if (!api || typeof api.cerrar_app !== 'function') {
    return false
  }
  try {
    return Boolean(await api.cerrar_app())
  } catch {
    return false
  }
}

/**
 * Intercepta clics en `<a target="_blank" href="http...">` dentro de pywebview para abrirlos
 * en el navegador predeterminado del sistema operativo.
 */
export function instalarInterceptorEnlacesExternos(): void {
  if (typeof document === 'undefined') return
  document.addEventListener('click', (ev) => {
    if (!esEscritorio()) return
    const objetivo = ev.target as HTMLElement | null
    const enlace = objetivo?.closest?.('a[target="_blank"]') as HTMLAnchorElement | null
    if (!enlace) return
    const href = enlace.getAttribute('href') || ''
    if (/^https?:\/\//i.test(href)) {
      ev.preventDefault()
      abrirEnlaceExterno(href)
    }
  })
}
