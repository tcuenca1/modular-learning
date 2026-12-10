// @vitest-environment jsdom
import { describe, expect, it, onTestFinished, vi } from 'vitest'
import { descargarArchivo } from './desktop'

describe('descargarArchivo', () => {
  it('en escritorio guarda directamente mediante guardar_en_descargas', async () => {
    const orig = window.pywebview
    const guardar = vi.fn(async (nombre: string) => `C:/Users/Test/Downloads/${nombre}`)
    window.pywebview = {
      api: {
        elegir_carpeta: async () => null,
        abrir_externo: async () => true,
        guardar_en_descargas: guardar,
      },
    }
    onTestFinished(() => {
      window.pywebview = orig
    })

    const res = await descargarArchivo('apuntes.md', '# Hola', 'text/markdown')
    expect(res).toEqual({ guardado: true, ruta: 'C:/Users/Test/Downloads/apuntes.md' })
    expect(guardar).toHaveBeenCalledTimes(1)
    expect(guardar.mock.calls[0][0]).toBe('apuntes.md')
  })

  it('en navegador web dispara la descarga directa estándar', async () => {
    const orig = window.pywebview
    window.pywebview = undefined
    const createUrl = vi.fn(() => 'blob:test')
    const revokeUrl = vi.fn()
    const origCreate = URL.createObjectURL
    const origRevoke = URL.revokeObjectURL
    Object.defineProperty(URL, 'createObjectURL', { value: createUrl, writable: true })
    Object.defineProperty(URL, 'revokeObjectURL', { value: revokeUrl, writable: true })
    onTestFinished(() => {
      window.pywebview = orig
      Object.defineProperty(URL, 'createObjectURL', { value: origCreate, writable: true })
      Object.defineProperty(URL, 'revokeObjectURL', { value: origRevoke, writable: true })
    })

    const res = await descargarArchivo('notas.zip', new Blob(['zip']), 'application/zip')
    expect(res).toEqual({ guardado: true })
    expect(createUrl).toHaveBeenCalledTimes(1)
    expect(revokeUrl).toHaveBeenCalledWith('blob:test')
  })
})
