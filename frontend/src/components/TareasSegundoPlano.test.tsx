// @vitest-environment jsdom
import '@/test/preparar'
import { useState } from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { api } from '@/api/client'
import type { Guia } from '@/api/types'
import { useTareasSegundoPlano } from '@/hooks/useTareasSegundoPlano'
import { BarraTareasSegundoPlano, TareasSegundoPlanoProvider } from './TareasSegundoPlano'

vi.mock('@/api/client', () => ({
  api: {
    ingestarArchivo: vi.fn(),
    generarClaseGuia: vi.fn(),
    extraerSilabo: vi.fn(),
    generarCronograma: vi.fn(),
    generarQuiz: vi.fn(),
    repasoPendiente: vi.fn(),
  },
}))

vi.mock('sonner', () => ({
  toast: { success: vi.fn(), error: vi.fn(), info: vi.fn(), warning: vi.fn() },
}))

const GUIA: Guia = {
  id: 'g1',
  materia: 'Redes',
  extension: 'completa',
  creada: '2026-11-23T10:00:00',
  revisada: null,
  completa: false,
  pendiente_de_confirmar: false,
  clases: [
    { tema: 'OSPF', fecha: '', contenido: '', respuestas: '', resultado: null, dudas: '' },
    { tema: 'BGP', fecha: '', contenido: '', respuestas: '', resultado: null, dudas: '' },
  ],
}

function VistaGuiaDemo() {
  const tareas = useTareasSegundoPlano()!
  return (
    <div>
      <button type="button" onClick={() => tareas.iniciarGuia(GUIA)}>
        Generar guía
      </button>
      <span data-testid="estados">{tareas.estadosGuia.join(',')}</span>
    </div>
  )
}

function AppDemo() {
  const [pestana, setPestana] = useState<'guia' | 'otra'>('guia')
  return (
    <MemoryRouter>
      <TareasSegundoPlanoProvider>
        <BarraTareasSegundoPlano />
        <button type="button" onClick={() => setPestana(pestana === 'guia' ? 'otra' : 'guia')}>
          Cambiar pestaña
        </button>
        {pestana === 'guia' ? <VistaGuiaDemo /> : <div>Otra vista</div>}
      </TareasSegundoPlanoProvider>
    </MemoryRouter>
  )
}

beforeEach(() => {
  vi.clearAllMocks()
})

