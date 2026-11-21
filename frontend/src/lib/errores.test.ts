import { describe, expect, it } from 'vitest'
import { ErrorAPI, explicarError, mensajeParaAviso } from './errores'

describe('explicarError', () => {
  it.each([
    [0, 'sin_conexion', ['reintentar']],
    [401, 'sesion', ['entrar']],
    [403, 'permiso', ['inicio']],
    [404, 'no_encontrado', ['inicio']],
    [409, 'conflicto', []],
    [413, 'muy_grande', []],
    [422, 'datos', []],
    [400, 'datos', []],
    [429, 'demasiados_intentos', ['reintentar']],
    [503, 'ia_no_disponible', ['reintentar']],
    [502, 'servidor_lento', ['reintentar']],
    [504, 'servidor_lento', ['reintentar']],
    [500, 'servidor', ['reintentar', 'inicio']],
  ])('código %i → %s', (estado, tipo, acciones) => {
    const e = explicarError(new ErrorAPI(estado))
    expect(e.tipo).toBe(tipo)
    expect(e.acciones).toEqual(acciones)
    expect(e.titulo.length).toBeGreaterThan(5)
    expect(e.explicacion.length).toBeGreaterThan(10)
  })

  it('distingue la cuota de IA agotada de los intentos de acceso', () => {
    expect(explicarError(new ErrorAPI(429, 'Has usado las 100 consultas de IA de hoy.')).tipo).toBe('cuota_ia')
    const intentos = explicarError(new ErrorAPI(429, 'Demasiados intentos. Espera 30 s.', 30))
    expect(intentos.tipo).toBe('demasiados_intentos')
    expect(intentos.explicacion).toContain('30 s')
    expect(explicarError(new ErrorAPI(429, '', 120)).explicacion).toContain('2 min')
  })

  it('conserva el motivo concreto del servidor y descarta los genéricos', () => {
    expect(explicarError(new ErrorAPI(404, 'Guía g1 no encontrada.')).detalle).toBe('Guía g1 no encontrada.')
    expect(explicarError(new ErrorAPI(500, 'Ocurrió un error interno. Revisa el registro.')).detalle).toBeUndefined()
    expect(explicarError(new ErrorAPI(422, 'nombre: demasiado largo')).explicacion).toBe('nombre: demasiado largo')
  })

  it('un error que no viene de la API es un fallo de la interfaz', () => {
    expect(explicarError(new TypeError('x is undefined')).tipo).toBe('interfaz')
    expect(explicarError('cualquier cosa').tipo).toBe('interfaz')
  })
})

describe('mensajeParaAviso (lo que muestran los avisos)', () => {
  it('usa el motivo del servidor cuando es concreto', () => {
    expect(new ErrorAPI(400, '«Vacía» aún no tiene clases completadas.').message).toBe(
      '«Vacía» aún no tiene clases completadas.'
    )
  })

  it('cambia los mensajes genéricos por una explicación', () => {
    expect(mensajeParaAviso(500, 'Ocurrió un error interno. Revisa el registro del servidor.')).toMatch(
      /^Algo falló en el servidor\./
    )
    expect(mensajeParaAviso(502, '')).toMatch(/^El servidor tardó demasiado\./)
    expect(new ErrorAPI(0, 'Failed to fetch').message).toMatch(/^No hay conexión con el servidor\./)
  })
})
