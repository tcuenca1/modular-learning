// @vitest-environment jsdom
import '@/test/preparar'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { api } from '@/api/client'
import type { SesionTutoriaResponse } from '@/api/types'
import { SesionContext } from '@/hooks/useSesion'
import { CLAVE_TUTORIA } from '@/lib/tutoriaGuardada'
import { SesionesAbiertas } from './ActividadCuentas'
import { BienvenidaView } from './BienvenidaView'
import { TutoriaView } from './TutoriaView'

vi.mock('@/api/client', () => ({
  api: {
    getSesiones: vi.fn(),
    cerrarSesion: vi.fn(),
    cerrarOtrasSesiones: vi.fn(),
    getMaterias: vi.fn(),
    getProximasClases: vi.fn(),
  },
  avisarSesionExpirada: vi.fn(),
}))

vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }))

// ----------------------------------------------------------------------------- portada
describe('BienvenidaView', () => {
  it('con registro abierto ofrece crear cuenta', () => {
    render(
      <MemoryRouter>
        <BienvenidaView registro />
      </MemoryRouter>
    )
    const enlaces = screen.getAllByRole('link', { name: /Crear cuenta gratis/ })
    expect(enlaces[0]).toHaveAttribute('href', '/entrar?crear=1')
    expect(screen.queryByText(/Pídela a quien administra/)).not.toBeInTheDocument()
  })

  it('sin registro solo deja iniciar sesión y dice a quién pedir la cuenta', () => {
    render(
      <MemoryRouter>
        <BienvenidaView />
      </MemoryRouter>
    )
    expect(screen.queryByRole('link', { name: /Crear cuenta/ })).not.toBeInTheDocument()
    expect(screen.getByText(/Pídela a quien administra/)).toBeInTheDocument()
  })

  it('las pestañas de capturas cambian la imagen', async () => {
    const usuario = userEvent.setup()
    render(
      <MemoryRouter>
        <BienvenidaView />
      </MemoryRouter>
    )
    const pestanas = screen.getByRole('group', { name: 'Pantallas de la aplicación' })
    await usuario.click(within(pestanas).getByRole('button', { name: 'Calendario' }))
    expect(within(pestanas).getByRole('button', { name: 'Calendario' })).toHaveAttribute(
      'aria-pressed',
      'true'
    )
    const imagenes = screen.getAllByRole('img', { name: /Calendario del mes/ })
    expect(imagenes.map((i) => i.getAttribute('src'))).toEqual([
      '/portada/calendario-claro.png',
      '/portada/calendario.png',
    ])
  })
})

