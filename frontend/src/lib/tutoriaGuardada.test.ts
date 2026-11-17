import { describe, expect, it } from 'vitest'
import type { SesionTutoriaResponse } from '@/api/types'
import {
  borrarTutoria,
  CLAVE_TUTORIA,
  guardarTutoria,
  leerTutoria,
  soloTerminadas,
} from './tutoriaGuardada'

function almacenFalso() {
  const datos = new Map<string, string>()
  return {
    datos,
    getItem: (k: string) => datos.get(k) ?? null,
    setItem: (k: string, v: string) => void datos.set(k, v),
    removeItem: (k: string) => void datos.delete(k),
  }
}

const sesion = {
  sesion_id: 's1',
  materia: 'Redes',
  tema: 'BGP',
  nivel_profundidad: 'INTERMEDIO',
  pasos: [
    { titulo: 'Uno', descripcion: '' },
    { titulo: 'Dos', descripcion: '' },
  ],
} as unknown as SesionTutoriaResponse

const guardada = {
  cuenta: 'ana',
  sesion,
  pasoActual: 1,
  explicaciones: { 0: 'texto del paso uno' },
  pasosCompletados: [0],
  dudasPorPaso: { 0: [{ duda: '¿por qué?', respuesta: 'porque sí' }] },
}

describe('tutoría guardada', () => {
  it('se recupera tal cual para la misma cuenta', () => {
    const a = almacenFalso()
    guardarTutoria(guardada, a)
    expect(leerTutoria('ana', a)).toEqual(guardada)
  })

  it('no se muestra a otra cuenta', () => {
    const a = almacenFalso()
    guardarTutoria(guardada, a)
    expect(leerTutoria('luis', a)).toBeNull()
    expect(leerTutoria('', a)).toBeNull()
  })

  it('se borra al salir o terminar', () => {
    const a = almacenFalso()
    guardarTutoria(guardada, a)
    borrarTutoria(a)
    expect(leerTutoria('ana', a)).toBeNull()
  })

  it('ignora datos dañados o incompletos', () => {
    const a = almacenFalso()
    expect(leerTutoria('ana', a)).toBeNull()
    a.datos.set(CLAVE_TUTORIA, '{no es json')
    expect(leerTutoria('ana', a)).toBeNull()
    a.datos.set(CLAVE_TUTORIA, JSON.stringify({ cuenta: 'ana', sesion: { sesion_id: 's', pasos: [] } }))
    expect(leerTutoria('ana', a)).toBeNull()
  })

  it('acota el paso guardado a los pasos que existen', () => {
    const a = almacenFalso()
    guardarTutoria({ ...guardada, pasoActual: 9 }, a)
    expect(leerTutoria('ana', a)?.pasoActual).toBe(1)
  })

  it('funciona sin almacenamiento disponible', () => {
    expect(() => guardarTutoria(guardada, null)).not.toThrow()
    expect(leerTutoria('ana', null)).toBeNull()
  })

  it('solo conserva las explicaciones de pasos terminados', () => {
    expect(soloTerminadas({ 0: 'completa', 1: 'a medi' }, new Set([0]))).toEqual({ 0: 'completa' })
  })
})
