import { useCallback, useEffect, useId, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate } from 'react-router-dom'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { UsuarioAdmin } from '@/api/types'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { useSesion } from '@/hooks/useSesion'
import { ActividadReciente, SesionesAbiertas } from '@/views/ActividadCuentas'
import {
  LONGITUD_MINIMA_CONTRASENA,
  validarCambioContrasena,
  validarContrasenaNueva,
  validarNuevoUsuario,
} from '@/lib/auth'

function mensaje(err: unknown): string {
  return err instanceof Error ? err.message : String(err)
}

interface CampoProps {
  etiqueta: string
  type?: string
  value: string
  onChange: (v: string) => void
  autoComplete?: string
  ayuda?: string
}

function Campo({ etiqueta, type = 'text', value, onChange, autoComplete, ayuda }: CampoProps) {
  const id = useId()
  const idAyuda = `${id}-ayuda`
  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className="text-sm font-medium text-slate-800 dark:text-slate-200">
        {etiqueta}
      </label>
      <Input
        id={id}
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        autoComplete={autoComplete}
        aria-describedby={ayuda ? idAyuda : undefined}
        spellCheck={false}
      />
      {ayuda && (
        <p id={idAyuda} className="text-xs text-slate-600 dark:text-slate-400">
          {ayuda}
        </p>
      )}
    </div>
  )
}

function AvisoError({ texto }: { texto: string }) {
  return (
    <div role="alert">
      {texto && (
        <p className="rounded-md bg-rose-50 px-3 py-2 text-sm text-rose-800 dark:bg-rose-950/50 dark:text-rose-200">
          {texto}
        </p>
      )}
    </div>
  )
}

function CambiarContrasena() {
  const [actual, setActual] = useState('')
  const [nueva, setNueva] = useState('')
  const [confirmacion, setConfirmacion] = useState('')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)

  const enviar = async (e: FormEvent) => {
    e.preventDefault()
    const invalido = validarCambioContrasena(actual, nueva, confirmacion)
    if (invalido) {
      setError(invalido)
      return
    }
    setError('')
    setEnviando(true)
    try {
      await api.cambiarContrasena({ actual, nueva })
      setActual('')
      setNueva('')
      setConfirmacion('')
      toast.success('Contraseña actualizada')
    } catch (err) {
      setError(mensaje(err))
    } finally {
      setEnviando(false)
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Cambiar contraseña</CardTitle>
        <CardDescription>Usa al menos {LONGITUD_MINIMA_CONTRASENA} caracteres.</CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={enviar} noValidate className="max-w-sm space-y-4">
          <Campo
            etiqueta="Contraseña actual"
            type="password"
            value={actual}
            onChange={setActual}
            autoComplete="current-password"
          />
          <Campo
            etiqueta="Nueva contraseña"
            type="password"
            value={nueva}
            onChange={setNueva}
            autoComplete="new-password"
          />
          <Campo
            etiqueta="Confirmar nueva contraseña"
            type="password"
            value={confirmacion}
            onChange={setConfirmacion}
            autoComplete="new-password"
          />
          <AvisoError texto={error} />
          <Button type="submit" disabled={enviando}>
            {enviando ? 'Guardando…' : 'Cambiar contraseña'}
          </Button>
        </form>
      </CardContent>
    </Card>
  )
}

