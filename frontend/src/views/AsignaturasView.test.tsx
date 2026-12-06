// @vitest-environment jsdom
import '@/test/preparar'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { api } from '@/api/client'
import { ConfirmacionProvider } from '@/components/Confirmacion'
import { AsignaturasView } from './AsignaturasView'

vi.mock('@/api/client', () => ({
  api: {
    getConfig: vi.fn(),
    getMaterias: vi.fn(),
    createMateria: vi.fn(),
    renombrarMateria: vi.fn(),
    actualizarMateria: vi.fn(),
    archivarCarpeta: vi.fn(),
  },
}))

vi.mock('@/views/SilabosView', () => ({
  SilabosView: ({ materiaActivaSlug }: { materiaActivaSlug?: string }) => (
    <div data-testid="silabos-stub">{materiaActivaSlug}</div>
  ),
}))

vi.mock('@/views/MaterialView', () => ({
  MaterialView: () => <div data-testid="material-stub" />,
}))

vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn(), info: vi.fn() } }))

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(api.getConfig).mockResolvedValue({
    configurado: true,
    carpeta_material: '',
    ruta_obsidian: '',
    modo_local: false,
  })
  vi.mocked(api.getMaterias).mockResolvedValue({
    materias: ['Redes', 'Python'],
    carpetas: ['6.º Semestre', 'Cursos IA'],
    catalogo: [
      { slug: 'redes', nombre: 'Redes', carpeta: '6.º Semestre', archivada: false },
      { slug: 'python', nombre: 'Python', carpeta: 'Cursos IA', archivada: false },
      { slug: 'calculo', nombre: 'Cálculo', carpeta: '5.º Semestre', archivada: true },
    ],
  })
  vi.mocked(api.createMateria).mockResolvedValue({ materias: [], catalogo: [], carpetas: [] })
  vi.mocked(api.actualizarMateria).mockResolvedValue({
    materia: { slug: 'redes', nombre: 'Redes', carpeta: '6.º Semestre', archivada: true },
    materias: ['Python'],
    catalogo: [],
    carpetas: [],
  })
  vi.mocked(api.archivarCarpeta).mockResolvedValue({
    actualizadas: 1,
    materias: ['Python'],
    catalogo: [],
    carpetas: [],
  })
})

describe('AsignaturasView · carpetas y archivado', () => {
  it('filtra por carpeta y por archivadas y permite archivar una carpeta entera', async () => {
    const usuario = userEvent.setup()
    render(
      <MemoryRouter>
        <ConfirmacionProvider>
          <AsignaturasView />
        </ConfirmacionProvider>
      </MemoryRouter>
    )

    const barraCarpetas = await screen.findByRole('group', { name: 'Filtrar por carpeta' })
    expect(within(barraCarpetas).getByRole('button', { name: '6.º Semestre' })).toBeInTheDocument()
    expect(within(barraCarpetas).getByRole('button', { name: 'Cursos IA' })).toBeInTheDocument()
    expect(within(barraCarpetas).getByRole('button', { name: 'Archivadas (1)' })).toBeInTheDocument()

    // Filtrar por carpeta "Cursos IA" deja visible solo Python
    await usuario.click(within(barraCarpetas).getByRole('button', { name: 'Cursos IA' }))
    expect(screen.getByTestId('silabos-stub')).toHaveTextContent('python')

    // Archivar toda la carpeta "Cursos IA" abre el diálogo propio y llama a archivarCarpeta
    await usuario.click(screen.getByRole('button', { name: 'Archivar carpeta' }))
    const dialogo = screen.getByRole('alertdialog')
    await usuario.click(within(dialogo).getByRole('button', { name: 'Archivar carpeta' }))
    await waitFor(() => expect(api.archivarCarpeta).toHaveBeenCalledWith('Cursos IA', true))

    // Ver archivadas muestra Cálculo
    await usuario.click(within(barraCarpetas).getByRole('button', { name: 'Archivadas (1)' }))
    expect(screen.getByTestId('silabos-stub')).toHaveTextContent('calculo')
  })

  it('crea una asignatura o curso nuevo dentro de una carpeta', async () => {
    const usuario = userEvent.setup()
    render(
      <MemoryRouter>
        <ConfirmacionProvider>
          <AsignaturasView />
        </ConfirmacionProvider>
      </MemoryRouter>
    )

    await screen.findByRole('button', { name: 'Nueva asignatura' })
    await usuario.click(screen.getByRole('button', { name: 'Nueva asignatura' }))
    await usuario.type(screen.getByLabelText('Nombre de la nueva asignatura'), 'Inglés B2')
    await usuario.type(screen.getByLabelText('Carpeta de la nueva asignatura'), 'Idiomas')
    await usuario.click(screen.getByRole('button', { name: 'Guardar' }))

    await waitFor(() => expect(api.createMateria).toHaveBeenCalledWith('Inglés B2', 'Idiomas'))
  })
})