describe('TareasSegundoPlanoProvider', () => {
  it('mantiene viva la generación de una guía al cambiar de pestaña y muestra la barra global', async () => {
    let resolverPrimera!: () => void
    vi.mocked(api.generarClaseGuia)
      .mockImplementationOnce(
        () =>
          new Promise((resolve) => {
            resolverPrimera = () => resolve({} as never)
          })
      )
      .mockResolvedValueOnce({} as never)

    const usuario = userEvent.setup()
    render(<AppDemo />)

    await usuario.click(screen.getByRole('button', { name: 'Generar guía' }))
    expect(await screen.findByText(/Generando guía de/)).toBeInTheDocument()

    // Cambiar de pestaña desmonta VistaGuiaDemo, pero la barra global sigue viva
    await usuario.click(screen.getByRole('button', { name: 'Cambiar pestaña' }))
    expect(screen.getByText('Otra vista')).toBeInTheDocument()
    expect(screen.getByText(/Generando guía de/)).toBeInTheDocument()

    // Al resolver la primera clase, continúa con la segunda y termina sin haberse cancelado
    resolverPrimera()
    await waitFor(() => expect(api.generarClaseGuia).toHaveBeenCalledTimes(2))
    await waitFor(() => expect(screen.queryByText(/Generando guía de/)).not.toBeInTheDocument())

    // Al volver a la vista de guía conserva el estado completo
    await usuario.click(screen.getByRole('button', { name: 'Cambiar pestaña' }))
    expect(screen.getByTestId('estados')).toHaveTextContent('lista,lista')
  })

  it('mantiene viva la lectura de un sílabo al cambiar de pestaña y conserva el borrador', async () => {
    let resolver!: () => void
    vi.mocked(api.extraerSilabo).mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          resolver = () =>
            resolve({
              materia: 'Redes',
              datos: {
                clases: [
                  {
                    clase: 1,
                    semana: 1,
                    fecha: '2026-03-01',
                    tema: 'Capa física',
                    tipo: 'teoria',
                    completado: false,
                    materiales: [],
                  },
                ],
              },
            } as never)
        })
    )

    function VistaSilaboDemo() {
      const tareas = useTareasSegundoPlano()!
      return (
        <div>
          <button
            type="button"
            onClick={() =>
              void tareas.extraerSilabo(new File(['contenido'], 'silabo.pdf'), 'Redes')
            }
          >
            Extraer sílabo
          </button>
          <span data-testid="borrador">{tareas.borradorSilabo?.clases.length ?? 0}</span>
        </div>
      )
    }

    function AppSilaboDemo() {
      const [pestana, setPestana] = useState<'silabo' | 'otra'>('silabo')
      return (
        <MemoryRouter>
          <TareasSegundoPlanoProvider>
            <BarraTareasSegundoPlano />
            <button
              type="button"
              onClick={() => setPestana(pestana === 'silabo' ? 'otra' : 'silabo')}
            >
              Cambiar pestaña
            </button>
            {pestana === 'silabo' ? <VistaSilaboDemo /> : <div>Otra vista</div>}
          </TareasSegundoPlanoProvider>
        </MemoryRouter>
      )
    }

    const usuario = userEvent.setup()
    render(<AppSilaboDemo />)

    await usuario.click(screen.getByRole('button', { name: 'Extraer sílabo' }))
    expect(await screen.findByText(/Leyendo sílabo/)).toBeInTheDocument()

    await usuario.click(screen.getByRole('button', { name: 'Cambiar pestaña' }))
    expect(screen.getByText('Otra vista')).toBeInTheDocument()
    expect(screen.getByText(/Leyendo sílabo/)).toBeInTheDocument()

    resolver()
    await waitFor(() => expect(screen.queryByText(/Leyendo sílabo/)).not.toBeInTheDocument())

    await usuario.click(screen.getByRole('button', { name: 'Cambiar pestaña' }))
    expect(screen.getByTestId('borrador')).toHaveTextContent('1')
  })

  it('mantiene viva la generación de un cuestionario al cambiar de pestaña y conserva las preguntas', async () => {
    let resolver!: () => void
    vi.mocked(api.generarQuiz).mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          resolver = () =>
            resolve({
              quiz_id: 'q1',
              preguntas: [
                {
                  enunciado: '¿Qué es OSPF?',
                  opciones: ['Protocolo de enrutamiento', 'Sistema de archivos'],
                  materia: 'Redes',
                  tema: 'OSPF',
                },
              ],
            })
        })
    )

    function VistaQuizDemo() {
      const tareas = useTareasSegundoPlano()!
      return (
        <div>
          <button
            type="button"
            onClick={() => void tareas.generarQuiz('nuevas', { materia: 'Redes', cantidad: 3 })}
          >
            Generar repaso
          </button>
          <span data-testid="preguntas">{tareas.quizActivo.preguntas.length}</span>
        </div>
      )
    }

    function AppQuizDemo() {
      const [pestana, setPestana] = useState<'quiz' | 'otra'>('quiz')
      return (
        <MemoryRouter>
          <TareasSegundoPlanoProvider>
            <BarraTareasSegundoPlano />
            <button
              type="button"
              onClick={() => setPestana(pestana === 'quiz' ? 'otra' : 'quiz')}
            >
              Cambiar pestaña
            </button>
            {pestana === 'quiz' ? <VistaQuizDemo /> : <div>Otra vista</div>}
          </TareasSegundoPlanoProvider>
        </MemoryRouter>
      )
    }

    const usuario = userEvent.setup()
    render(<AppQuizDemo />)

    await usuario.click(screen.getByRole('button', { name: 'Generar repaso' }))
    expect(await screen.findByText(/Preparando repaso/)).toBeInTheDocument()

    await usuario.click(screen.getByRole('button', { name: 'Cambiar pestaña' }))
    expect(screen.getByText('Otra vista')).toBeInTheDocument()
    expect(screen.getByText(/Preparando repaso/)).toBeInTheDocument()

    resolver()
    await waitFor(() => expect(screen.queryByText(/Preparando repaso/)).not.toBeInTheDocument())

    await usuario.click(screen.getByRole('button', { name: 'Cambiar pestaña' }))
    expect(screen.getByTestId('preguntas')).toHaveTextContent('1')
  })
})
