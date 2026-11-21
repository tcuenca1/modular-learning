// @vitest-environment jsdom
import '@/test/preparar'
import { act, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Avisos } from './Avisos'

// Solo interesa el tema que recibe el Toaster de Sonner
vi.mock('sonner', () => ({
  Toaster: ({ theme }: { theme?: string }) => <div data-testid="avisos" data-tema={theme} />,
}))

afterEach(() => document.documentElement.classList.remove('dark'))

describe('Avisos', () => {
  it('siguen el tema de la app, también al cambiarlo', async () => {
    // Hallazgo NOV-10: en modo oscuro los avisos salían blancos
    document.documentElement.classList.add('dark')
    render(<Avisos />)
    expect(screen.getByTestId('avisos')).toHaveAttribute('data-tema', 'dark')

    await act(async () => {
      document.documentElement.classList.remove('dark')
    })
    expect(screen.getByTestId('avisos')).toHaveAttribute('data-tema', 'light')
  })
})
