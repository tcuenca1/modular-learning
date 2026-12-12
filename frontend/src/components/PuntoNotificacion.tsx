/**
 * Punto discreto pulsante en la paleta de Modular Learning (ámbar marcador / verde esmeralda)
 * para avisar que una tarea en segundo plano está lista o en curso en otra pestaña.
 * Respeta `prefers-reduced-motion` usando únicamente `motion-safe:animate-ping`.
 */
export function PuntoNotificacion({
  etiqueta = 'Novedad lista',
  variante = 'lista',
}: {
  etiqueta?: string
  variante?: 'lista' | 'curso'
}) {
  const colorHalo = variante === 'lista' ? 'bg-amber-400' : 'bg-emerald-500'
  const colorPunto =
    variante === 'lista'
      ? 'bg-amber-500 dark:bg-amber-400'
      : 'bg-emerald-600 dark:bg-emerald-400'

  return (
    <span className="relative inline-flex h-2.5 w-2.5 shrink-0" aria-label={etiqueta}>
      <span
        aria-hidden="true"
        className={`absolute inline-flex h-full w-full rounded-full opacity-75 motion-safe:animate-ping ${colorHalo}`}
      />
      <span
        aria-hidden="true"
        className={`relative inline-flex h-2.5 w-2.5 rounded-full ${colorPunto}`}
      />
    </span>
  )
}
