// @vitest-environment jsdom
import '@/test/preparar'
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { api } from '@/api/client'
import type { ClaseCronograma } from '@/api/types'
import { SilabosView } from './SilabosView'

vi.mock('@/api/client', () => ({
  api: {
    getMaterias: vi.fn(),
    getCronogramaMateria: vi.fn(),
    getParciales: vi.fn(),
    renombrarMateria: vi.fn(),
    createMateria: vi.fn(),
    eliminarMateria: vi.fn(),
    eliminarCronograma: vi.fn(),
    guardarParciales: vi.fn(),
    cambiarEstadoClase: vi.fn(),
    eliminarClase: vi.fn(),
    editarClase: vi.fn(),
    agregarClase: vi.fn(),
    extraerSilabo: vi.fn(),
    generarCronograma: vi.fn(),
    guardarSilabo: vi.fn(),
  },
}))

vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn(), info: vi.fn() } }))

const CATALOGO = [
  { slug: 'redes', nombre: 'Redes' },
  { slug: 'web', nombre: 'Web' },
]
const CLASES: ClaseCronograma[] = [
  { id: 'c1', clase: 1, fecha: '01/03/2026', tema: 'Modelo OSI', estado: 'completado', contenido: 'Capas' },
  { id: 'c2', clase: 2, fecha: '08/03/2026', tema: 'Subredes', estado: 'pendiente', materiales_asociados: ['a', 'b'] },
]

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(api.getMaterias).mockResolvedValue({ materias: ['Redes', 'Web'], catalogo: CATALOGO })
  vi.mocked(api.getCronogramaMateria).mockImplementation(async (m: string) => ({
    clases: m.toLowerCase() === 'redes' ? CLASES.map((c) => ({ ...c })) : [],
  }))
  vi.mocked(api.getParciales).mockResolvedValue({ parciales: [{ nombre: 'Parcial 1', hasta: 'c1' }] })
  vi.spyOn(window, 'confirm').mockReturnValue(true)
})

async function mostrar(props: Parameters<typeof SilabosView>[0] = {}) {
  const usuario = userEvent.setup()
  const vista = render(<SilabosView {...props} />)
  await screen.findByText('Modelo OSI')
  return { usuario, ...vista }
}

