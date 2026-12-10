// @vitest-environment jsdom
import '@/test/preparar'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { api } from '@/api/client'
import type { Guia } from '@/api/types'
import { enlaceGuardarPdf } from '@/lib/guias'
import { GuiaImprimirView } from './GuiaImprimirView'

vi.mock('@/api/client', () => ({ api: { getGuia: vi.fn() } }))

const GUIA: Guia = {
  id: 'g1',
  materia: 'Redes',
  extension: 'completa',
  creada: '2026-11-21T10:00:00',
  revisada: null,
  completa: true,
  pendiente_de_confirmar: true,
  clases: [
    {
      tema: 'Subredes',
      fecha: '01/03/2026',
      contenido: 'Texto',
      respuestas: '',
      resultado: null,
      dudas: '',
    },
  ],
}

/** Muestra la búsqueda de la URL para comprobar que se quitó el parámetro */
function Ruta() {
  return <output aria-label="búsqueda">{useLocation().search}</output>
}

function mostrar(url: string) {
  render(
    <MemoryRouter initialEntries={[url]}>
      <Routes>
        <Route
          path="/guia/:id/imprimir"
          element={
            <>
              <GuiaImprimirView />
              <Ruta />
            </>
          }
        />
      </Routes>
    </MemoryRouter>
  )
}

beforeEach(() => {
  vi.mocked(api.getGuia).mockReset().mockResolvedValue(GUIA)
  window.print = vi.fn()
})

describe('GuiaImprimirView', () => {
  it('«Descargar PDF» abre el diálogo de imprimir una sola vez y quita el parámetro', async () => {
    mostrar(enlaceGuardarPdf('g1'))
    await waitFor(() => {
      expect(window.print).toHaveBeenCalledTimes(1)
      expect(screen.getByLabelText('búsqueda')).toHaveTextContent(/^$/)
    })
    expect(screen.getByRole('heading', { name: 'Subredes' })).toBeInTheDocument()
  })

  it('sin el parámetro no abre el diálogo', async () => {
    mostrar('/guia/g1/imprimir')
    expect(await screen.findByRole('heading', { name: 'Subredes' })).toBeInTheDocument()
    expect(window.print).not.toHaveBeenCalled()
  })

  it('el botón principal descarga el PDF en A4 y también permite imprimir', async () => {
    mostrar('/guia/g1/imprimir')
    expect(await screen.findByRole('button', { name: /Descargar PDF \(A4\)/ })).toBeInTheDocument()
    const botonImprimir = screen.getByRole('button', { name: /^Imprimir$/ })
    botonImprimir.click()
    expect(window.print).toHaveBeenCalledTimes(1)
    expect(screen.getByRole('link', { name: 'PDF sencillo' })).toHaveAttribute('href', '/api/guias/g1/pdf')
  })

  it('una guía sin terminar no abre el diálogo', async () => {
    vi.mocked(api.getGuia).mockResolvedValue({ ...GUIA, completa: false })
    mostrar(enlaceGuardarPdf('g1'))
    await waitFor(() => expect(api.getGuia).toHaveBeenCalled())
    await new Promise((r) => setTimeout(r, 20))
    expect(window.print).not.toHaveBeenCalled()
  })
})
