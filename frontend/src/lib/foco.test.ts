import { describe, expect, it } from 'vitest'
import { destinoTab } from './foco'

describe('destinoTab (el foco no sale del menú)', () => {
  it('del último elemento vuelve al primero', () => {
    expect(destinoTab(4, 3, false)).toBe(0)
  })

  it('con Mayús, del primero salta al último', () => {
    expect(destinoTab(4, 0, true)).toBe(3)
  })

  it('en medio deja que el navegador mueva el foco', () => {
    expect(destinoTab(4, 1, false)).toBeNull()
    expect(destinoTab(4, 2, true)).toBeNull()
  })

  it('si el foco está fuera del panel lo trae de vuelta', () => {
    expect(destinoTab(4, -1, false)).toBe(0)
    expect(destinoTab(4, -1, true)).toBe(3)
  })

  it('sin elementos enfocables no hace nada', () => {
    expect(destinoTab(0, -1, false)).toBeNull()
  })
})
