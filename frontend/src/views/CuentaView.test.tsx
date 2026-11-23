// @vitest-environment jsdom
import '@/test/preparar'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { api } from '@/api/client'
import { SesionContext } from '@/hooks/useSesion'
import { UsuariosView } from './CuentaView'

vi.mock('@/api/client', () => ({
  api: {
    getUsuarios: vi.fn(),
    getActividad: vi.fn(),
    getCuotasIA: vi.fn(),
    guardarCuotasIA: vi.fn(),
    crearUsuario: vi.fn(),
    actualizarUsuario: vi.fn(),
  },
}))

vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn(), info: vi.fn() } }))

const SESION_ADMIN = {
  autenticacion: true,
  usuario: { id: 'u1', correo: 'admin@ejemplo.com', nombre: 'Admin', es_admin: true },
  registro: 'cerrado' as const,
  salir: vi.fn(),
  recargar: vi.fn(),
}

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(api.getUsuarios).mockResolvedValue({ usuarios: [] })
  vi.mocked(api.getActividad).mockResolvedValue({ dias: [] })
  vi.mocked(api.getCuotasIA).mockResolvedValue({ usuario: 100, admin: 500, maximo: 2000 })
  vi.mocked(api.guardarCuotasIA).mockResolvedValue({ usuario: 150, admin: 800, maximo: 2000 })
})

describe('UsuariosView · cuotas diarias de IA', () => {
  it('carga las cuotas, valida el tope de seguridad y guarda nuevos límites', async () => {
    const usuario = userEvent.setup()
    render(
      <MemoryRouter>
        <SesionContext.Provider value={SESION_ADMIN}>
          <UsuariosView />
        </SesionContext.Provider>
      </MemoryRouter>
    )

    const inputUsuario = (await screen.findByLabelText('Límite diario para usuarios')) as HTMLInputElement
    const inputAdmin = screen.getByLabelText('Límite diario para administradores') as HTMLInputElement
    expect(inputUsuario.value).toBe('100')
    expect(inputAdmin.value).toBe('500')

    // Superar el tope máximo muestra aviso sin llamar al servidor
    await usuario.clear(inputAdmin)
    await usuario.type(inputAdmin, '2500')
    await usuario.click(screen.getByRole('button', { name: 'Guardar cuotas' }))
    expect(await screen.findByText(/entre 1 y 2000/)).toBeInTheDocument()
    expect(api.guardarCuotasIA).not.toHaveBeenCalled()

    // Valores válidos sí se guardan
    await usuario.clear(inputUsuario)
    await usuario.type(inputUsuario, '150')
    await usuario.clear(inputAdmin)
    await usuario.type(inputAdmin, '800')
    await usuario.click(screen.getByRole('button', { name: 'Guardar cuotas' }))

    await waitFor(() =>
      expect(api.guardarCuotasIA).toHaveBeenCalledWith({ usuario: 150, admin: 800 })
    )
  })
})
