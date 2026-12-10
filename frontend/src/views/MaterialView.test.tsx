// @vitest-environment jsdom
import '@/test/preparar'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { toast } from 'sonner'
import { beforeEach, describe, expect, it, onTestFinished, vi } from 'vitest'
import { api } from '@/api/client'
import type { ProyectoCandidato, ProyectoInfo } from '@/api/types'
import { ErrorAPI } from '@/lib/errores'
import { MaterialView } from './MaterialView'

vi.mock('@/api/client', () => ({
  api: {
    getConfig: vi.fn(),
    getMaterias: vi.fn(),
    getMaterialesRegistrados: vi.fn(),
    getNotasMarkdown: vi.fn(),
    leerNotaMarkdown: vi.fn(),
    exportarNotasZip: vi.fn(),
    getProyectos: vi.fn(),
    escanearProyectos: vi.fn(),
    getEstadoProyecto: vi.fn(),
    escanearMaterial: vi.fn(),
    ingestarArchivo: vi.fn(),
    eliminarMaterial: vi.fn(),
    ingestarProyecto: vi.fn(),
    vincularProyecto: vi.fn(),
    actualizarProyecto: vi.fn(),
    eliminarProyecto: vi.fn(),
    vaciarMateriales: vi.fn(),
  },
}))

