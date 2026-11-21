// @vitest-environment jsdom
import '@/test/preparar'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { api } from '@/api/client'
import { AvisoDatosDanados } from './AvisoDatosDanados'

vi.mock('@/api/client', () => ({
  api: { getAvisosDatos: vi.fn(), marcarAvisosDatosVistos: vi.fn() },
}))
vi.mock('sonner', () => ({ toast: { error: vi.fn() } }))

const AVISO = {
  respaldo: 'respaldos/repaso/tarjetas.json.20261121-101500-abc123.bak',
  documento: 'repaso/tarjetas.json',
  nombre: 'Tarjetas de repaso',
  fecha: '2026-11-21T10:15:00',
}

function mostrar() {
  render(
    <MemoryRouter>
      <AvisoDatosDanados />
    </MemoryRouter>
  )
}

beforeEach(() => {
  vi.mocked(api.getAvisosDatos).mockReset()
  vi.mocked(api.marcarAvisosDatosVistos).mockReset()
})

describe('AvisoDatosDanados', () => {
  it('sin avisos no muestra nada', async () => {
    vi.mocked(api.getAvisosDatos).mockResolvedValue({ avisos: [] })
    mostrar()
    await waitFor(() => expect(api.getAvisosDatos).toHaveBeenCalled())
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
  })

  it('dice qué se dañó y que hay copia; «Entendido» lo oculta', async () => {
    vi.mocked(api.getAvisosDatos).mockResolvedValue({ avisos: [AVISO] })
    vi.mocked(api.marcarAvisosDatosVistos).mockResolvedValue({ avisos: [] })
    mostrar()
    expect(await screen.findByRole('heading', { name: 'Un archivo de tus datos estaba dañado' })).toBeInTheDocument()
    expect(screen.getByText(/Tarjetas de repaso/)).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('se guardó una copia')
    await userEvent.setup().click(screen.getByRole('button', { name: 'Entendido' }))
    expect(api.marcarAvisosDatosVistos).toHaveBeenCalledWith([AVISO.respaldo])
    await waitFor(() => expect(screen.queryByRole('status')).not.toBeInTheDocument())
  })

  it('con varios lo dice en plural', async () => {
    vi.mocked(api.getAvisosDatos).mockResolvedValue({
      avisos: [AVISO, { ...AVISO, respaldo: 'respaldos/b.bak', nombre: 'Lista de asignaturas' }],
    })
    mostrar()
    expect(await screen.findByRole('heading', { name: '2 archivos de tus datos estaban dañados' })).toBeInTheDocument()
  })

  it('si la consulta falla no molesta', async () => {
    const original = api.getAvisosDatos
    api.getAvisosDatos = async () => {
      throw new Error('sin red')
    }
    mostrar()
    await new Promise((r) => setTimeout(r, 20))
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
    api.getAvisosDatos = original
  })
})
