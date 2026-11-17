import { createContext, useContext } from 'react'
import type { Usuario } from '@/api/types'

export interface ContextoSesion {
  /** false: modo local sin login */
  autenticacion: boolean
  usuario: Usuario | null
  /** Cómo se crean cuentas desde la pantalla de acceso */
  registro: 'cerrado' | 'codigo' | 'abierto'
  salir: () => Promise<void>
}

export const SesionContext = createContext<ContextoSesion>({
  autenticacion: false,
  usuario: null,
  registro: 'cerrado',
  salir: async () => {},
})

export function useSesion(): ContextoSesion {
  return useContext(SesionContext)
}
