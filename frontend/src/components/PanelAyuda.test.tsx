// @vitest-environment jsdom
import '@/test/preparar'
import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { PanelAyuda } from '@/components/PanelAyuda'

describe('PanelAyuda', () => {
  it('muestra la guía rápida y cambia a la pestaña de atajos', () => {
    const alCerrar = vi.fn()
    render(<PanelAyuda abierto alCerrar={alCerrar} />)

    expect(screen.getByRole('dialog')).toBeTruthy()
    expect(screen.getByText(/¿tienes prisa o no tienes sílabo\?/i)).toBeTruthy()

    fireEvent.click(screen.getByRole('tab', { name: /atajos/i }))
    expect(screen.getByText(/Alt \+ 1/i)).toBeTruthy()
    expect(screen.getAllByText(/Ctrl \+ Enter/i).length).toBeGreaterThanOrEqual(1)
  })

  it('cierra al pulsar Escape y ofrece descarga del manual PDF', () => {
    const alCerrar = vi.fn()
    render(<PanelAyuda abierto alCerrar={alCerrar} />)

    fireEvent.click(screen.getByRole('tab', { name: /manual completo/i }))
    const enlacePdf = screen.getByRole('link', { name: /descargar manual/i })
    expect(enlacePdf.getAttribute('href')).toBe('/manual/MANUAL_FUNCIONAL.pdf')

    fireEvent.keyDown(window, { key: 'Escape' })
    expect(alCerrar).toHaveBeenCalledTimes(1)
  })
})
