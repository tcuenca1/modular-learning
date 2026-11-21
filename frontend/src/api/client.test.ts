import { afterEach, describe, expect, it, vi } from 'vitest'
import { api } from './client'
import { ErrorAPI } from '@/lib/errores'

function responder(estado: number, cuerpo: unknown, cabeceras: Record<string, string> = {}) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(JSON.stringify(cuerpo), { status: estado, headers: cabeceras }))
  )
}

afterEach(() => vi.unstubAllGlobals())

async function errorDe(promesa: Promise<unknown>): Promise<ErrorAPI> {
  try {
    await promesa
  } catch (e) {
    if (e instanceof ErrorAPI) return e
    throw e
  }
  throw new Error('no falló')
}

describe('cliente de la API: errores', () => {
  it('lleva el código, el motivo y la espera de Retry-After', async () => {
    responder(429, { detail: 'Demasiados intentos. Espera 30 s.' }, { 'Retry-After': '30' })
    const e = await errorDe(api.getMaterias())
    expect(e.estado).toBe(429)
    expect(e.detalle).toBe('Demasiados intentos. Espera 30 s.')
    expect(e.esperaSegundos).toBe(30)
  })

  it('resume el primer motivo de un 422 de validación', async () => {
    responder(422, { detail: [{ loc: ['query', 'materia'], msg: 'String should have at most 80 characters' }] })
    const e = await errorDe(api.getMaterias())
    expect(e.detalle).toBe('materia: String should have at most 80 characters')
  })

  it('un 500 genérico se explica en lugar de mostrar el texto del servidor', async () => {
    responder(500, { detail: 'Ocurrió un error interno. Revisa el registro del servidor.' })
    const e = await errorDe(api.getMaterias())
    expect(e.message).toMatch(/^Algo falló en el servidor/)
  })

  it('sin conexión es un ErrorAPI de estado 0', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError('Failed to fetch') }))
    const e = await errorDe(api.getMaterias())
    expect(e.estado).toBe(0)
    expect(e.message).toMatch(/^No hay conexión con el servidor/)
  })
})
