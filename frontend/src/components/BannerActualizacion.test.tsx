// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, onTestFinished, vi } from 'vitest'
import '@/test/preparar'
import { api } from '@/api/client'
import { BannerActualizacion } from './BannerActualizacion'

describe('BannerActualizacion', () => {
  it('no consulta ni se muestra fuera del modo escritorio', () => {
    const origGet = api.getActualizacionDesktop
    const spy = vi.fn(async () => ({
      disponible: true,
      version_actual: '2.1.0',
      version_nueva: '2.2.0',
    }))
    api.getActualizacionDesktop = spy
    onTestFinished(() => {
      api.getActualizacionDesktop = origGet
    })

    const { container } = render(<BannerActualizacion />)
    expect(container.firstChild).toBeNull()
    expect(spy).not.toHaveBeenCalled()
  })

  it('muestra el banner en escritorio y permite descartarlo', async () => {
    const origPywebview = window.pywebview
    const origGet = api.getActualizacionDesktop
    window.pywebview = {
      api: {
        elegir_carpeta: async () => null,
        abrir_externo: async () => true,
        cerrar_app: async () => true,
      },
    }
    sessionStorage.clear()
    api.getActualizacionDesktop = async () => ({
      disponible: true,
      version_actual: '2.1.0',
      version_nueva: '2.2.0',
      descarga_url: 'https://github.com/tcuenca1/modular-learning/releases/download/v2.2.0/ModularLearning-Setup.exe',
      url_release: 'https://github.com/tcuenca1/modular-learning/releases/tag/v2.2.0',
    })
    onTestFinished(() => {
      window.pywebview = origPywebview
      api.getActualizacionDesktop = origGet
      sessionStorage.clear()
    })

    render(<BannerActualizacion />)

    await waitFor(() => {
      expect(screen.getByText(/Nueva versión disponible: v2\.2\.0/i)).toBeInTheDocument()
    })

    fireEvent.click(screen.getByRole('button', { name: /Recordar más tarde/i }))
    expect(screen.queryByText(/Nueva versión disponible/i)).not.toBeInTheDocument()
  })
})
