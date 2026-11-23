import { describe, expect, it } from 'vitest'
import {
  agregarArchivosACola,
  esExtensionSoportada,
  formatearTamano,
  quitarArchivoDeCola,
  resumenCola,
} from './material'

function crearArchivo(nombre: string, contenido = 'hola', lastModified = 1000): File {
  return new File([contenido], nombre, { lastModified })
}

describe('material: cola de subida múltiple', () => {
  it('valida extensiones soportadas sin distinguir mayúsculas', () => {
    expect(esExtensionSoportada('tema1.pdf')).toBe(true)
    expect(esExtensionSoportada('CLASE.PPTX')).toBe(true)
    expect(esExtensionSoportada('apuntes.Docx')).toBe(true)
    expect(esExtensionSoportada('notas.md')).toBe(true)
    expect(esExtensionSoportada('resumen.txt')).toBe(true)
    expect(esExtensionSoportada('foto.png')).toBe(false)
    expect(esExtensionSoportada('sin_extension')).toBe(false)
  })

  it('agrega varios archivos, rechaza formatos inválidos y evita duplicados', () => {
    const f1 = crearArchivo('tema1.pdf', 'aaa', 100)
    const f2 = crearArchivo('tema2.docx', 'bbb', 200)
    const f3 = crearArchivo('imagen.jpg', 'ccc', 300)

    const paso1 = agregarArchivosACola([], [f1, f2, f3])
    expect(paso1.cola).toHaveLength(2)
    expect(paso1.cola.map((i) => i.file.name)).toEqual(['tema1.pdf', 'tema2.docx'])
    expect(paso1.rechazados).toEqual(['imagen.jpg'])
    expect(paso1.duplicados).toBe(0)

    const f1Repetido = crearArchivo('tema1.pdf', 'aaa', 100)
    const f4 = crearArchivo('tema3.md', 'ddd', 400)
    const paso2 = agregarArchivosACola(paso1.cola, [f1Repetido, f4])
    expect(paso2.cola).toHaveLength(3)
    expect(paso2.duplicados).toBe(1)
    expect(paso2.rechazados).toEqual([])
  })

  it('permite quitar un archivo de la cola por id', () => {
    const { cola } = agregarArchivosACola([], [crearArchivo('a.pdf'), crearArchivo('b.pdf')])
    const filtrada = quitarArchivoDeCola(cola, cola[0].id)
    expect(filtrada).toHaveLength(1)
    expect(filtrada[0].file.name).toBe('b.pdf')
  })

  it('resume estados de la cola correctamente', () => {
    const { cola } = agregarArchivosACola([], [
      crearArchivo('a.pdf'),
      crearArchivo('b.pdf'),
      crearArchivo('c.pdf'),
      crearArchivo('d.pdf'),
    ])
    cola[0].estado = 'ok'
    cola[1].estado = 'error'
    cola[2].estado = 'procesando'
    expect(resumenCola(cola)).toEqual({
      total: 4,
      pendientes: 1,
      procesando: 1,
      exitosos: 1,
      fallidos: 1,
    })
  })

  it('formatea tamaños en B, KB y MB', () => {
    expect(formatearTamano(512)).toBe('512 B')
    expect(formatearTamano(2048)).toBe('2 KB')
    expect(formatearTamano(1024 * 1024 * 2.5)).toBe('2.5 MB')
  })
})
