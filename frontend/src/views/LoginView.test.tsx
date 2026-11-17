// @vitest-environment jsdom
import '@/test/preparar'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, onTestFinished, vi } from 'vitest'
import { api } from '@/api/client'
import { LoginView } from './LoginView'

vi.mock('@/api/client', () => ({
  api: { login: vi.fn(), registrarse: vi.fn() },
}))

const USUARIO = { id: 'u1', correo: 'ana@correo.com', nombre: 'Ana', es_admin: false }

function mostrar(props: Partial<Parameters<typeof LoginView>[0]> = {}) {
  const alAcceder = vi.fn()
  render(
    <MemoryRouter>
      <LoginView alAcceder={alAcceder} {...props} />
    </MemoryRouter>
  )
  return { alAcceder, usuario: userEvent.setup() }
}

beforeEach(() => vi.mocked(api.login).mockReset())

describe('LoginView', () => {
  it('entra con usuario y contraseña', async () => {
    vi.mocked(api.login).mockResolvedValue({ usuario: USUARIO })
    const { alAcceder, usuario } = mostrar()
    await usuario.type(screen.getByLabelText('Correo o usuario'), ' ana@correo.com ')
    await usuario.type(screen.getByLabelText('Contraseña'), 'clave-larga-123')
    await usuario.click(screen.getByRole('button', { name: 'Entrar' }))
    expect(api.login).toHaveBeenCalledWith({ correo: 'ana@correo.com', contrasena: 'clave-larga-123' })
    expect(alAcceder).toHaveBeenCalledWith(USUARIO)
  })

  it('avisa si faltan datos sin llamar al servidor', async () => {
    const { usuario } = mostrar()
    await usuario.click(screen.getByRole('button', { name: 'Entrar' }))
    expect(screen.getByRole('alert')).toHaveTextContent('Escribe tu correo o usuario.')
    expect(api.login).not.toHaveBeenCalled()
  })

  it('muestra el error del servidor y vacía la contraseña', async () => {
    // Se rechaza con una promesa propia: un vi.fn que lanza deja en Vitest un resultado
    // rechazado sin atender y marca el test como fallido aunque la vista lo maneje
    const login = api.login
    api.login = async () => {
      throw new Error('Correo o contraseña incorrectos.')
    }
    onTestFinished(() => {
      api.login = login
    })
    const { alAcceder, usuario } = mostrar()
    await usuario.type(screen.getByLabelText('Correo o usuario'), 'ana')
    await usuario.type(screen.getByLabelText('Contraseña'), 'mala')
    await usuario.click(screen.getByRole('button', { name: 'Entrar' }))
    expect(await screen.findByText('Correo o contraseña incorrectos.')).toBeInTheDocument()
    expect(screen.getByLabelText('Contraseña')).toHaveValue('')
    expect(alAcceder).not.toHaveBeenCalled()
  })

  it('sin registro abierto no ofrece crear cuenta', () => {
    mostrar({ registro: false })
    expect(screen.queryByRole('button', { name: 'Crear cuenta' })).not.toBeInTheDocument()
  })

  it('con código de invitación lo pide y lo envía', async () => {
    vi.mocked(api.registrarse).mockResolvedValue({ usuario: USUARIO })
    const { alAcceder, usuario } = mostrar({ registro: true, registroConCodigo: true })
    await usuario.click(screen.getByRole('button', { name: 'Crear cuenta' }))
    await usuario.type(screen.getByLabelText('Nombre'), 'Ana')
    await usuario.type(screen.getByLabelText('Correo'), 'ana@correo.com')
    await usuario.type(screen.getByLabelText('Contraseña'), 'clave-larga-123')
    await usuario.type(screen.getByLabelText('Repite la contraseña'), 'clave-larga-123')

    await usuario.click(screen.getByRole('button', { name: 'Crear cuenta' }))
    expect(screen.getByRole('alert')).toHaveTextContent('Escribe el código de invitación.')

    await usuario.type(screen.getByLabelText('Código de invitación'), 'curso-2026')
    await usuario.click(screen.getByRole('button', { name: 'Crear cuenta' }))
    expect(api.registrarse).toHaveBeenCalledWith({
      correo: 'ana@correo.com',
      nombre: 'Ana',
      contrasena: 'clave-larga-123',
      codigo: 'curso-2026',
    })
    expect(alAcceder).toHaveBeenCalledWith(USUARIO)
  })

  it('crear=true abre directamente el formulario de cuenta nueva', () => {
    mostrar({ registro: true, crear: true })
    expect(screen.getByText('Crea tu cuenta')).toBeInTheDocument()
    expect(screen.getByLabelText('Repite la contraseña')).toBeInTheDocument()
  })
})
