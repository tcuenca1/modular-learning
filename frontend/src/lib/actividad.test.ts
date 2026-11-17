import { describe, expect, it } from 'vitest'
import { diaLegible, esAlerta, etiquetaEvento, origenesDistintos, totalAcciones } from './actividad'

describe('actividad', () => {
  it('traduce los tipos de evento y deja pasar los desconocidos', () => {
    expect(etiquetaEvento('acceso')).toBe('Inició sesión')
    expect(etiquetaEvento('acceso_fallido')).toBe('Intento fallido')
    expect(etiquetaEvento('otro')).toBe('otro')
  })

  it('marca como alerta los intentos fallidos y bloqueados', () => {
    expect(esAlerta('acceso_fallido')).toBe(true)
    expect(esAlerta('acceso_bloqueado')).toBe(true)
    expect(esAlerta('acceso')).toBe(false)
  })

  it('suma las acciones de una cuenta', () => {
    expect(totalAcciones({ 'Guías creadas': 2, 'Consultas de IA': 14 })).toBe(16)
    expect(totalAcciones({})).toBe(0)
  })

  it('cuenta los orígenes distintos solo en accesos correctos', () => {
    const eventos = [
      { tipo: 'acceso', origen: '1.1.1.1' },
      { tipo: 'acceso', origen: '1.1.1.1' },
      { tipo: 'acceso', origen: '2.2.2.2' },
      { tipo: 'acceso_fallido', origen: '3.3.3.3' },
    ]
    expect(origenesDistintos(eventos)).toBe(2)
  })

  it('el día de hoy se llama «Hoy»', () => {
    expect(diaLegible('2026-11-17', '2026-11-17')).toBe('Hoy')
    expect(diaLegible('2026-11-16', '2026-11-17')).toMatch(/^Lunes.*16 de noviembre/)
  })
})
