import { useEffect, useState } from 'react'
import { Toaster } from 'sonner'

/** 'dark' si el documento usa el tema oscuro (la clase `dark` de `<html>`, ver lib/theme.ts). */
function temaDelDocumento(): 'light' | 'dark' {
  return document.documentElement.classList.contains('dark') ? 'dark' : 'light'
}

/**
 * Los avisos (toasts) con el mismo tema que la app. Sonner no mira la clase `dark` por su cuenta:
 * sin esto salían blancos sobre la interfaz oscura.
 */
export function Avisos() {
  const [tema, setTema] = useState(temaDelDocumento)
  useEffect(() => {
    const observador = new MutationObserver(() => setTema(temaDelDocumento()))
    observador.observe(document.documentElement, { attributes: true, attributeFilter: ['class'] })
    return () => observador.disconnect()
  }, [])
  return <Toaster position="bottom-right" closeButton theme={tema} />
}
