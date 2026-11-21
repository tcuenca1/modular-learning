import { readFileSync } from 'node:fs'
import path from 'node:path'
import { describe, expect, it } from 'vitest'

/**
 * Lo que escribe la IA no debe ensanchar la página en el móvil (375 px). jsdom no calcula el
 * diseño, así que se comprueban las reglas; la medida real se hizo con Chromium a 375 px.
 */
const leer = (relativa: string) =>
  readFileSync(path.resolve(import.meta.dirname, relativa), 'utf-8').replace(/\r\n/g, '\n')
const css = leer('../index.css')

describe('nada desborda en el móvil', () => {
  it('el texto de la IA parte palabras largas', () => {
    expect(css).toMatch(/\.prose,\s*\.texto-partible\s*\{[^}]*overflow-wrap:\s*anywhere/)
  })

  it('tablas y fórmulas en bloque se desplazan dentro de su caja, salvo al imprimir', () => {
    expect(css).toMatch(/\.prose \.tabla-desplazable,\s*\.prose \.katex-display\s*\{[^}]*overflow-x:\s*auto/)
    expect(css).toMatch(/@media print\s*\{[^@]*\.tabla-desplazable[^}]*overflow:\s*visible/)
  })

  it('las columnas de la tutoría no crecen con su contenido', () => {
    const tutoria = leer('../views/TutoriaView.tsx')
    expect(tutoria).toContain('min-w-0 lg:col-span-4')
    expect(tutoria).toContain('min-w-0 lg:col-span-8')
  })
})
