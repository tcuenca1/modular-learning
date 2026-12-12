import { useEffect, useState } from 'react'
import { Cloud, CloudDownload, CloudOff, CloudUpload, RefreshCw } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { EstadoSync, ModoSincronizacion } from '@/api/types'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'

function formatearFechaSync(iso: string | null): string {
  if (!iso) return 'Todavía no sincronizado'
  const fecha = new Date(iso)
  if (Number.isNaN(fecha.getTime())) return iso
  return new Intl.DateTimeFormat('es', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(fecha)
}

export function TarjetaSyncDesktop() {
  const [estado, setEstado] = useState<EstadoSync | null>(null)
  const [urlServidor, setUrlServidor] = useState('')
  const [correo, setCorreo] = useState('')
  const [contrasena, setContrasena] = useState('')
  const [conectando, setConectando] = useState(false)
  const [sincronizando, setSincronizando] = useState<ModoSincronizacion | null>(null)
  const [desconectando, setDesconectando] = useState(false)

  useEffect(() => {
    if (typeof api.getEstadoSync !== 'function') return
    let activo = true
    api
      .getEstadoSync()
      .then((res) => {
        if (activo) setEstado(res)
      })
      .catch(() => {
        if (activo) setEstado(null)
      })
    return () => {
      activo = false
    }
  }, [])

  if (!estado || !estado.disponible) return null

  const handleConectar = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!urlServidor.trim() || !correo.trim() || !contrasena) {
      toast.error('Completa la URL de tu servidor web, tu correo y tu contraseña.')
      return
    }
    try {
      setConectando(true)
      const res = await api.conectarSync({
        url_servidor: urlServidor.trim(),
        correo: correo.trim(),
        contrasena,
      })
      setEstado(res)
      setContrasena('')
      toast.success('Cuenta web conectada', {
        description: `Sincronizará automáticamente al abrir y cerrar la app (${res.correo}).`,
      })
    } catch (err) {
      toast.error('No pude conectar tu cuenta web', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setConectando(false)
    }
  }

  const handleSincronizar = async (modo: ModoSincronizacion) => {
    if (sincronizando) return
    try {
      setSincronizando(modo)
      const res = await api.ejecutarSync(modo)
      setEstado(res.estado)
      toast.success('Sincronización completada', {
        description: `Subidos: ${res.subidos} · Descargados: ${res.descargados} · Sin cambios: ${res.sin_cambios}.`,
      })
    } catch (err) {
      toast.error('No se pudo sincronizar', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setSincronizando(null)
    }
  }

  const handleDesconectar = async () => {
    try {
      setDesconectando(true)
      const res = await api.desconectarSync()
      setEstado(res)
      toast.info('Cuenta web desconectada', {
        description: 'Tus datos locales siguen intactos en este equipo.',
      })
    } catch (err) {
      toast.error('No pude desconectar', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setDesconectando(false)
    }
  }

  return (
    <Card className="border-slate-200 dark:border-slate-800">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          <Cloud className="h-4 w-4 text-emerald-700 dark:text-emerald-400" aria-hidden />
          Cuenta web y sincronización (opcional)
        </CardTitle>
        <CardDescription>
          Usa la app sin cuenta y sin internet cuando quieras, o enlaza tu cuenta web para
          sincronizar asignaturas, cronogramas, repaso, guías y notas al abrir y cerrar la app.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {!estado.conectado ? (
          <form onSubmit={handleConectar} className="space-y-3">
            <div className="space-y-1">
              <label htmlFor="sync-url" className="text-xs font-medium text-slate-700 dark:text-slate-300">
                URL de tu instancia web
              </label>
              <Input
                id="sync-url"
                type="url"
                value={urlServidor}
                onChange={(e) => setUrlServidor(e.target.value)}
                placeholder="https://tu-instancia.onrender.com"
                disabled={conectando}
              />
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-1">
                <label htmlFor="sync-correo" className="text-xs font-medium text-slate-700 dark:text-slate-300">
                  Correo
                </label>
                <Input
                  id="sync-correo"
                  type="email"
                  autoComplete="email"
                  value={correo}
                  onChange={(e) => setCorreo(e.target.value)}
                  placeholder="tu@correo.com"
                  disabled={conectando}
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="sync-clave" className="text-xs font-medium text-slate-700 dark:text-slate-300">
                  Contraseña
                </label>
                <Input
                  id="sync-clave"
                  type="password"
                  autoComplete="current-password"
                  value={contrasena}
                  onChange={(e) => setContrasena(e.target.value)}
                  disabled={conectando}
                />
              </div>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Tu contraseña no se guarda en el equipo: solo se conserva una sesión firmada. Nunca se
              sincronizan tus claves de IA ni tus carpetas locales.
            </p>
            <Button type="submit" size="sm" disabled={conectando}>
              {conectando ? 'Conectando…' : 'Conectar cuenta web'}
            </Button>
          </form>
        ) : (
          <div className="space-y-4">
            <div className="rounded-lg border border-emerald-200 bg-emerald-50/60 p-3.5 text-xs dark:border-emerald-900/60 dark:bg-emerald-950/30">
              <p className="font-medium text-emerald-950 dark:text-emerald-100">
                Conectado como <strong>{estado.correo}</strong>
              </p>
              <p className="mt-0.5 text-emerald-800/90 dark:text-emerald-300/90">
                Servidor: <span className="font-mono">{estado.url_servidor}</span>
              </p>
              <p className="mt-1 text-slate-600 dark:text-slate-400">
                Última sincronización: {formatearFechaSync(estado.ultima_sync)}
              </p>
              {estado.ultimo_error && (
                <p className="mt-1 text-rose-700 dark:text-rose-300">
                  Último aviso: {estado.ultimo_error}
                </p>
              )}
            </div>

            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                size="sm"
                disabled={Boolean(sincronizando)}
                onClick={() => void handleSincronizar('fusionar')}
                className="gap-1.5"
              >
                <RefreshCw
                  className={`h-3.5 w-3.5 ${sincronizando === 'fusionar' ? 'animate-spin' : ''}`}
                  aria-hidden
                />
                {sincronizando === 'fusionar' ? 'Sincronizando…' : 'Sincronizar ahora'}
              </Button>
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={Boolean(sincronizando)}
                onClick={() => void handleSincronizar('subir')}
                className="gap-1.5"
              >
                <CloudUpload className="h-3.5 w-3.5" aria-hidden />
                Subir a la nube
              </Button>
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={Boolean(sincronizando)}
                onClick={() => void handleSincronizar('descargar')}
                className="gap-1.5"
              >
                <CloudDownload className="h-3.5 w-3.5" aria-hidden />
                Descargar de la nube
              </Button>
              <Button
                type="button"
                size="sm"
                variant="ghost"
                disabled={desconectando || Boolean(sincronizando)}
                onClick={() => void handleDesconectar()}
                className="gap-1.5 text-rose-700 hover:bg-rose-50 hover:text-rose-800 dark:text-rose-300 dark:hover:bg-rose-950/40"
              >
                <CloudOff className="h-3.5 w-3.5" aria-hidden />
                {desconectando ? 'Desconectando…' : 'Desconectar'}
              </Button>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
