// @vitest-environment jsdom
import '@/test/preparar'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { ErrorAPI } from '@/lib/errores'
import { LimiteDeErrores } from './LimiteDeErrores'
import { PantallaError } from './PantallaError'

function mostrar(error: unknown, alReintentar?: () => void) {
  render(
    <MemoryRouter>
      <PantallaError error={error} alReintentar={alReintentar} />
    </MemoryRouter>
  )
}

describe('PantallaError', () => {
  it('sesión terminada: lleva a iniciar sesión', () => {
    mostrar(new ErrorAPI(401))
    expect(screen.getByRole('heading', { name: 'Tu sesión terminó' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Iniciar sesión' })).toHaveAttribute('href', '/entrar')
  })

  it('no encontrado: enseña el motivo y lleva a Hoy', () => {
    mostrar(new ErrorAPI(404, 'Guía g1 no encontrada.'))
    expect(screen.getByRole('alert')).toHaveTextContent('No encuentro lo que buscas')
    expect(screen.getByText('Guía g1 no encontrada.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Ir a Hoy' })).toHaveAttribute('href', '/')
  })

  it('IA no disponible: «Volver a intentar» llama a alReintentar', async () => {
    const alReintentar = vi.fn()
    mostrar(new ErrorAPI(503, 'El servicio de IA está saturado en este momento.'), alReintentar)
    await userEvent.setup().click(screen.getByRole('button', { name: 'Volver a intentar' }))
    expect(alReintentar).toHaveBeenCalledOnce()
  })

  it('cuota de IA agotada', () => {
    mostrar(new ErrorAPI(429, 'Has usado tus consultas de IA de hoy.'))
    expect(screen.getByRole('heading', { name: 'Ya usaste las consultas de IA de hoy' })).toBeInTheDocument()
  })
})

function Rompe({ romper }: { romper: boolean }): React.ReactNode {
  if (romper) throw new Error('fallo al dibujar')
  return <p>Todo bien</p>
}

describe('LimiteDeErrores', () => {
  it('un fallo al dibujar muestra la pantalla de error en lugar de una página en blanco', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined)
    const { rerender } = render(
      <MemoryRouter>
        <LimiteDeErrores>
          <Rompe romper />
        </LimiteDeErrores>
      </MemoryRouter>
    )
    expect(screen.getByRole('heading', { name: 'Algo se rompió en esta pantalla' })).toBeInTheDocument()
    rerender(
      <MemoryRouter>
        <LimiteDeErrores>
          <Rompe romper={false} />
        </LimiteDeErrores>
      </MemoryRouter>
    )
    await userEvent.setup().click(screen.getByRole('button', { name: 'Volver a intentar' }))
    expect(screen.getByText('Todo bien')).toBeInTheDocument()
  })
})
