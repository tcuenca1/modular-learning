import { describe, expect, it } from 'vitest'
import { ATAJOS_TECLADO, esElementoEditable, resolverAtajoGlobal } from '@/lib/atajos'

describe('atajos de teclado', () => {
  it('abre ayuda con ? fuera de campos editables', () => {
    expect(
      resolverAtajoGlobal({
        key: '?',
        altKey: false,
        ctrlKey: false,
        metaKey: false,
        target: { tagName: 'BODY' },
      })
    ).toEqual({ tipo: 'ayuda' })
  })

  it('navega a las 5 vistas principales con Alt+1..5', () => {
    const casos: Array<[string, string]> = [
      ['1', '/'],
      ['2', '/estudiar'],
      ['3', '/calendario'],
      ['4', '/asignaturas'],
      ['5', '/ajustes'],
    ]
    for (const [tecla, ruta] of casos) {
      expect(
        resolverAtajoGlobal({
          key: tecla,
          altKey: true,
          ctrlKey: false,
          metaKey: false,
          target: { tagName: 'DIV' },
        })
      ).toEqual({ tipo: 'navegar', ruta })
    }
  })

  it('ignora atajos cuando el foco está en un input, textarea, select o contentEditable', () => {
    for (const target of [
      { tagName: 'INPUT' },
      { tagName: 'TEXTAREA' },
      { tagName: 'SELECT' },
      { tagName: 'DIV', isContentEditable: true },
    ]) {
      expect(esElementoEditable(target)).toBe(true)
      expect(
        resolverAtajoGlobal({
          key: '?',
          altKey: false,
          ctrlKey: false,
          metaKey: false,
          target,
        })
      ).toBeNull()
      expect(
        resolverAtajoGlobal({
          key: '2',
          altKey: true,
          ctrlKey: false,
          metaKey: false,
          target,
        })
      ).toBeNull()
    }
  })

  it('incluye un catálogo no vacío de atajos documentados', () => {
    expect(ATAJOS_TECLADO.length).toBeGreaterThanOrEqual(7)
  })
})