function FilaUsuario({
  usuario,
  esYo,
  alCambiar,
}: {
  usuario: UsuarioAdmin
  esYo: boolean
  alCambiar: (u: UsuarioAdmin) => void
}) {
  const [restableciendo, setRestableciendo] = useState(false)
  const [nueva, setNueva] = useState('')
  const [error, setError] = useState('')
  const [ocupado, setOcupado] = useState(false)

  const actualizar = async (datos: { activo?: boolean; contrasena?: string }) => {
    setOcupado(true)
    try {
      const { usuario: u } = await api.actualizarUsuario(usuario.id, datos)
      alCambiar(u)
      return true
    } catch (err) {
      setError(mensaje(err))
      return false
    } finally {
      setOcupado(false)
    }
  }

  const restablecer = async (e: FormEvent) => {
    e.preventDefault()
    const invalido = validarContrasenaNueva(nueva)
    if (invalido) {
      setError(invalido)
      return
    }
    setError('')
    if (await actualizar({ contrasena: nueva })) {
      setNueva('')
      setRestableciendo(false)
      toast.success(`Contraseña restablecida para ${usuario.correo}`)
    }
  }

  return (
    <li className="space-y-3 py-4">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-medium text-slate-900 dark:text-white">
            {usuario.nombre}
          </p>
          <p className="truncate text-sm text-slate-600 dark:text-slate-400">{usuario.correo}</p>
        </div>
        <div className="flex items-center gap-2">
          {usuario.es_admin && <Badge variant="secondary">Admin</Badge>}
          <Badge variant={usuario.activo ? 'success' : 'outline'}>
            {usuario.activo ? 'Activo' : 'Inactivo'}
          </Badge>
        </div>
      </div>
      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="toque"
          disabled={ocupado || esYo}
          title={esYo ? 'No puedes desactivar tu propia cuenta' : undefined}
          onClick={() => {
            setError('')
            void actualizar({ activo: !usuario.activo })
          }}
        >
          {usuario.activo ? 'Desactivar' : 'Activar'}
          <span className="sr-only"> a {usuario.correo}</span>
        </Button>
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="toque"
          aria-expanded={restableciendo}
          onClick={() => {
            setError('')
            setRestableciendo((v) => !v)
          }}
        >
          Restablecer contraseña
          <span className="sr-only"> de {usuario.correo}</span>
        </Button>
      </div>
      {restableciendo && (
        <form onSubmit={restablecer} noValidate className="max-w-sm space-y-3">
          <Campo
            etiqueta={`Nueva contraseña para ${usuario.correo}`}
            type="password"
            value={nueva}
            onChange={setNueva}
            autoComplete="new-password"
          />
          <div className="flex gap-2">
            <Button type="submit" size="sm" className="toque" disabled={ocupado}>
              Guardar
            </Button>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="toque"
              onClick={() => setRestableciendo(false)}
            >
              Cancelar
            </Button>
          </div>
        </form>
      )}
      <AvisoError texto={error} />
    </li>
  )
}

