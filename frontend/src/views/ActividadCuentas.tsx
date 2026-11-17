import { useCallback, useEffect, useState } from 'react'
import { AlertTriangle, Eye, LogIn, MonitorSmartphone } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { DiaActividad, SesionAbierta } from '@/api/types'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import {
  diaLegible,
  esAlerta,
  etiquetaEvento,
  horaLocal,
  origenesDistintos,
  totalAcciones,
} from '@/lib/actividad'

function mensaje(err: unknown): string {
  return err instanceof Error ? err.message : String(err)
}

/** Sesiones abiertas de la propia cuenta, con opción de cerrarlas. */
export function SesionesAbiertas() {
  const [sesiones, setSesiones] = useState<SesionAbierta[] | null>(null)
  const [error, setError] = useState('')
  const [ocupado, setOcupado] = useState(false)

  const cargar = useCallback(() => {
    api
      .getSesiones()
      .then((r) => setSesiones(r.sesiones))
      .catch((err) => setError(mensaje(err)))
  }, [])

  useEffect(() => {
    cargar()
  }, [cargar])

  const cerrar = async (id: string) => {
    setOcupado(true)
    try {
      await api.cerrarSesion(id)
      setSesiones((lista) => (lista ?? []).filter((s) => s.id !== id))
      toast.success('Sesión cerrada')
    } catch (err) {
      toast.error('No pude cerrar la sesión', { description: mensaje(err) })
    } finally {
      setOcupado(false)
    }
  }

  const cerrarOtras = async () => {
    setOcupado(true)
    try {
      const { cerradas } = await api.cerrarOtrasSesiones()
      setSesiones((lista) => (lista ?? []).filter((s) => s.actual))
      toast.success(cerradas === 1 ? 'Se cerró 1 sesión' : `Se cerraron ${cerradas} sesiones`)
    } catch (err) {
      toast.error('No pude cerrar las sesiones', { description: mensaje(err) })
    } finally {
      setOcupado(false)
    }
  }

  const otras = (sesiones ?? []).filter((s) => !s.actual).length

  return (
    <Card>
      <CardHeader>
        <CardTitle>Sesiones abiertas</CardTitle>
        <CardDescription>
          Dispositivos donde tu cuenta sigue abierta. Si no reconoces uno, ciérralo y cambia tu
          contraseña.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {error && <p className="text-sm text-rose-700 dark:text-rose-300">{error}</p>}
        {!error && sesiones === null && (
          <p role="status" className="text-sm text-slate-600 dark:text-slate-400">
            Cargando sesiones…
          </p>
        )}
        {sesiones && (
          <ul className="divide-y divide-slate-200 dark:divide-slate-800">
            {sesiones.map((s) => (
              <li key={s.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div className="flex min-w-0 items-center gap-3">
                  <MonitorSmartphone className="h-4 w-4 shrink-0 text-slate-500" aria-hidden />
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-slate-900 dark:text-slate-100">
                      {s.agente || 'Navegador desconocido'}
                    </p>
                    <p className="text-xs text-slate-600 dark:text-slate-400">
                      Desde {new Date(s.creada).toLocaleString('es')}
                    </p>
                  </div>
                  {s.actual && <Badge variant="success">Esta sesión</Badge>}
                </div>
                {!s.actual && (
                  <Button size="sm" variant="outline" disabled={ocupado} onClick={() => cerrar(s.id)}>
                    Cerrar
                  </Button>
                )}
              </li>
            ))}
          </ul>
        )}
        {otras > 0 && (
          <Button variant="outline" disabled={ocupado} onClick={cerrarOtras}>
            Cerrar las demás sesiones
          </Button>
        )}
      </CardContent>
    </Card>
  )
}

/** Accesos, visitas y lo que hizo cada cuenta en los últimos días (solo administrador). */
export function ActividadReciente() {
  const [dias, setDias] = useState<DiaActividad[] | null>(null)
  const [error, setError] = useState('')
  const [abierto, setAbierto] = useState(0)

  useEffect(() => {
    api
      .getActividad(7)
      .then((r) => setDias(r.dias))
      .catch((err) => setError(mensaje(err)))
  }, [])

  const hoy = dias?.[0]?.fecha ?? ''
  const visitasSemana = (dias ?? []).reduce((t, d) => t + d.visitas, 0)
  const accesosSemana = (dias ?? []).reduce(
    (t, d) => t + d.eventos.filter((e) => e.tipo === 'acceso').length,
    0
  )
  const fallidosSemana = (dias ?? []).reduce(
    (t, d) => t + d.eventos.filter((e) => esAlerta(e.tipo)).length,
    0
  )
  const todos = (dias ?? []).flatMap((d) => d.eventos)
  const avisoProxy = accesosSemana >= 4 && origenesDistintos(todos) === 1

  return (
    <Card>
      <CardHeader>
        <CardTitle>Actividad de los últimos 7 días</CardTitle>
        <CardDescription>
          Se guarda 30 días. De las visitas a la portada solo se cuenta el número.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-5">
        {error && <p className="text-sm text-rose-700 dark:text-rose-300">{error}</p>}
        {!error && dias === null && (
          <p role="status" className="text-sm text-slate-600 dark:text-slate-400">
            Cargando actividad…
          </p>
        )}
        {dias && (
          <>
            <dl className="grid grid-cols-3 gap-3 text-center">
              {[
                { icono: Eye, valor: visitasSemana, nombre: 'Visitas sin sesión' },
                { icono: LogIn, valor: accesosSemana, nombre: 'Inicios de sesión' },
                { icono: AlertTriangle, valor: fallidosSemana, nombre: 'Intentos fallidos' },
              ].map(({ icono: Icono, valor, nombre }) => (
                <div
                  key={nombre}
                  className="rounded-lg border border-slate-200 p-3 dark:border-slate-800"
                >
                  <Icono className="mx-auto h-4 w-4 text-slate-500" aria-hidden />
                  <dd className="mt-1 font-display text-2xl font-semibold">{valor}</dd>
                  <dt className="text-xs text-slate-600 dark:text-slate-400">{nombre}</dt>
                </div>
              ))}
            </dl>

            {avisoProxy && (
              <p className="rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-900 dark:bg-amber-950/40 dark:text-amber-200">
                Todos los accesos llegan desde la misma dirección. Si entran personas distintas,
                el servidor está viendo la de su proxy: revisa <code>ML_PROXIES_CONFIABLES</code>{' '}
                (ver docs/DESPLIEGUE.md).
              </p>
            )}

            <div className="divide-y divide-slate-200 rounded-lg border border-slate-200 dark:divide-slate-800 dark:border-slate-800">
              {dias.map((dia, i) => {
                const vacio = dia.visitas === 0 && dia.eventos.length === 0 && dia.resumen.length === 0
                return (
                  <section key={dia.fecha}>
                    <button
                      type="button"
                      aria-expanded={abierto === i}
                      onClick={() => setAbierto(abierto === i ? -1 : i)}
                      className="flex min-h-11 w-full cursor-pointer items-center justify-between gap-3 px-4 py-2 text-left text-sm hover:bg-slate-50 dark:hover:bg-slate-800/40"
                    >
                      <span className="font-medium text-slate-900 dark:text-slate-100">
                        {diaLegible(dia.fecha, hoy)}
                      </span>
                      <span className="text-xs text-slate-600 dark:text-slate-400">
                        {vacio
                          ? 'Sin actividad'
                          : `${dia.visitas} visitas · ${dia.eventos.length} eventos`}
                      </span>
                    </button>
                    {abierto === i && !vacio && (
                      <div className="space-y-4 px-4 pb-4">
                        {dia.resumen.length > 0 && (
                          <div>
                            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                              Qué hizo cada cuenta
                            </h3>
                            <ul className="mt-2 space-y-2">
                              {dia.resumen.map((r) => (
                                <li key={r.cuenta_id} className="text-sm">
                                  <span className="font-medium text-slate-900 dark:text-slate-100">
                                    {r.nombre}
                                  </span>{' '}
                                  <span className="text-slate-500">({totalAcciones(r.acciones)})</span>
                                  <span className="block text-xs text-slate-600 dark:text-slate-400">
                                    {Object.entries(r.acciones)
                                      .map(([accion, n]) => `${accion}: ${n}`)
                                      .join(' · ')}
                                  </span>
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}
                        {dia.eventos.length > 0 && (
                          <div>
                            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                              Accesos
                            </h3>
                            <ul className="mt-2 space-y-1.5">
                              {dia.eventos.map((e, j) => (
                                <li
                                  key={`${e.hora}-${j}`}
                                  className="flex flex-wrap items-baseline gap-x-2 text-sm"
                                >
                                  <span className="font-mono text-xs text-slate-500">
                                    {horaLocal(e.hora)}
                                  </span>
                                  <span
                                    className={
                                      esAlerta(e.tipo)
                                        ? 'font-medium text-rose-700 dark:text-rose-300'
                                        : 'text-slate-900 dark:text-slate-100'
                                    }
                                  >
                                    {etiquetaEvento(e.tipo)}
                                  </span>
                                  <span className="min-w-0 break-all text-slate-600 dark:text-slate-400">
                                    {e.correo}
                                  </span>
                                  {(e.detalle || e.origen) && (
                                    <span className="text-xs text-slate-500">
                                      {[e.detalle, e.origen].filter(Boolean).join(' · ')}
                                    </span>
                                  )}
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    )}
                  </section>
                )
              })}
            </div>
          </>
        )}
      </CardContent>
    </Card>
  )
}
