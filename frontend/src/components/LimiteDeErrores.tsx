import { Component } from 'react'
import type { ErrorInfo, ReactNode } from 'react'
import { PantallaError } from '@/components/PantallaError'

/**
 * Si una vista falla al dibujarse, muestra una pantalla de error con salida (volver a intentar
 * o ir a Hoy) en lugar de dejar la página en blanco. Se reinicia al cambiar de página (`key`).
 */
export class LimiteDeErrores extends Component<
  { children: ReactNode },
  { error: unknown; hayError: boolean }
> {
  state = { error: null as unknown, hayError: false }

  static getDerivedStateFromError(error: unknown) {
    return { error, hayError: true }
  }

  componentDidCatch(error: unknown, info: ErrorInfo) {
    console.error('Fallo al dibujar la vista', error, info.componentStack)
  }

  render() {
    if (this.state.hayError) {
      return (
        <PantallaError
          error={this.state.error}
          alReintentar={() => this.setState({ error: null, hayError: false })}
        />
      )
    }
    return this.props.children
  }
}
