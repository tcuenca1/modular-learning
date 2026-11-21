// @vitest-environment jsdom
import '@/test/preparar'
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { toast } from 'sonner'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { api } from '@/api/client'
import type { ProyectoCandidato, ProyectoInfo } from '@/api/types'
import { MaterialView } from './MaterialView'

vi.mock('@/api/client', () => ({
  api: {
    getConfig: vi.fn(),
    getMaterias: vi.fn(),
    getMaterialesRegistrados: vi.fn(),
    getProyectos: vi.fn(),
    escanearProyectos: vi.fn(),
    getEstadoProyecto: vi.fn(),
    escanearMaterial: vi.fn(),
    ingestarArchivo: vi.fn(),
    eliminarMaterial: vi.fn(),
    ingestarProyecto: vi.fn(),
    actualizarProyecto: vi.fn(),
    eliminarProyecto: vi.fn(),
    vaciarMateriales: vi.fn(),
  },
}))

vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn(), info: vi.fn() } }))

// El flujo de eventos se controla desde el test
const flujo = { isStreaming: false, events: [] as unknown[], startStream: vi.fn(), stopStream: vi.fn() }
vi.mock('@/hooks/useEventStream', () => ({
  useEventStream: () => ({ ...flujo, clearEvents: vi.fn(), latestEvent: null, error: null }),
}))

const PROYECTO: ProyectoInfo = {
  id: 'p1',
  nombre: 'Tienda',
  materia: 'Web',
  parcial: 'primer_parcial',
  tipo: 'software',
  ruta_origen: '/m/Web/PROYECTOS/Tienda',
  ruta_nota_obsidian: '/v/Web/Proyectos/Tienda.md',
  fecha_analisis: '2026-11-20T10:00:00',
  mtime_archivos: 1,
  total_archivos: 12,
  hash_estado: 'h',
}
const CANDIDATO: ProyectoCandidato = {
  materia: 'Web',
  parcial: 'general',
  nombre: 'Blog',
  ruta: '/m/Web/PROYECTO/Blog',
  tipo: 'software',
}

beforeEach(() => {
  vi.clearAllMocks()
  flujo.isStreaming = false
  flujo.events = []
  vi.mocked(api.getConfig).mockResolvedValue({ configurado: true, carpeta_material: '', ruta_obsidian: '' })
  vi.mocked(api.getMaterias).mockResolvedValue({ materias: ['Redes', 'Web'] })
  vi.mocked(api.getMaterialesRegistrados).mockResolvedValue({
    materiales: [
      { archivo: 'subredes.pdf', materia: 'Redes', fecha: '', tipo: 'lectura', nota: '/v/Redes/subredes.md' },
      { archivo: 'html.pdf', materia: 'Web', fecha: '' },
    ],
  })
  vi.mocked(api.getProyectos).mockResolvedValue({ proyectos: [PROYECTO] })
  vi.mocked(api.escanearProyectos).mockResolvedValue({ candidatos: [CANDIDATO] })
  vi.mocked(api.getEstadoProyecto).mockResolvedValue({ existe: true, estado: 'cambios_detectados' })
  vi.spyOn(window, 'confirm').mockReturnValue(true)
})