describe('SilabosView · clases', () => {
  it('muestra el cronograma de la primera asignatura y sus parciales', async () => {
    await mostrar()
    expect(screen.getByText('2 clases en el cronograma')).toBeInTheDocument()
    expect(screen.getByText('Capas')).toBeInTheDocument()
    expect(screen.getByText(/Parcial 1: hasta/)).toBeInTheDocument()
    const fila = screen.getByText('Subredes').closest('tr') as HTMLElement
    expect(within(fila).getAllByRole('cell')[4]).toHaveTextContent('2') // materiales asociados
    expect(within(fila).getByText('Pendiente')).toBeInTheDocument()
  })

  it('cambiar de asignatura carga su cronograma', async () => {
    const { usuario } = await mostrar()
    await usuario.click(screen.getByRole('button', { name: 'Web' }))
    expect(await screen.findByText('No hay clases registradas en este cronograma')).toBeInTheDocument()
    expect(api.getCronogramaMateria).toHaveBeenLastCalledWith('web')
  })

  it('alterna el estado de una clase', async () => {
    vi.mocked(api.cambiarEstadoClase).mockResolvedValue({} as never)
    const { usuario } = await mostrar()
    const fila = screen.getByText('Subredes').closest('tr') as HTMLElement
    await usuario.click(within(fila).getByTitle(/alternar entre pendiente y completado/))
    expect(api.cambiarEstadoClase).toHaveBeenCalledWith('redes', 'c2', 'completado')
    expect(await within(fila).findByText('Completado')).toBeInTheDocument()
  })

  it('añade, edita y elimina clases', async () => {
    vi.mocked(api.agregarClase).mockResolvedValue({ clase: { id: 'c3', clase: 3, tema: 'VLAN' } } as never)
    vi.mocked(api.editarClase).mockResolvedValue({ clase: { id: 'c1', tema: 'OSI y TCP/IP' } } as never)
    vi.mocked(api.eliminarClase).mockResolvedValue({} as never)
    const { usuario } = await mostrar()

    await usuario.click(screen.getAllByRole('button', { name: /Añadir clase/ })[0])
    await usuario.type(screen.getByPlaceholderText('Tema de la clase'), 'VLAN')
    await usuario.type(screen.getByPlaceholderText('Fecha (dd/mm/aaaa)'), '15/03/2026')
    await usuario.click(screen.getByRole('button', { name: 'Guardar clase' }))
    expect(api.agregarClase).toHaveBeenCalledWith('redes', {
      clase: 3,
      tema: 'VLAN',
      fecha: '15/03/2026',
      semana: '1',
      estado: 'pendiente',
    })
    expect(await screen.findByText('VLAN')).toBeInTheDocument()

    const fila = screen.getByText('Modelo OSI').closest('tr') as HTMLElement
    await usuario.click(within(fila).getByTitle('Editar clase'))
    expect(screen.getByText('Editar Clase: Modelo OSI')).toBeInTheDocument()
    const tema = screen.getByDisplayValue('Modelo OSI')
    await usuario.clear(tema)
    await usuario.type(tema, 'OSI y TCP/IP')
    await usuario.click(screen.getByRole('button', { name: 'Actualizar' }))
    expect(api.editarClase).toHaveBeenCalledWith('redes', 'c1', expect.objectContaining({ tema: 'OSI y TCP/IP' }))
    expect(await screen.findByText('OSI y TCP/IP')).toBeInTheDocument()

    const filaVlan = screen.getByText('VLAN').closest('tr') as HTMLElement
    await usuario.click(within(filaVlan).getByTitle('Eliminar clase'))
    expect(api.eliminarClase).toHaveBeenCalledWith('redes', 'c3')
    await waitFor(() => expect(screen.queryByText('VLAN')).not.toBeInTheDocument())
  })

  it('guarda y quita parciales', async () => {
    vi.mocked(api.guardarParciales).mockResolvedValue({} as never)
    const { usuario } = await mostrar()
    await usuario.click(screen.getByRole('button', { name: /Añadir \/ editar parciales/ }))
    const nombre = screen.getByPlaceholderText('Ej. Parcial 1')
    await usuario.clear(nombre)
    await usuario.type(nombre, 'Parcial 2')
    await usuario.selectOptions(screen.getByRole('combobox'), 'c2')
    await usuario.click(screen.getByRole('button', { name: 'Guardar parcial' }))
    expect(api.guardarParciales).toHaveBeenCalledWith('redes', [
      { nombre: 'Parcial 1', hasta: 'c1' },
      { nombre: 'Parcial 2', hasta: 'c2' },
    ])
    expect(await screen.findByText(/Parcial 2: hasta/)).toBeInTheDocument()
  })
})

describe('SilabosView · asignaturas', () => {
  it('crea, renombra y elimina asignaturas', async () => {
    vi.mocked(api.createMateria).mockResolvedValue({} as never)
    vi.mocked(api.renombrarMateria).mockResolvedValue({} as never)
    vi.mocked(api.eliminarMateria).mockResolvedValue({} as never)
    const { usuario } = await mostrar()

    await usuario.click(screen.getByRole('button', { name: /Nueva asignatura/ }))
    await usuario.type(screen.getByPlaceholderText('Nombre de la nueva asignatura'), 'IoT')
    await usuario.click(screen.getByRole('button', { name: 'Guardar' }))
    expect(api.createMateria).toHaveBeenCalledWith('IoT')

    await usuario.click(await screen.findByTitle('Renombrar asignatura'))
    const campo = screen.getByDisplayValue('Redes')
    await usuario.clear(campo)
    await usuario.type(campo, 'Redes I')
    await usuario.click(screen.getByRole('button', { name: /Guardar/ }))
    expect(api.renombrarMateria).toHaveBeenCalledWith('redes', 'Redes I')

    await usuario.click(await screen.findByRole('button', { name: /Eliminar asignatura Redes/ }))
    expect(api.eliminarMateria).toHaveBeenCalledWith('redes')
  })

  it('vacía el cronograma', async () => {
    vi.mocked(api.eliminarCronograma).mockResolvedValue({} as never)
    const { usuario } = await mostrar()
    await usuario.click(screen.getByRole('button', { name: /Vaciar cronograma de Redes/ }))
    expect(api.eliminarCronograma).toHaveBeenCalledWith('redes')
    expect(await screen.findByText('No hay clases registradas en este cronograma')).toBeInTheDocument()
  })
})

