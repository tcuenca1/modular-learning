/** Rutas de la pantalla de acceso: a dónde se manda a quien no tiene sesión y a dónde vuelve. */

export const RUTA_ACCESO = '/entrar'

/** True si `ruta` es una ruta interna de la aplicación (nunca otro sitio web). */
function esInterna(ruta: string): boolean {
  return ruta.startsWith('/') && !ruta.startsWith('//') && !ruta.includes('\\')
}

/** Ruta de acceso que recuerda la página que se quería abrir (`pathname` + `search`). */
export function rutaDeAcceso(pathname: string, search = ''): string {
  const origen = `${pathname}${search}`
  if (!esInterna(origen) || pathname === '/' || pathname === RUTA_ACCESO) return RUTA_ACCESO
  return `${RUTA_ACCESO}?volver=${encodeURIComponent(origen)}`
}

/** A dónde ir tras iniciar sesión: la página recordada si es interna; si no, la portada. */
export function destinoTrasEntrar(volver: string | null): string {
  if (!volver || !esInterna(volver) || volver.startsWith(RUTA_ACCESO)) return '/'
  return volver
}
