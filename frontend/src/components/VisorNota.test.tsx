// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, onTestFinished, vi } from 'vitest'
import '@/test/preparar'
import { api } from '@/api/client'
import type { NotaMarkdownDetalle } from '@/api/types'
import { VisorNota } from './VisorNota'

const NOTA_EJEMPLO: NotaMarkdownDetalle = {
  id: 'redes/material/ospf.md',
  titulo: 'OSPF',
  archivo: 'ospf.md',
  materia: 'Redes',
  tipo: 'material',
  fecha: '2026-12-10T00:00:00Z',
  contenido: '# OSPF\n\nTexto original.',
}

describe('VisorNota', () => {
  it('permite editar, previsualizar y guardar una nota Markdown', async () => {
    const original = api.actualizarNotaMarkdown
    const actualizar = vi.fn(async (id: string, contenido: string) => ({
      ...NOTA_EJEMPLO,
      id,
      contenido,
    }))
    api.actualizarNotaMarkdown = actualizar
    onTestFinished(() => {
      api.actualizarNotaMarkdown = original
    })

    const onGuardar = vi.fn()
    render(
      <VisorNota
        nota={NOTA_EJEMPLO}
        cargando={false}
        onCerrar={vi.fn()}
        onGuardar={onGuardar}
      />
    )

    fireEvent.click(screen.getByRole('button', { name: /Editar/i }))

    const textarea = screen.getByLabelText('Contenido Markdown de la nota')
    fireEvent.change(textarea, { target: { value: '# OSPF\n\nTexto editado.' } })

    fireEvent.click(screen.getByRole('tab', { name: /Vista previa/i }))
    expect(screen.getByText('Texto editado.')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /^Guardar$/i }))

    await waitFor(() => {
      expect(actualizar).toHaveBeenCalledWith('redes/material/ospf.md', '# OSPF\n\nTexto editado.')
      expect(onGuardar).toHaveBeenCalledTimes(1)
    })
  })

  it('se monta en document.body mediante portal y bloquea el scroll del fondo', () => {
    document.body.style.overflow = ''
    const { container, unmount } = render(
      <VisorNota nota={NOTA_EJEMPLO} cargando={false} onCerrar={vi.fn()} />
    )

    // El contenedor local queda vacío porque el modal se monta en document.body
    expect(container.firstChild).toBeNull()
    expect(screen.getByRole('dialog')).toBeInTheDocument()
    expect(document.body.style.overflow).toBe('hidden')

    unmount()
    expect(document.body.style.overflow).toBe('')
  })
})