// ----------------------------------------------------------------------------- sesiones abiertas
describe('SesionesAbiertas', () => {
  const SESIONES = [
    { id: 'a', creada: '2026-11-17T10:00:00+00:00', agente: 'Chrome en Windows', actual: true },
    { id: 'b', creada: '2026-11-16T10:00:00+00:00', agente: 'Safari en iPhone', actual: false },
    { id: 'c', creada: '2026-11-15T10:00:00+00:00', agente: 'Firefox en Linux', actual: false },
  ]

  it('lista las sesiones, marca la actual y cierra una', async () => {
    vi.mocked(api.getSesiones).mockResolvedValue({ sesiones: SESIONES })
    vi.mocked(api.cerrarSesion).mockResolvedValue({ ok: true })
    const usuario = userEvent.setup()
    render(<SesionesAbiertas />)

    expect(await screen.findByText('Safari en iPhone')).toBeInTheDocument()
    expect(screen.getByText('Esta sesión')).toBeInTheDocument()
    // La actual no tiene botón «Cerrar»: solo las otras dos
    const botones = screen.getAllByRole('button', { name: 'Cerrar' })
    expect(botones).toHaveLength(2)

    await usuario.click(botones[0])
    expect(api.cerrarSesion).toHaveBeenCalledWith('b')
    expect(screen.queryByText('Safari en iPhone')).not.toBeInTheDocument()
  })

  it('cierra las demás de una vez', async () => {
    vi.mocked(api.getSesiones).mockResolvedValue({ sesiones: SESIONES })
    vi.mocked(api.cerrarOtrasSesiones).mockResolvedValue({ cerradas: 2 })
    const usuario = userEvent.setup()
    render(<SesionesAbiertas />)

    await usuario.click(await screen.findByRole('button', { name: 'Cerrar las demás sesiones' }))
    expect(api.cerrarOtrasSesiones).toHaveBeenCalled()
    expect(screen.queryByText('Firefox en Linux')).not.toBeInTheDocument()
    expect(screen.getByText('Chrome en Windows')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Cerrar las demás sesiones' })).not.toBeInTheDocument()
  })
})

// ----------------------------------------------------------------------------- tutoría retomada
describe('TutoriaView al volver a la pantalla', () => {
  const SESION = {
    sesion_id: 's1',
    materia: 'Redes',
    tema: 'Enrutamiento BGP',
    nivel_profundidad: 'INTERMEDIO',
    pasos: [
      { titulo: 'Qué es BGP', descripcion: 'Visión general' },
      { titulo: 'Sesiones', descripcion: 'eBGP e iBGP' },
    ],
    materiales_asociados: [],
    subtemas_adicionales: [],
  } as unknown as SesionTutoriaResponse

  function guardar(cuenta: string) {
    sessionStorage.setItem(
      CLAVE_TUTORIA,
      JSON.stringify({
        cuenta,
        sesion: SESION,
        pasoActual: 0,
        explicaciones: { 0: 'BGP une los **sistemas autónomos**.' },
        pasosCompletados: [0],
        dudasPorPaso: { 0: [{ duda: '¿Usa TCP?', respuesta: 'Sí, el puerto 179.' }] },
      })
    )
  }

  function mostrar(ruta: string, cuenta: string) {
    vi.mocked(api.getMaterias).mockResolvedValue({ materias: ['Redes'] } as never)
    vi.mocked(api.getProximasClases).mockResolvedValue({ clases: [] } as never)
    const sesion = {
      autenticacion: true,
      usuario: { id: cuenta, correo: 'a@b.co', nombre: 'Ana', es_admin: false },
      registro: 'cerrado' as const,
      salir: async () => {},
    }
    render(
      <SesionContext.Provider value={sesion}>
        <MemoryRouter initialEntries={[ruta]}>
          <TutoriaView />
        </MemoryRouter>
      </SesionContext.Provider>
    )
  }

  it('recupera la explicación y las dudas sin volver a pedirlas', async () => {
    guardar('ana1')
    mostrar('/estudiar', 'ana1')
    expect(await screen.findByRole('heading', { name: 'Enrutamiento BGP' })).toBeInTheDocument()
    expect(screen.getByText('sistemas autónomos')).toBeInTheDocument()
    expect(screen.getByText('Sí, el puerto 179.')).toBeInTheDocument()
  })

  it('con un enlace a otro tema ofrece retomar o descartar', async () => {
    guardar('ana1')
    const usuario = userEvent.setup()
    mostrar('/estudiar?tema=OSPF', 'ana1')
    expect(await screen.findByText(/Tienes una tutoría sin terminar/)).toBeInTheDocument()
    await usuario.click(screen.getByRole('button', { name: 'Descartar' }))
    expect(screen.queryByText(/Tienes una tutoría sin terminar/)).not.toBeInTheDocument()
    expect(sessionStorage.getItem(CLAVE_TUTORIA)).toBeNull()
  })

  it('no muestra la tutoría de otra cuenta', async () => {
    guardar('ana1')
    mostrar('/estudiar', 'luis2')
    expect(await screen.findByRole('heading', { name: 'Tutoría' })).toBeInTheDocument()
    expect(screen.queryByText('Enrutamiento BGP')).not.toBeInTheDocument()
  })
})