function Usuarios() {
  const { usuario: yo } = useSesion()
  const [usuarios, setUsuarios] = useState<UsuarioAdmin[] | null>(null)
  const [errorCarga, setErrorCarga] = useState('')
  const [correo, setCorreo] = useState('')
  const [nombre, setNombre] = useState('')
  const [contrasena, setContrasena] = useState('')
  const [errorAlta, setErrorAlta] = useState('')
  const [creando, setCreando] = useState(false)

  const cargar = useCallback(() => {
    api
      .getUsuarios()
      .then((r) => setUsuarios(r.usuarios))
      .catch((err) => setErrorCarga(mensaje(err)))
  }, [])

  useEffect(() => {
    cargar()
  }, [cargar])

  const crear = async (e: FormEvent) => {
    e.preventDefault()
    const invalido = validarNuevoUsuario(correo, nombre, contrasena)
    if (invalido) {
      setErrorAlta(invalido)
      return
    }
    setErrorAlta('')
    setCreando(true)
    try {
      const { usuario } = await api.crearUsuario({
        correo: correo.trim(),
        nombre: nombre.trim(),
        contrasena,
      })
      setUsuarios((lista) => [...(lista ?? []), usuario])
      setCorreo('')
      setNombre('')
      setContrasena('')
      toast.success(`Usuario ${usuario.correo} creado`)
    } catch (err) {
      setErrorAlta(mensaje(err))
    } finally {
      setCreando(false)
    }
  }

  const reemplazar = (u: UsuarioAdmin) =>
    setUsuarios((lista) => (lista ?? []).map((x) => (x.id === u.id ? u : x)))

  return (
    <>
      <Card>
        <CardHeader>
          <CardTitle>Cuentas{usuarios ? ` (${usuarios.length})` : ''}</CardTitle>
          <CardDescription>Personas con acceso a esta instalación.</CardDescription>
        </CardHeader>
        <CardContent>
          {errorCarga && <AvisoError texto={errorCarga} />}
          {!errorCarga && usuarios === null && (
            <p role="status" className="text-sm text-slate-600 dark:text-slate-400">
              Cargando usuarios…
            </p>
          )}
          {usuarios && (
            <ul className="divide-y divide-slate-200 dark:divide-slate-800">
              {usuarios.map((u) => (
                <FilaUsuario key={u.id} usuario={u} esYo={u.id === yo?.id} alCambiar={reemplazar} />
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Crear usuario</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={crear} noValidate className="max-w-sm space-y-4">
            <Campo etiqueta="Nombre" value={nombre} onChange={setNombre} autoComplete="off" />
            <Campo
              etiqueta="Correo"
              type="email"
              value={correo}
              onChange={setCorreo}
              autoComplete="off"
            />
            <Campo
              etiqueta="Contraseña inicial"
              type="password"
              value={contrasena}
              onChange={setContrasena}
              autoComplete="new-password"
              ayuda={`Al menos ${LONGITUD_MINIMA_CONTRASENA} caracteres.`}
            />
            <AvisoError texto={errorAlta} />
            <Button type="submit" disabled={creando}>
              {creando ? 'Creando…' : 'Crear usuario'}
            </Button>
          </form>
        </CardContent>
      </Card>
    </>
  )
}

export function CuentaView() {
  const { usuario } = useSesion()
  const urlInstancia = typeof window !== 'undefined' ? window.location.origin : ''
  const [copiado, setCopiado] = useState(false)

  const copiarUrl = async () => {
    if (!urlInstancia) return
    try {
      await navigator.clipboard.writeText(urlInstancia)
      setCopiado(true)
      toast.success('Enlace copiado', {
        description: 'Pégalo en Ajustes → Cuenta web y sincronización en tu App Desktop.',
      })
      window.setTimeout(() => setCopiado(false), 2500)
    } catch {
      toast.error('No pude copiar el enlace automáticamente')
    }
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-3xl font-semibold text-slate-900 dark:text-white">Cuenta</h1>
        {usuario && (
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
            {usuario.nombre} · {usuario.correo}
          </p>
        )}
      </header>
      {urlInstancia && (
        <Card>
          <CardHeader>
            <CardTitle>Conectar con la App Desktop</CardTitle>
            <CardDescription>
              Si usas Modular Learning en tu ordenador, pega esta dirección en{' '}
              <strong>Ajustes → Cuenta web y sincronización</strong> para sincronizar tus
              asignaturas, cronogramas, repaso, guías y notas al abrir y cerrar la app.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap items-center gap-2">
              <code className="rounded-md border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-800 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200">
                {urlInstancia}
              </code>
              <Button type="button" size="sm" variant="outline" onClick={() => void copiarUrl()}>
                {copiado ? 'Copiado' : 'Copiar enlace'}
              </Button>
            </div>
          </CardContent>
        </Card>
      )}
      <CambiarContrasena />
      <SesionesAbiertas />
      {usuario?.es_admin && (
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Las cuentas de otras personas se gestionan en{' '}
          <Link
            to="/usuarios"
            className="font-medium text-indigo-700 underline underline-offset-2 dark:text-indigo-300"
          >
            Usuarios
          </Link>
          .
        </p>
      )}
    </div>
  )
}

const TEXTO_REGISTRO = {
  cerrado: {
    titulo: 'Registro cerrado',
    texto:
      'Solo tú creas las cuentas. Para que cada persona cree la suya, define ML_CODIGO_REGISTRO (con código de invitación) o ML_REGISTRO_ABIERTO=1 en el servidor y reinícialo.',
  },
  codigo: {
    titulo: 'Registro con código de invitación',
    texto:
      'Quien tenga el código de ML_CODIGO_REGISTRO puede crear su cuenta desde la pantalla de acceso.',
  },
  abierto: {
    titulo: 'Registro abierto',
    texto:
      'Cualquiera que llegue a este servidor puede crear su cuenta. Todas las cuentas usan tu clave de IA.',
  },
} as const

function CuotasIA() {
  const [usuarioLimite, setUsuarioLimite] = useState('')
  const [adminLimite, setAdminLimite] = useState('')
  const [maximo, setMaximo] = useState<number | null>(null)
  const [cargando, setCargando] = useState(true)
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let activo = true
    api
      .getCuotasIA()
      .then((c) => {
        if (!activo) return
        setUsuarioLimite(String(c.usuario))
        setAdminLimite(String(c.admin))
        setMaximo(c.maximo)
      })
      .catch((err) => {
        if (activo) setError(mensaje(err))
      })
      .finally(() => {
        if (activo) setCargando(false)
      })
    return () => {
      activo = false
    }
  }, [])

  const guardar = async (e: FormEvent) => {
    e.preventDefault()
    const u = Number(usuarioLimite)
    const a = Number(adminLimite)
    const tope = maximo ?? 2000
    if (!Number.isInteger(u) || u < 1 || u > tope) {
      setError(`El límite diario para usuarios debe ser un entero entre 1 y ${tope}.`)
      return
    }
    if (!Number.isInteger(a) || a < 1 || a > tope) {
      setError(`El límite diario para administradores debe ser un entero entre 1 y ${tope}.`)
      return
    }
    setError('')
    setGuardando(true)
    try {
      const res = await api.guardarCuotasIA({ usuario: u, admin: a })
      setUsuarioLimite(String(res.usuario))
      setAdminLimite(String(res.admin))
      setMaximo(res.maximo)
      toast.success('Cuotas de IA actualizadas')
    } catch (err) {
      setError(mensaje(err))
    } finally {
      setGuardando(false)
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Cuotas diarias de IA</CardTitle>
        <CardDescription>
          Consultas máximas de IA por día para cada rol. Tope máximo de seguridad:{' '}
          {maximo ?? '…'} consultas/día.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {cargando ? (
          <p role="status" className="text-sm text-slate-600 dark:text-slate-400">
            Cargando cuotas…
          </p>
        ) : (
          <form onSubmit={guardar} noValidate className="max-w-sm space-y-4">
            <Campo
              etiqueta="Límite diario para usuarios"
              type="number"
              value={usuarioLimite}
              onChange={setUsuarioLimite}
              ayuda={maximo ? `Entre 1 y ${maximo} consultas por día.` : undefined}
            />
            <Campo
              etiqueta="Límite diario para administradores"
              type="number"
              value={adminLimite}
              onChange={setAdminLimite}
              ayuda={maximo ? `Entre 1 y ${maximo} consultas por día.` : undefined}
            />
            <AvisoError texto={error} />
            <Button type="submit" disabled={guardando}>
              {guardando ? 'Guardando…' : 'Guardar cuotas'}
            </Button>
          </form>
        )}
      </CardContent>
    </Card>
  )
}

/** Gestión de cuentas del administrador (ruta `/usuarios`). */
export function UsuariosView() {
  const { autenticacion, usuario, registro } = useSesion()
  if (!autenticacion || !usuario?.es_admin) return <Navigate to="/" replace />
  const estado = TEXTO_REGISTRO[registro]
  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-3xl font-semibold text-slate-900 dark:text-white">Usuarios</h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
          Crea cuentas, desactívalas, restablece su contraseña, ajusta las cuotas de IA y revisa la actividad.
        </p>
      </header>
      <div className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
        <p className="text-sm font-medium text-slate-900 dark:text-slate-100">{estado.titulo}</p>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{estado.texto}</p>
      </div>
      <CuotasIA />
      <Usuarios />
      <ActividadReciente />
    </div>
  )
}
