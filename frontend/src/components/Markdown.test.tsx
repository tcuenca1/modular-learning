import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { Markdown, TextoConFormulas } from './Markdown'

/** Fórmulas como las que escribe el tutor: en línea, en bloque, matrices, fracciones y casos. */
const FORMULAS = [
  '$x^2 + y^2 = r^2$',
  '$\\sum_{i=1}^{n} x_i = \\frac{n(n+1)}{2}$',
  '$$\\int_0^\\infty e^{-x^2}\\,dx = \\frac{\\sqrt{\\pi}}{2}$$',
  '$$\\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}$$',
  '$$f(x) = \\begin{cases} 1 & x \\ge 0 \\\\ 0 & x < 0 \\end{cases}$$',
  '$\\lim_{x \\to 0} \\frac{\\sin x}{x} = 1$',
  '$O(n \\log n)$ y $\\mathbb{R}^n$',
]

function html(texto: string): string {
  return renderToStaticMarkup(<Markdown>{texto}</Markdown>)
}

describe('Markdown con fórmulas (KaTeX)', () => {
  it.each(FORMULAS)('dibuja %s sin errores', (formula) => {
    const salida = html(`Texto antes ${formula} y después.`)
    expect(salida).toContain('class="katex')
    expect(salida).not.toContain('katex-error')
    expect(salida).toContain('<math') // también la versión accesible para lectores de pantalla
  })

  it('las fórmulas en bloque se muestran como bloque', () => {
    // remark-math trata $$ como bloque cuando va en líneas propias, como lo escribe el tutor
    expect(html('$$\na^2\n$$')).toContain('katex-display')
  })

  it('una fórmula mal escrita no rompe la página', () => {
    const salida = html('Mal: $\\frac{1}{$ y sigue el texto.')
    expect(salida).toContain('sigue el texto')
  })

  it('las tablas y el código siguen funcionando', () => {
    const salida = html('| A | B |\n|---|---|\n| 1 | 2 |\n\n```\ncodigo\n```')
    expect(salida).toContain('<table')
    expect(salida).toContain('<pre')
  })

  it('TextoConFormulas no envuelve en párrafos', () => {
    const salida = renderToStaticMarkup(<TextoConFormulas>{'¿Cuánto es $2^3$?'}</TextoConFormulas>)
    expect(salida).not.toContain('<p>')
    expect(salida).toContain('class="katex')
  })
})

describe('Markdown en el móvil', () => {
  it('las tablas van dentro de una caja que se desplaza', () => {
    const salida = renderToStaticMarkup(<Markdown>{'| a | b |\n|---|---|\n| 1 | 2 |'}</Markdown>)
    expect(salida).toMatch(/<div class="tabla-desplazable"><table>/)
  })

  it('el texto de una línea se puede partir', () => {
    expect(renderToStaticMarkup(<TextoConFormulas>{'palabralarguisima'}</TextoConFormulas>)).toContain(
      'class="texto-partible"'
    )
  })

  it('oculta el frontmatter YAML inicial sin eliminar separadores del cuerpo', () => {
    const md = '---\ntipo: proyecto\nmateria: Seguridad\n---\n\n# Proyecto SGSI\n\n---\n\nDetalle'
    const html = renderToStaticMarkup(<Markdown>{md}</Markdown>)
    expect(html).not.toContain('tipo: proyecto')
    expect(html).toContain('Proyecto SGSI')
    expect(html).toContain('<hr/>')
  })

  it('convierte párrafos de Duda habitual en citas visuales uniformes', () => {
    const md = '*(Duda habitual: ¿Por qué usar VLAN? Para segmentar tráfico.)*'
    const html = renderToStaticMarkup(<Markdown>{md}</Markdown>)
    expect(html).toContain('<blockquote>')
    expect(html).toContain('Duda habitual:')
  })
})

