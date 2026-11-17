/** Validaciones puras del acceso con cuentas. Devuelven un mensaje en español o null si es válido. */

export const LONGITUD_MINIMA_CONTRASENA = 10

const PATRON_CORREO = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export function validarCorreo(correo: string): string | null {
  const limpio = correo.trim()
  if (!limpio) return 'Escribe tu correo.'
  if (!PATRON_CORREO.test(limpio)) return 'Escribe un correo válido, por ejemplo nombre@dominio.com.'
  return null
}

export function validarContrasenaNueva(contrasena: string): string | null {
  if (!contrasena) return 'Escribe la nueva contraseña.'
  if (contrasena.length < LONGITUD_MINIMA_CONTRASENA) {
    return `La contraseña debe tener al menos ${LONGITUD_MINIMA_CONTRASENA} caracteres.`
  }
  return null
}

export function validarCoincidencia(nueva: string, confirmacion: string): string | null {
  if (nueva !== confirmacion) return 'Las contraseñas no coinciden.'
  return null
}

/**
 * Primer error del formulario de acceso, o null si se puede enviar.
 * El usuario puede no ser un correo (p. ej. el administrador), así que solo exige que no esté vacío.
 */
export function validarLogin(usuario: string, contrasena: string): string | null {
  if (!usuario.trim()) return 'Escribe tu correo o usuario.'
  return contrasena ? null : 'Escribe tu contraseña.'
}

/** Primer error del formulario de cambio de contraseña, o null si se puede enviar. */
export function validarCambioContrasena(
  actual: string,
  nueva: string,
  confirmacion: string
): string | null {
  if (!actual) return 'Escribe tu contraseña actual.'
  return (
    validarContrasenaNueva(nueva) ??
    validarCoincidencia(nueva, confirmacion) ??
    (nueva === actual ? 'La nueva contraseña debe ser distinta de la actual.' : null)
  )
}

/** Primer error del formulario de registro propio, o null si se puede enviar. */
export function validarRegistro(
  nombre: string,
  correo: string,
  contrasena: string,
  confirmacion: string,
  codigo: string | null
): string | null {
  if (!nombre.trim()) return 'Escribe tu nombre.'
  const error =
    validarCorreo(correo) ??
    (contrasena ? validarContrasenaNueva(contrasena) : 'Escribe una contraseña.') ??
    validarCoincidencia(contrasena, confirmacion)
  if (error) return error
  return codigo !== null && !codigo.trim() ? 'Escribe el código de invitación.' : null
}

/** Primer error del formulario de alta de usuario, o null si se puede enviar. */
export function validarNuevoUsuario(correo: string, nombre: string, contrasena: string): string | null {
  if (!nombre.trim()) return 'Escribe el nombre.'
  return validarCorreo(correo) ?? validarContrasenaNueva(contrasena)
}