vi.mock('sonner', () => ({
  toast: { success: vi.fn(), error: vi.fn(), info: vi.fn(), warning: vi.fn() },
}))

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
  vi.mocked(api.getConfig).mockResolvedValue({
    configurado: true,
    carpeta_material: '',
    ruta_obsidian: '',
    modo_local: true,
  })
  vi.mocked(api.getMaterias).mockResolvedValue({ materias: ['Redes', 'Web'] })
  vi.mocked(api.getMaterialesRegistrados).mockResolvedValue({
    materiales: [
      { archivo: 'subredes.pdf', materia: 'Redes', fecha: '', tipo: 'lectura', nota: '/v/Redes/subredes.md' },
      { archivo: 'html.pdf', materia: 'Web', fecha: '' },
    ],
  })
  vi.mocked(api.getNotasMarkdown).mockResolvedValue({ notas: [] })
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
    await usuario.click(within(fila).getByTitle('Desvincular y eliminar nota'))
    expect(api.eliminarMaterial).toHaveBeenCalledWith('subredes.pdf', true)
    await waitFor(() => expect(screen.queryByText('subredes.pdf')).not.toBeInTheDocument())
    expect(screen.getByText('html.pdf')).toBeInTheDocument()
  })

  it('sube varios archivos a la asignatura activa sin selector duplicado', async () => {
    vi.mocked(api.ingestarArchivo)
      .mockResolvedValueOnce({
        archivo: 'tema1.pdf',
        materia: 'Redes',
        tipo: 'actividad',
        ruta_salida: '/v/Redes/tema1.md',
        contenido_md: '',
        alineacion: { clase_asignada: 3, peso_afinidad: 80 },
      })
      .mockResolvedValueOnce({
        archivo: 'tema2.md',
        materia: 'Redes',
        tipo: 'actividad',
        ruta_salida: '/v/Redes/tema2.md',
        contenido_md: '',
        alineacion: { clase_asignada: 4, peso_afinidad: 90 },
      })
    const usuario = userEvent.setup()
    const { container } = render(<MaterialView embebido materiaFiltro="Redes" />)
    await screen.findByText('subredes.pdf')

    // Existen los selectores de Tipo y Alcance (sin selector duplicado de asignatura)
    const selectores = screen.getAllByRole('combobox')
    expect(selectores).toHaveLength(2)
    await usuario.selectOptions(screen.getByLabelText(/Tipo:/i), 'actividad')

    const f1 = new File(['a'], 'tema1.pdf', { type: 'application/pdf' })
    const f2 = new File(['b'], 'tema2.md', { type: 'text/markdown' })
    const f3 = new File(['c'], 'descartar.txt', { type: 'text/plain' })
    const inputArchivos = container.querySelector('#upload-material-files') as HTMLInputElement
    await usuario.upload(inputArchivos, [f1, f2, f3])

    expect(screen.getByText('tema1.pdf')).toBeInTheDocument()
    expect(screen.getByText('tema2.md')).toBeInTheDocument()
    expect(screen.getByText('descartar.txt')).toBeInTheDocument()

    // Quitar uno antes de subir
    await usuario.click(screen.getByRole('button', { name: 'Quitar descartar.txt' }))
    expect(screen.queryByText('descartar.txt')).not.toBeInTheDocument()

    const botonSubir = screen.getByRole('button', { name: /Convertir en notas \(2\)/ })
    expect(botonSubir).toBeEnabled()
    await usuario.click(botonSubir)

    await waitFor(() => expect(api.ingestarArchivo).toHaveBeenCalledTimes(2))
    expect(api.ingestarArchivo).toHaveBeenNthCalledWith(1, f1, 'Redes', 'actividad', {
      alcance: 'automatico',
    })
    expect(api.ingestarArchivo).toHaveBeenNthCalledWith(2, f2, 'Redes', 'actividad', {
      alcance: 'automatico',
    })
    expect(await screen.findByText(/Clase 3 \(80%\)/)).toBeInTheDocument()
    expect(await screen.findByText(/Clase 4 \(90%\)/)).toBeInTheDocument()
  })

  it('permite ver notas de material y resúmenes de tutoría en el visor Markdown', async () => {
    vi.mocked(api.getNotasMarkdown).mockResolvedValue({
      notas: [
        {
          id: 'redes/tutoria/OSPF.md',
          titulo: 'Enrutamiento OSPF',
          archivo: 'OSPF.md',
          materia: 'Redes',
          tipo: 'tutoria',
          fecha: '2026-11-23T10:00:00+00:00',
        },
      ],
    })
    vi.mocked(api.leerNotaMarkdown).mockResolvedValueOnce({
      id: 'redes/material/subredes.md',
      titulo: 'subredes',
      archivo: 'subredes.md',
      materia: 'Redes',
      tipo: 'material',
      fecha: '',
      contenido: '# Apuntes de subredes\nContenido persistido.',
    })
    const usuario = userEvent.setup()
    render(<MaterialView embebido materiaFiltro="Redes" />)

    expect(await screen.findByText('Notas de tutoría (1)')).toBeInTheDocument()
    expect(screen.getByText('Enrutamiento OSPF')).toBeInTheDocument()

    await usuario.click(screen.getByRole('button', { name: 'Ver nota de subredes.pdf' }))
    expect(api.leerNotaMarkdown).toHaveBeenCalledWith({ ruta: '/v/Redes/subredes.md' })
    expect(await screen.findByRole('dialog')).toBeInTheDocument()
    expect(screen.getByText('Contenido persistido.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Descargar \.md/ })).toBeInTheDocument()

    await usuario.click(screen.getByRole('button', { name: 'Cerrar nota' }))
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('ante un duplicado (409) muestra aviso y permite subir de todas formas', async () => {
    const original = api.ingestarArchivo
    let intentos = 0
    api.ingestarArchivo = async (_archivo, _materia, _tipo, opciones) => {
      intentos++
      if (!opciones?.forzar) {
        throw new ErrorAPI(409, 'Este archivo coincide en un 95 % con «subredes.pdf».')
      }
      return {
        archivo: 'copia.pdf',
        materia: 'Redes',
        tipo: 'material_complementario',
        ruta_salida: '/v/Redes/copia.md',
        contenido_md: '',
        alineacion: { clase_asignada: 2, peso_afinidad: 88 },
      }
    }
    onTestFinished(() => {
      api.ingestarArchivo = original
    })

    const usuario = userEvent.setup()
    const { container } = render(<MaterialView embebido materiaFiltro="Redes" />)
    await screen.findByText('subredes.pdf')

    const archivo = new File(['x'], 'copia.pdf', { type: 'application/pdf' })
    await usuario.upload(container.querySelector('#upload-material-files') as HTMLInputElement, archivo)
    await usuario.click(screen.getByRole('button', { name: /Convertir en nota/ }))

    expect(await screen.findByText('Duplicado')).toBeInTheDocument()
    expect(screen.getByText(/coincide en un 95 %/)).toBeInTheDocument()

    await usuario.click(screen.getByRole('button', { name: 'Subir de todas formas' }))
    expect(await screen.findByText(/Clase 2 \(88%\)/)).toBeInTheDocument()
    expect(intentos).toBe(2)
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

  it('en modo web puro no escanea carpetas ni proyectos y permite exportar notas (.zip)', async () => {
    vi.mocked(api.getConfig).mockResolvedValue({
      configurado: true,
      carpeta_material: '',
      ruta_obsidian: '',
      modo_local: false,
    })
    vi.mocked(api.exportarNotasZip).mockResolvedValue({
      blob: new Blob(['zip'], { type: 'application/zip' }),
      filename: 'notas-modular-learning.zip',
    })
    const crearUrl = vi.fn(() => 'blob:test')
    const revocarUrl = vi.fn()
    Object.defineProperty(URL, 'createObjectURL', { value: crearUrl, writable: true })
    Object.defineProperty(URL, 'revokeObjectURL', { value: revocarUrl, writable: true })

    const usuario = userEvent.setup()
    render(<MaterialView embebido />)
    expect(await screen.findByText('subredes.pdf')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Revisar carpetas/ })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Proyectos de Asignatura/ })).not.toBeInTheDocument()
    expect(api.getProyectos).not.toHaveBeenCalled()
    expect(api.escanearProyectos).not.toHaveBeenCalled()

    await usuario.click(screen.getByRole('button', { name: /Exportar notas \(\.zip\)/ }))
    expect(api.exportarNotasZip).toHaveBeenCalledWith(undefined)
    await waitFor(() => expect(toast.success).toHaveBeenCalledWith('Notas exportadas', expect.anything()))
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
    const filaTienda = screen.getByText('Tienda').closest('tr') as HTMLElement
    expect(await screen.findByText('Cambios detectados')).toBeInTheDocument()
    expect(within(filaTienda).getByText('1er Parcial')).toBeInTheDocument()
    expect(within(filaTienda).getByText('12 archivos')).toBeInTheDocument()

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

  it('permite vincular cualquier carpeta externa a una asignatura', async () => {
    vi.mocked(api.vincularProyecto).mockResolvedValue({
      ok: true,
      proyecto: { ...PROYECTO, id: 'p3', nombre: 'Lab OSPF', tipo: 'redes' },
    })
    const usuario = userEvent.setup()
    render(<MaterialView embebido modo="proyectos" materiaFiltro="Redes" />)
    const inputRuta = await screen.findByLabelText(/Carpeta en tu equipo/i)
    await usuario.type(inputRuta, 'D:/Repos/lab-ospf')
    await usuario.type(screen.getByLabelText(/Nombre \(opcional\)/i), 'Lab OSPF')
    await usuario.click(screen.getByRole('button', { name: /^Vincular$/ }))

    expect(api.vincularProyecto).toHaveBeenCalledWith({
      materia: 'Redes',
      nombre: 'Lab OSPF',
      parcial: 'general',
      ruta: 'D:/Repos/lab-ospf',
    })
  })
})
