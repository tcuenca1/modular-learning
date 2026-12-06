// @vitest-environment jsdom
import '@/test/preparar'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { toast } from 'sonner'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { api } from '@/api/client'
import { AjustesView } from './AjustesView'
import { ConfigView } from './ConfigView'

vi.mock('@/api/client', () => ({
  api: {
    getConfig: vi.fn(),
    saveConfig: vi.fn(),
    exportarNotasZip: vi.fn(),
  },
}))

vi.mock('@/hooks/useSesion', () => ({
  useSesion: () => ({ autenticacion: false }),
}))

vi.mock('@/views/PluginsView', () => ({
  PluginsView: () => <div data-testid="plugins-stub" />,
}))

vi.mock('@/views/CuentaView', () => ({
  CuentaView: () => <div data-testid="cuenta-stub" />,
}))

vi.mock('sonner', () => ({
  toast: { success: vi.fn(), error: vi.fn(), info: vi.fn() },
}))

beforeEach(() => {
  vi.clearAllMocks()
})

describe('ConfigView y AjustesView · modo web puro vs modo local', () => {
  it('en modo web puro oculta rutas locales/Obsidian y muestra Exportar notas (.zip)', async () => {
    vi.mocked(api.getConfig).mockResolvedValue({
      configurado: true,
      carpeta_material: '',
      ruta_obsidian: '',
      modo_local: false,
      ia_configurada: true,
    })
    vi.mocked(api.exportarNotasZip).mockResolvedValue({
      blob: new Blob(['zip'], { type: 'application/zip' }),
      filename: 'notas-modular-learning.zip',
    })
    Object.defineProperty(URL, 'createObjectURL', { value: vi.fn(() => 'blob:zip'), writable: true })
    Object.defineProperty(URL, 'revokeObjectURL', { value: vi.fn(), writable: true })

    const usuario = userEvent.setup()
    render(<ConfigView />)

    expect(await screen.findByText('Exportar notas')).toBeInTheDocument()
    expect(screen.queryByLabelText(/Carpeta de material/i)).not.toBeInTheDocument()
    expect(screen.queryByLabelText(/Obsidian/i)).not.toBeInTheDocument()

    await usuario.click(screen.getByRole('button', { name: /Descargar todas las notas \(\.zip\)/i }))
    expect(api.exportarNotasZip).toHaveBeenCalledTimes(1)
    await waitFor(() => expect(toast.success).toHaveBeenCalledWith('Notas exportadas', expect.anything()))
  })

  it('en modo local muestra el formulario de carpetas y la pestaña Plugins en Ajustes', async () => {
    vi.mocked(api.getConfig).mockResolvedValue({
      configurado: true,
      carpeta_material: 'C:/Estudios',
      ruta_obsidian: 'C:/Obsidian',
      modo_local: true,
      ia_configurada: true,
    })

    render(
      <MemoryRouter>
        <AjustesView />
      </MemoryRouter>
    )

    expect(await screen.findByRole('tab', { name: /Plugins/i })).toBeInTheDocument()
    expect(await screen.findByLabelText(/Carpeta de material/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/Carpeta de notas \(Obsidian\)/i)).toBeInTheDocument()
  })

  it('en modo web puro oculta la pestaña Plugins en Ajustes incluso con ?tab=plugins', async () => {
    vi.mocked(api.getConfig).mockResolvedValue({
      configurado: true,
      carpeta_material: '',
      ruta_obsidian: '',
      modo_local: false,
      ia_configurada: true,
    })

    render(
      <MemoryRouter initialEntries={['/ajustes?tab=plugins']}>
        <AjustesView />
      </MemoryRouter>
    )

    expect(await screen.findByText('Exportar notas')).toBeInTheDocument()
    expect(screen.queryByRole('tab', { name: /Plugins/i })).not.toBeInTheDocument()
    expect(screen.queryByTestId('plugins-stub')).not.toBeInTheDocument()
  })
})
