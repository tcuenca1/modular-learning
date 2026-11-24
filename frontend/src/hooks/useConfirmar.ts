import { createContext, useCallback, useContext } from 'react'

export interface OpcionesConfirmacion {
  titulo: string
  descripcion: string
  detalles?: string[]
  textoConfirmar?: string
  textoCancelar?: string
  destructivo?: boolean
}

export type ConfirmarFn = (opciones: OpcionesConfirmacion) => Promise<boolean>

export const ConfirmacionContext = createContext<ConfirmarFn | null>(null)

/**
 * Muestra un diálogo de confirmación propio de la aplicación y devuelve una promesa con la respuesta.
 * Si el componente se renderiza aislado en un test sin `ConfirmacionProvider`, recurre a `window.confirm`.
 */
export function useConfirmar(): ConfirmarFn {
  const ctx = useContext(ConfirmacionContext)
  return useCallback(
    (opciones: OpcionesConfirmacion) => {
      if (ctx) return ctx(opciones)
      const texto = [opciones.titulo, opciones.descripcion, ...(opciones.detalles ?? [])].join('\n\n')
      return Promise.resolve(window.confirm(texto))
    },
    [ctx]
  )
}
