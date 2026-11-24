// @vitest-environment jsdom
import '@/test/preparar'
import { useState } from 'react'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { ConfirmacionProvider } from './Confirmacion'
import { useConfirmar } from '@/hooks/useConfirmar'

function Demo() {
  const confirmar = useConfirmar()
  const [estado, setEstado] = useState('esperando')

  const lanzar = async () => {
    const ok = await confirmar({
      titulo: 'Eliminar material',
      descripcion: 'Se desvinculará del cronograma y se borrará su nota.',
      detalles: ['No afecta tus archivos originales.'],
      textoConfirmar: 'Eliminar',
      destructivo: true,
    })
    setEstado(ok ? 'aceptado' : 'cancelado')
  }

  return (
    <div>
      <button type="button" onClick={() => void lanzar()}>
        Abrir diálogo
      </button>
      <span data-testid="resultado">{estado}</span>
    </div>
  )
}

describe('ConfirmacionProvider', () => {
  it('muestra el diálogo propio y resuelve true al confirmar', async () => {
    const usuario = userEvent.setup()
    render(
      <ConfirmacionProvider>
        <Demo />
      </ConfirmacionProvider>
    )

    const boton = screen.getByRole('button', { name: 'Abrir diálogo' })
    await usuario.click(boton)

    const dialogo = screen.getByRole('alertdialog')
    expect(dialogo).toHaveAttribute('aria-modal', 'true')
    expect(screen.getByText('Eliminar material')).toBeInTheDocument()
    expect(screen.getByText('No afecta tus archivos originales.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Cancelar' })).toHaveFocus()

    await usuario.click(screen.getByRole('button', { name: 'Eliminar' }))
    expect(screen.queryByRole('alertdialog')).not.toBeInTheDocument()
    expect(screen.getByTestId('resultado')).toHaveTextContent('aceptado')
    expect(boton).toHaveFocus()
  })

  it('cierra con Escape y resuelve false devolviendo el foco', async () => {
    const usuario = userEvent.setup()
    render(
      <ConfirmacionProvider>
        <Demo />
      </ConfirmacionProvider>
    )

    const boton = screen.getByRole('button', { name: 'Abrir diálogo' })
    await usuario.click(boton)
    expect(screen.getByRole('alertdialog')).toBeInTheDocument()

    await usuario.keyboard('{Escape}')
    expect(screen.queryByRole('alertdialog')).not.toBeInTheDocument()
    expect(screen.getByTestId('resultado')).toHaveTextContent('cancelado')
    expect(boton).toHaveFocus()
  })
})