describe('MaterialView · materiales', () => {
  it('lista los materiales y filtra por asignatura', async () => {
    render(<MaterialView embebido materiaFiltro="Redes" />)
    expect(await screen.findByText('subredes.pdf')).toBeInTheDocument()
    expect(screen.queryByText('html.pdf')).not.toBeInTheDocument()
    expect(screen.getByText('subredes.md')).toBeInTheDocument() // solo el último tramo de la ruta
    expect(screen.getByText('Materiales convertidos en notas (1)')).toBeInTheDocument()
  })

  it('filtra por asignatura aunque el registro guarde el slug (varias palabras, tildes)', async () => {
    vi.mocked(api.getMaterialesRegistrados).mockResolvedValue({
      materiales: [
        { archivo: 'capas.pdf', materia: 'arquitectura-de-software', fecha: '' },
        { archivo: 'otro.pdf', materia: 'redes', fecha: '' },
      ],
    })
    vi.mocked(api.getProyectos).mockResolvedValue({
      proyectos: [{ ...PROYECTO, materia: 'arquitectura-de-software' }],
    })
    vi.mocked(api.escanearProyectos).mockResolvedValue({ candidatos: [] })
    const { unmount } = render(<MaterialView embebido materiaFiltro="Arquitectura de Software" />)
    expect(await screen.findByText('capas.pdf')).toBeInTheDocument()
    expect(screen.queryByText('otro.pdf')).not.toBeInTheDocument()
    unmount()
    render(<MaterialView embebido modo="proyectos" materiaFiltro="Arquitectura de Sóftware" />)
    expect(await screen.findByText('Tienda')).toBeInTheDocument()
  })

  it('desvincula un material tras confirmar', async () => {
    vi.mocked(api.eliminarMaterial).mockResolvedValue({} as never)
    const usuario = userEvent.setup()
    render(<MaterialView embebido />)
    await screen.findByText('subredes.pdf')
    const fila = screen.getByText('subredes.pdf').closest('tr') as HTMLElement
    await usuario.click(within(fila).getByTitle('Desvincular y eliminar nota en Obsidian'))
    expect(api.eliminarMaterial).toHaveBeenCalledWith('subredes.pdf', true)
    await waitFor(() => expect(screen.queryByText('subredes.pdf')).not.toBeInTheDocument())
    expect(screen.getByText('html.pdf')).toBeInTheDocument()
  })

  it('la subida parte de la asignatura elegida, no de la primera del catálogo', async () => {
    // Hallazgo NOV-01 de la ronda con navegador: la nota acababa en otra asignatura
    vi.mocked(api.ingestarArchivo).mockResolvedValue({
      archivo: 'nuevo.md',
      materia: 'Web',
      tipo: 'actividad',
      ruta_salida: '/v/Web/nuevo.md',
      contenido_md: '',
      alineacion: { clase_asignada: 0, peso_afinidad: 0 },
    })
    const usuario = userEvent.setup()
    const { container } = render(<MaterialView embebido materiaFiltro="Web" />)
    await screen.findByText('html.pdf')
    await usuario.click(screen.getByRole('button', { name: /Subir un archivo/ }))
    const formulario = container.querySelector('form') as HTMLFormElement
    expect(within(formulario).getByLabelText('Asignatura')).toHaveValue('Web')
    fireEvent.change(within(formulario).getByLabelText(/Archivo/), {
      target: { files: [new File(['# Apuntes'], 'nuevo.md')] },
    })
    fireEvent.submit(formulario)
    await waitFor(() => expect(api.ingestarArchivo).toHaveBeenCalled())
    expect(vi.mocked(api.ingestarArchivo).mock.calls[0][1]).toBe('Web')
    await waitFor(() =>
      expect(toast.success).toHaveBeenCalledWith('Nota creada en Web', expect.anything())
    )
  })

  it('sube un archivo suelto y muestra a qué clase se asignó', async () => {
    vi.mocked(api.ingestarArchivo).mockResolvedValue({
      archivo: 'nuevo.pdf',
      materia: 'Redes',
      tipo: 'actividad',
      ruta_salida: '/v/Redes/nuevo.md',
      contenido_md: '',
      alineacion: { clase_asignada: 3, peso_afinidad: 80 },
    })
    const usuario = userEvent.setup()
    const { container } = render(<MaterialView embebido />)
    await screen.findByText('subredes.pdf')
    await usuario.click(screen.getByRole('button', { name: /Subir un archivo/ }))
    const formulario = container.querySelector('form') as HTMLFormElement
    const [selectMateria, selectTipo] = within(formulario).getAllByRole('combobox')
    // Cada campo tiene su etiqueta asociada (lector de pantalla)
    expect(within(formulario).getByLabelText('Asignatura')).toBe(selectMateria)
    expect(within(formulario).getByLabelText('Tipo')).toBe(selectTipo)
    expect(within(formulario).getByLabelText(/Archivo/)).toHaveAttribute('type', 'file')
    await usuario.selectOptions(selectMateria, 'Redes')
    await usuario.selectOptions(selectTipo, 'actividad')
    const archivo = new File(['x'], 'nuevo.pdf', { type: 'application/pdf' })
    await usuario.upload(formulario.querySelector('input[type=file]') as HTMLInputElement, archivo)
    // jsdom no da por lleno un <input type=file required>: se envía el formulario directamente
    expect(within(formulario).getByRole('button', { name: /Convertir en nota/ })).toBeEnabled()
    fireEvent.submit(formulario)
    expect(api.ingestarArchivo).toHaveBeenCalledWith(archivo, 'Redes', 'actividad')
    expect(await screen.findByText(/Material convertido en nota: nuevo.pdf/)).toBeInTheDocument()
    expect(screen.getByText('nuevo.md')).toBeInTheDocument()
  })

  it('revisa las carpetas y muestra lo encontrado', async () => {
    vi.mocked(api.escanearMaterial).mockResolvedValue({
      escaneos: [
        { materia: 'Redes', existe: true, total: 5, omitidos: 2, no_soportados: 1, pendientes: ['a.pdf', 'b.pdf'] },
      ],
    })
    const usuario = userEvent.setup()
    render(<MaterialView embebido />)
    await screen.findByText('subredes.pdf')
    await usuario.click(screen.getByRole('button', { name: /Revisar carpetas/ }))
    expect(await screen.findByText('2 nuevos')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Procesar \(2\)/ })).toBeInTheDocument()
    await usuario.click(screen.getByRole('button', { name: /Procesar \(2\)/ }))
    expect(flujo.startStream).toHaveBeenCalledWith({ materia: '__todas__' })
  })

  it('en la nube avisa y no escanea carpetas del servidor', async () => {
    vi.mocked(api.getConfig).mockResolvedValue({
      configurado: true,
      carpeta_material: '',
      ruta_obsidian: '',
      en_nube: true,
    })
    render(<MaterialView embebido />)
    expect(await screen.findByText('Despliegue en la nube')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Revisar carpetas/ })).not.toBeInTheDocument()
    await waitFor(() => expect(api.getProyectos).toHaveBeenCalled())
    expect(api.escanearProyectos).not.toHaveBeenCalled()
  })

  it('vacía todo el material tras confirmar', async () => {
    vi.mocked(api.vaciarMateriales).mockResolvedValue({
      resultado: { total_materiales_eliminados: 2, total_proyectos_eliminados: 1, notas_obsidian_borradas: 3 },
    } as never)
    vi.mocked(api.escanearMaterial).mockResolvedValue({ escaneos: [] })
    const usuario = userEvent.setup()
    render(<MaterialView embebido />)
    await screen.findByText('subredes.pdf')
    await usuario.click(screen.getByRole('button', { name: /Vaciar todo el material/ }))
    expect(api.vaciarMateriales).toHaveBeenCalledWith(true)
    await waitFor(() => expect(toast.success).toHaveBeenCalledWith('Vaciado completado', expect.anything()))
  })
})

