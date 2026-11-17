import { describe, expect, it } from 'vitest'
import { destinoTrasEntrar, rutaDeAcceso } from './acceso'

describe('rutaDeAcceso', () => {
  it('recuerda la página que se quería abrir, con su consulta', () => {
    expect(rutaDeAcceso('/estudiar', '?tab=repaso')).toBe('/entrar?volver=%2Festudiar%3Ftab%3Drepaso')
    expect(rutaDeAcceso('/calendario')).toBe('/entrar?volver=%2Fcalendario')
  })

  it('no recuerda la portada ni el propio acceso', () => {
    expect(rutaDeAcceso('/')).toBe('/entrar')
    expect(rutaDeAcceso('/entrar', '?crear=1')).toBe('/entrar')
  })
})

describe('destinoTrasEntrar', () => {
  it('vuelve a la página recordada', () => {
    expect(destinoTrasEntrar('/estudiar?tab=repaso')).toBe('/estudiar?tab=repaso')
  })

  it('va a la portada si no hay página o no es interna', () => {
    expect(destinoTrasEntrar(null)).toBe('/')
    expect(destinoTrasEntrar('')).toBe('/')
    expect(destinoTrasEntrar('https://otro.sitio/x')).toBe('/')
    expect(destinoTrasEntrar('//otro.sitio/x')).toBe('/')
    expect(destinoTrasEntrar('/\\otro.sitio')).toBe('/')
    expect(destinoTrasEntrar('/entrar?volver=/x')).toBe('/')
  })
})
