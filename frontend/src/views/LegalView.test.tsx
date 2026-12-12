// @vitest-environment jsdom
import '@/test/preparar'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { LegalView } from '@/views/LegalView'

describe('LegalView', () => {
  it('muestra la política de privacidad con información de datos, IA y borrado de cuenta', () => {
    render(
      <MemoryRouter initialEntries={['/privacidad']}>
        <LegalView pagina="privacidad" independiente />
      </MemoryRouter>
    )

    expect(screen.getByRole('heading', { level: 1, name: /política de privacidad/i })).toBeTruthy()
    expect(screen.getByText(/qué se envía al proveedor de inteligencia artificial/i)).toBeTruthy()
    expect(screen.getByText(/borrado de cuenta y control de tus datos/i)).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Privacidad' }).getAttribute('aria-current')).toBe(
      'page'
    )
    expect(screen.getByRole('link', { name: 'Términos' }).getAttribute('href')).toBe('/terminos')
  })

  it('muestra los términos de uso con licencia AGPL-3.0 y uso académico responsable', () => {
    render(
      <MemoryRouter initialEntries={['/terminos']}>
        <LegalView pagina="terminos" />
      </MemoryRouter>
    )

    expect(screen.getByRole('heading', { level: 1, name: /términos de uso/i })).toBeTruthy()
    expect(screen.getByRole('link', { name: /gnu agpl-3\.0/i })).toBeTruthy()
    expect(screen.getByText(/uso académico responsable y límites de la ia/i)).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Términos' }).getAttribute('aria-current')).toBe('page')
    expect(screen.getByRole('link', { name: 'Privacidad' }).getAttribute('href')).toBe(
      '/privacidad'
    )
  })
})