describe('MaterialView · proyectos', () => {
  it('muestra candidatos y fichas con cambios, y convierte un candidato', async () => {
    vi.mocked(api.ingestarProyecto).mockResolvedValue({ proyecto: { ...PROYECTO, id: 'p2', nombre: 'Blog' } } as never)
    const usuario = userEvent.setup()
    render(<MaterialView embebido modo="proyectos" />)
    expect(await screen.findByText('Proyectos detectados en carpeta (1 pendientes)')).toBeInTheDocument()
    expect(screen.getAllByText('Blog')).toHaveLength(2) // nombre y última parte de la ruta
    expect(screen.getByText('Tienda')).toBeInTheDocument()
    expect(await screen.findByText('Cambios detectados')).toBeInTheDocument()
    expect(screen.getByText('1er Parcial')).toBeInTheDocument()
    expect(screen.getByText('12 archivos')).toBeInTheDocument()

    await usuario.click(screen.getByRole('button', { name: /Convertir en nota/ }))
    expect(api.ingestarProyecto).toHaveBeenCalledWith({
      materia: 'Web',
      nombre: 'Blog',
      parcial: 'general',
      ruta: '/m/Web/PROYECTO/Blog',
      tipo: 'software',
    })
  })

  it('actualiza y desvincula una ficha', async () => {
    vi.mocked(api.actualizarProyecto).mockResolvedValue({} as never)
    vi.mocked(api.eliminarProyecto).mockResolvedValue({} as never)
    const usuario = userEvent.setup()
    render(<MaterialView embebido modo="proyectos" />)
    const fila = (await screen.findByText('Tienda')).closest('tr') as HTMLElement
    await usuario.click(within(fila).getByRole('button', { name: /Actualizar/ }))
    expect(api.actualizarProyecto).toHaveBeenCalledWith('p1')
    await usuario.click(within(fila).getByTitle('Desvincular proyecto del registro'))
    expect(api.eliminarProyecto).toHaveBeenCalledWith('p1')
    await waitFor(() => expect(screen.queryByText('Tienda')).not.toBeInTheDocument())
  })

  it('sin modo fijo, las pestañas cambian de panel y cuentan pendientes', async () => {
    const usuario = userEvent.setup()
    render(<MaterialView embebido />)
    await screen.findByText('subredes.pdf')
    const pestanaProyectos = screen.getByRole('button', { name: /Proyectos de Asignatura/ })
    expect(await within(pestanaProyectos).findByText('1 pendientes')).toBeInTheDocument()
    await usuario.click(pestanaProyectos)
    expect(await screen.findByText('Tienda')).toBeInTheDocument()
    expect(screen.queryByText('subredes.pdf')).not.toBeInTheDocument()
  })
})
