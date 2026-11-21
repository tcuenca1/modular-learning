// @vitest-environment jsdom
import '@/test/preparar'
import { act, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { toast } from 'sonner'
import { beforeEach, describe, expect, it, onTestFinished, vi } from 'vitest'
import { api } from '@/api/client'
import type { ResumenRepaso } from '@/api/types'
import { QuizView } from './QuizView'

vi.mock('@/api/client', () => ({
  api: {
    getResumenRepaso: vi.fn(),
    getMaterias: vi.fn(),
    getStats: vi.fn(),
    generarQuiz: vi.fn(),
    repasoPendiente: vi.fn(),
  },
}))

vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }))

const STATS = {
  materias: { Redes: { completados: 2 }, Bases: { completados: 1 } },
} as unknown as Awaited<ReturnType<typeof api.getStats>>

function resumen(pendientes: number): ResumenRepaso {
  return { pendientes_hoy: pendientes, total: pendientes, dominadas: 0 }
}

function mostrar() {
  render(
    <MemoryRouter>
      <QuizView />
    </MemoryRouter>
  )
  return userEvent.setup()
}

beforeEach(() => {
  vi.mocked(api.getResumenRepaso).mockReset().mockResolvedValue(resumen(0))
  vi.mocked(api.getMaterias).mockReset().mockResolvedValue({ materias: ['Redes', 'Bases'] })
  vi.mocked(api.getStats).mockReset().mockResolvedValue(STATS)
  vi.mocked(api.generarQuiz).mockReset()
  vi.mocked(toast.error).mockReset()
})

describe('QuizView', () => {
  it('pide preguntas nuevas de la asignatura y la cantidad elegidas', async () => {
    vi.mocked(api.generarQuiz).mockResolvedValue({ quiz_id: 'q', preguntas: [] })
    const usuario = mostrar()
    await screen.findByRole('option', { name: 'Redes' })
    await usuario.selectOptions(screen.getByLabelText('Asignatura'), 'Redes')
    await usuario.selectOptions(screen.getByLabelText('Cantidad'), '5')
    await usuario.click(screen.getByRole('button', { name: /Preguntas nuevas/ }))
    expect(api.generarQuiz).toHaveBeenCalledWith({ materia: 'Redes', cantidad: 5 })
    expect(api.getResumenRepaso).toHaveBeenLastCalledWith('Redes')
  })

  it('descarta el resumen viejo si se cambia de asignatura antes de que llegue', async () => {
    let resolverTodas: (r: ResumenRepaso) => void = () => undefined
    vi.mocked(api.getResumenRepaso).mockImplementation((materia?: string) =>
      materia
        ? Promise.resolve(resumen(1))
        : new Promise<ResumenRepaso>((r) => {
            resolverTodas = r
          })
    )
    const usuario = mostrar()
    await screen.findByRole('option', { name: 'Redes' })
    await usuario.selectOptions(screen.getByLabelText('Asignatura'), 'Redes')
    expect(await screen.findByText(/pregunta para repasar hoy/)).toBeInTheDocument()
    // Llega tarde la respuesta de «Todas»: no debe pisar el resumen de Redes
    await act(async () => resolverTodas(resumen(7)))
    expect(screen.getByText(/pregunta para repasar hoy/)).toBeInTheDocument()
    expect(screen.queryByText('7')).not.toBeInTheDocument()
  })

  it('avisa si no puede cargar el selector de asignaturas', async () => {
    const getMaterias = api.getMaterias
    api.getMaterias = async () => {
      throw new Error('Sin conexión.')
    }
    onTestFinished(() => {
      api.getMaterias = getMaterias
    })
    mostrar()
    await waitFor(() =>
      expect(toast.error).toHaveBeenCalledWith('No pude cargar tus asignaturas', expect.anything())
    )
    expect(screen.getByRole('option', { name: 'Todas' })).toBeInTheDocument()
  })
})
