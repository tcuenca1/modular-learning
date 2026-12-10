/**
 * Integración opcional con el puente nativo de la App Desktop (`window.pywebview.api`).
 * En navegador web normal todas las funciones degradan limpiamente sin hacer nada.
 */

export interface PuentePyWebView {
  elegir_carpeta: (titulo?: string) => Promise<string | null>
  abrir_externo: (url: string) => Promise<boolean>
  cerrar_app?: () => Promise<boolean>
  guardar_en_descargas?: (nombreSugerido: string, contenidoBase64: string) => Promise<string | null>
  abrir_archivo?: (ruta: string) => Promise<boolean>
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

export async function abrirArchivoLocal(ruta: string): Promise<boolean> {
  const api = typeof window !== 'undefined' ? window.pywebview?.api : undefined
  if (!api || typeof api.abrir_archivo !== 'function') {
    return false
  }
  try {
    return Boolean(await api.abrir_archivo(ruta))
  } catch {
    return false
  }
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

async function blobABase64(blob: Blob): Promise<string> {
  const buffer = await blob.arrayBuffer()
  const bytes = new Uint8Array(buffer)
  const trozos: string[] = []
  const tamano = 0x8000
  for (let i = 0; i < bytes.length; i += tamano) {
    trozos.push(String.fromCharCode(...bytes.subarray(i, i + tamano)))
  }
  return btoa(trozos.join(''))
}

/**
 * Descarga un archivo directamente a la carpeta de Descargas del usuario:
 * - En Desktop usa `guardar_en_descargas` de pywebview para escribir el archivo real en disco.
 * - En Web dispara la descarga directa estándar del navegador.
 */
export async function descargarArchivo(
  nombre: string,
  datos: Blob | string,
  tipoMime = 'application/octet-stream'
): Promise<{ guardado: boolean; ruta?: string }> {
  const blob = typeof datos === 'string' ? new Blob([datos], { type: tipoMime }) : datos
  const api = typeof window !== 'undefined' ? window.pywebview?.api : undefined
  if (api && typeof api.guardar_en_descargas === 'function') {
    const base64 = await blobABase64(blob)
    const ruta = await api.guardar_en_descargas(nombre, base64)
    return ruta ? { guardado: true, ruta } : { guardado: false }
  }

  const url = URL.createObjectURL(blob)
  const enlace = document.createElement('a')
  enlace.href = url
  enlace.download = nombre
  document.body.appendChild(enlace)
  enlace.click()
  enlace.remove()
  URL.revokeObjectURL(url)
  return { guardado: true }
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