describe('SilabosView · sílabos', () => {
  it('genera un borrador con IA y lo guarda', async () => {
    vi.mocked(api.generarCronograma).mockResolvedValue({
      datos: { clases: [{ tema: 'Introducción a la web' }, { tema: 'HTML' }] },
    } as never)
    vi.mocked(api.guardarSilabo).mockResolvedValue({ ruta: '/d/schedules/web_cronograma.json' } as never)
    const { usuario } = await mostrar()
    await usuario.click(screen.getByRole('button', { name: 'Web' }))
    await usuario.click(await screen.findByRole('button', { name: /Generar con IA/ }))
    expect(api.generarCronograma).toHaveBeenCalledWith('Web')
    expect(await screen.findByText('Revisa el borrador generado por IA')).toBeInTheDocument()
    expect(screen.getByText('2 clases')).toBeInTheDocument()
    await usuario.click(screen.getByRole('button', { name: /Guardar cronograma/ }))
    expect(api.guardarSilabo).toHaveBeenCalledWith('Web', [
      { tema: 'Introducción a la web' },
      { tema: 'HTML' },
    ])
  })

  it('extrae un sílabo, marca dónde termina un parcial y deja corregir', async () => {
    vi.mocked(api.extraerSilabo).mockResolvedValue({
      materia: 'Redes',
      datos: {
        clases: [
          { tema: 'OSI', semana: 1 },
          { tema: 'Subredes', semana: 2, fin_parcial: 'Parcial 1' },
        ],
      },
    } as never)
    vi.mocked(api.guardarSilabo).mockResolvedValue({ ruta: '/d/schedules/redes_cronograma.json' } as never)
    const { usuario, container } = await mostrar()
    await usuario.click(screen.getByRole('button', { name: /Subir e Importar Sílabo/ }))
    expect(screen.getByLabelText('Asignatura')).toHaveValue('Redes')
    const archivo = new File(['x'], 'SYLLABUS_Redes.pdf', { type: 'application/pdf' })
    fireEvent.change(container.querySelector('#file-upload') as HTMLInputElement, {
      target: { files: [archivo] },
    })
    expect(await screen.findByText('SYLLABUS_Redes.pdf')).toBeInTheDocument()
    await usuario.click(screen.getByRole('button', { name: /Extraer clases/ }))
    expect(api.extraerSilabo).toHaveBeenCalledWith(archivo, 'Redes')
    expect(await screen.findByText('Revisa las clases extraídas')).toBeInTheDocument()
    expect(screen.getByText('Aquí termina: Parcial 1')).toBeInTheDocument()
    await usuario.click(screen.getByRole('button', { name: 'quitar' }))
    expect(screen.queryByText(/Aquí termina/)).not.toBeInTheDocument()
    await usuario.click(screen.getByRole('button', { name: /Guardar cronograma/ }))
    expect(api.guardarSilabo).toHaveBeenCalledWith('Redes', [
      { tema: 'OSI', semana: 1 },
      { tema: 'Subredes', semana: 2, fin_parcial: '' },
    ])
  })

  it('rechaza un formato de sílabo no soportado', async () => {
    const { toast } = await import('sonner')
    const { container } = await mostrar()
    fireEvent.click(screen.getByRole('button', { name: /Subir e Importar Sílabo/ }))
    fireEvent.change(container.querySelector('#file-upload') as HTMLInputElement, {
      target: { files: [new File(['x'], 'foto.png', { type: 'image/png' })] },
    })
    expect(toast.error).toHaveBeenCalledWith('Formato no soportado', expect.anything())
    expect(screen.getByRole('button', { name: /Extraer clases/ })).toBeDisabled()
  })

  it('embebido usa la asignatura que elige el padre', async () => {
    render(<SilabosView embebido materiaActivaSlug="redes" />)
    expect(await screen.findByText('Modelo OSI')).toBeInTheDocument()
    expect(screen.queryByText('Tus asignaturas')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Subir e Importar Sílabo/ })).not.toBeInTheDocument()
  })
  it('embebido, si el padre cambia de asignatura se cierra la edición de la anterior', async () => {
    const usuario = userEvent.setup()
    const { rerender } = render(<SilabosView embebido materiaActivaSlug="redes" />)
    const fila = (await screen.findByText('Modelo OSI')).closest('tr') as HTMLElement
    await usuario.click(within(fila).getByTitle('Editar clase'))
    expect(screen.getByText('Editar Clase: Modelo OSI')).toBeInTheDocument()

    rerender(<SilabosView embebido materiaActivaSlug="web" />)
    expect(screen.getByText('Cargando clases del cronograma…')).toBeInTheDocument()
    expect(await screen.findByText('No hay clases registradas en este cronograma')).toBeInTheDocument()
    expect(screen.queryByText(/Editar Clase:/)).not.toBeInTheDocument()
  })

  it('los campos y botones de solo icono tienen nombre accesible', async () => {
    vi.mocked(api.extraerSilabo).mockResolvedValue({
      materia: 'Redes',
      datos: { clases: [{ clase: 1, tema: 'OSI', semana: '1' }] },
    } as never)
    const { usuario, container } = await mostrar()

    await usuario.click(screen.getByRole('button', { name: /Nueva asignatura/ }))
    expect(screen.getByLabelText('Nombre de la nueva asignatura')).toBeInTheDocument()
    await usuario.click(screen.getByRole('button', { name: 'Cancelar la nueva asignatura' }))

    await usuario.click(screen.getByRole('button', { name: /Añadir \/ editar parciales/ }))
    expect(screen.getByLabelText('Nombre del parcial')).toBeInTheDocument()
    expect(screen.getByLabelText('Última clase del parcial')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Quitar Parcial 1' })).toBeInTheDocument()

    await usuario.click(screen.getAllByRole('button', { name: /Añadir clase/ })[0])
    expect(screen.getByLabelText('Tema de la clase')).toBeInTheDocument()

    const fila = screen.getByText('Modelo OSI').closest('tr') as HTMLElement
    await usuario.click(within(fila).getByTitle('Editar clase'))
    expect(screen.getByLabelText('Tema')).toHaveValue('Modelo OSI')
    expect(screen.getByLabelText('Fecha')).toHaveValue('01/03/2026')
    expect(screen.getByLabelText('Contenido o Resumen')).toHaveValue('Capas')

    fireEvent.click(screen.getByRole('button', { name: /Subir e Importar Sílabo/ }))
    const archivo = screen.getByLabelText(/Archivo del sílabo/)
    expect(archivo).toBe(container.querySelector('#file-upload'))
    fireEvent.change(archivo, { target: { files: [new File(['x'], 'redes.md')] } })
    await usuario.click(screen.getByRole('button', { name: /Extraer clases/ }))
    expect(await screen.findByLabelText('Tema de la clase 1')).toHaveValue('OSI')
    expect(screen.getByLabelText('Semana de la clase 1')).toHaveValue('1')
    expect(screen.getByRole('button', { name: 'Quitar la clase 1' })).toBeInTheDocument()
  })

  it('pregunta antes de reemplazar un cronograma que ya tiene clases', async () => {
    // Hallazgo NOV-02 de la ronda con navegador: se perdían las clases completadas sin aviso
    vi.mocked(api.extraerSilabo).mockResolvedValue({
      materia: 'Redes',
      datos: { clases: [{ tema: 'OSI' }] },
    } as never)
    vi.mocked(api.guardarSilabo).mockResolvedValue({ ruta: 'redes_cronograma.json' } as never)
    vi.mocked(window.confirm).mockReturnValue(false)
    const { usuario, container } = await mostrar()
    await usuario.click(screen.getByRole('button', { name: /Subir e Importar Sílabo/ }))
    fireEvent.change(container.querySelector('#file-upload') as HTMLInputElement, {
      target: { files: [new File(['x'], 'redes.md')] },
    })
    await usuario.click(screen.getByRole('button', { name: /Extraer clases/ }))
    await usuario.click(await screen.findByRole('button', { name: /Guardar cronograma/ }))

    await waitFor(() => expect(window.confirm).toHaveBeenCalled())
    expect(vi.mocked(window.confirm).mock.calls[0][0]).toMatch(/«Redes» ya tiene 2 clases/)
    expect(api.guardarSilabo).not.toHaveBeenCalled() // dijo que no: nada cambia
    expect(screen.getByText('Revisa las clases extraídas')).toBeInTheDocument()

    vi.mocked(window.confirm).mockReturnValue(true)
    await usuario.click(screen.getByRole('button', { name: /Guardar cronograma/ }))
    await waitFor(() => expect(api.guardarSilabo).toHaveBeenCalledWith('Redes', [{ tema: 'OSI' }]))
  })

  it('no pregunta si la asignatura aún no tiene clases', async () => {
    vi.mocked(api.generarCronograma).mockResolvedValue({ datos: { clases: [{ tema: 'Intro' }] } } as never)
    vi.mocked(api.guardarSilabo).mockResolvedValue({ ruta: 'web_cronograma.json' } as never)
    const { usuario } = await mostrar()
    await usuario.click(screen.getByRole('button', { name: 'Web' }))
    await usuario.click(await screen.findByRole('button', { name: /Generar con IA/ }))
    await usuario.click(await screen.findByRole('button', { name: /Guardar cronograma/ }))
    await waitFor(() => expect(api.guardarSilabo).toHaveBeenCalledWith('Web', [{ tema: 'Intro' }]))
    expect(window.confirm).not.toHaveBeenCalled()
  })
})
