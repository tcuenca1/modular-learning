import { useId, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { ArrowLeft, Eye, EyeOff } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api } from '@/api/client'
import type { Usuario } from '@/api/types'
import { ThemeToggle } from '@/components/ThemeToggle'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { LONGITUD_MINIMA_CONTRASENA, validarLogin, validarRegistro } from '@/lib/auth'

interface LoginViewProps {
  alAcceder: (usuario: Usuario) => void
  /** El servidor permite que cada persona cree su cuenta */
  registro?: boolean
  /** El registro pide un código de invitación */
  registroConCodigo?: boolean
  /** Abrir directamente el formulario de cuenta nueva */
  crear?: boolean
}

const ETIQUETA = 'text-sm font-medium text-slate-800 dark:text-slate-200'

export function LoginView({
  alAcceder,
  registro = false,
  registroConCodigo = false,
  crear = false,
}: LoginViewProps) {
  const id = useId()
  const idNombre = `${id}-nombre`
  const idCorreo = `${id}-correo`
  const idContrasena = `${id}-contrasena`
  const idConfirmacion = `${id}-confirmacion`
  const idCodigo = `${id}-codigo`
  const idError = `${id}-error`
  const idAyuda = `${id}-ayuda`
  const [modo, setModo] = useState<'entrar' | 'crear'>(crear ? 'crear' : 'entrar')
  const [nombre, setNombre] = useState('')
  const [correo, setCorreo] = useState('')
  const [contrasena, setContrasena] = useState('')
  const [confirmacion, setConfirmacion] = useState('')
  const [codigo, setCodigo] = useState('')
  const [verContrasena, setVerContrasena] = useState(false)
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)
  const refNombre = useRef<HTMLInputElement>(null)
  const refCorreo = useRef<HTMLInputElement>(null)
  const refContrasena = useRef<HTMLInputElement>(null)
  const creando = modo === 'crear'

  const cambiarModo = () => {
    setModo(creando ? 'entrar' : 'crear')
    setError('')
    setContrasena('')
    setConfirmacion('')
    // El primer campo del formulario nuevo recibe el foco tras pintarse
    requestAnimationFrame(() => (creando ? refCorreo : refNombre).current?.focus())
  }

  const enviar = async (e: FormEvent) => {
    e.preventDefault()
    if (enviando) return
    const invalido = creando
      ? validarRegistro(nombre, correo, contrasena, confirmacion, registroConCodigo ? codigo : null)
      : validarLogin(correo, contrasena)
    if (invalido) {
      setError(invalido)
      if (!creando) (correo.trim() ? refContrasena : refCorreo).current?.focus()
      return
    }
    setError('')
    setEnviando(true)
    try {
      const { usuario } = creando
        ? await api.registrarse({
            correo: correo.trim(),
            nombre: nombre.trim(),
            contrasena,
            ...(registroConCodigo ? { codigo: codigo.trim() } : {}),
          })
        : await api.login({ correo: correo.trim(), contrasena })
      alAcceder(usuario)
    } catch (err) {
      const respaldo = creando
        ? 'No pude crear la cuenta. Inténtalo de nuevo.'
        : 'No pude iniciar sesión. Inténtalo de nuevo.'
      setError(err instanceof Error ? err.message : respaldo)
      if (!creando) {
        setContrasena('')
        refContrasena.current?.focus()
      }
      setEnviando(false)
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 px-4 text-slate-900 antialiased dark:bg-slate-950 dark:text-slate-100">
      <div className="flex items-center justify-between pt-3">
        <Link
          to="/"
          className="inline-flex min-h-11 items-center gap-1.5 rounded-md px-1 text-sm text-slate-600 hover:text-slate-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 dark:text-slate-400 dark:hover:text-slate-100"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden />
          Inicio
        </Link>
        <ThemeToggle compacto />
      </div>
      <main className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center pb-16">
        <div className="mb-8 flex items-center gap-3">
          <img src="/favicon.svg" alt="" className="h-10 w-10 shrink-0" />
          <div className="leading-tight">
            <h1 className="font-display text-2xl font-semibold text-slate-900 dark:text-slate-50">
              Modular Learning
            </h1>
            <p className="text-sm text-slate-600 dark:text-slate-400">
              {creando ? 'Crea tu cuenta' : 'Inicia sesión para continuar'}
            </p>
          </div>
        </div>

        <form
          onSubmit={enviar}
          noValidate
          aria-busy={enviando}
          className="space-y-4 rounded-lg border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900"
        >
          {creando && (
            <div className="space-y-1.5">
              <label htmlFor={idNombre} className={ETIQUETA}>
                Nombre
              </label>
              <Input
                ref={refNombre}
                id={idNombre}
                type="text"
                name="nombre"
                autoComplete="name"
                required
                maxLength={80}
                value={nombre}
                onChange={(e) => setNombre(e.target.value)}
                className="h-11 text-base"
              />
            </div>
          )}

          <div className="space-y-1.5">
            <label htmlFor={idCorreo} className={ETIQUETA}>
              {creando ? 'Correo' : 'Correo o usuario'}
            </label>
            <Input
              ref={refCorreo}
              id={idCorreo}
              type="text"
              name="correo"
              autoComplete={creando ? 'email' : 'username'}
              inputMode="email"
              autoCapitalize="none"
              autoCorrect="off"
              spellCheck={false}
              autoFocus
              required
              value={correo}
              onChange={(e) => setCorreo(e.target.value)}
              aria-describedby={error ? idError : undefined}
              className="h-11 text-base"
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor={idContrasena} className={ETIQUETA}>
              Contraseña
            </label>
            <div className="relative">
              <Input
                ref={refContrasena}
                id={idContrasena}
                type={verContrasena ? 'text' : 'password'}
                name="contrasena"
                autoComplete={creando ? 'new-password' : 'current-password'}
                required
                value={contrasena}
                onChange={(e) => setContrasena(e.target.value)}
                aria-describedby={creando ? idAyuda : error ? idError : undefined}
                className="h-11 pr-12 text-base"
              />
              <button
                type="button"
                onClick={() => setVerContrasena((v) => !v)}
                aria-pressed={verContrasena}
                aria-label="Mostrar contraseña"
                className="absolute inset-y-0 right-0 flex w-11 cursor-pointer items-center justify-center rounded-md text-slate-600 hover:text-slate-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 dark:text-slate-400 dark:hover:text-slate-100"
              >
                {verContrasena ? (
                  <EyeOff className="h-4 w-4" aria-hidden />
                ) : (
                  <Eye className="h-4 w-4" aria-hidden />
                )}
              </button>
            </div>
            {creando && (
              <p id={idAyuda} className="text-xs text-slate-600 dark:text-slate-400">
                Mínimo {LONGITUD_MINIMA_CONTRASENA} caracteres.
              </p>
            )}
          </div>

          {creando && (
            <div className="space-y-1.5">
              <label htmlFor={idConfirmacion} className={ETIQUETA}>
                Repite la contraseña
              </label>
              <Input
                id={idConfirmacion}
                type={verContrasena ? 'text' : 'password'}
                name="confirmacion"
                autoComplete="new-password"
                required
                value={confirmacion}
                onChange={(e) => setConfirmacion(e.target.value)}
                className="h-11 text-base"
              />
            </div>
          )}

          {creando && registroConCodigo && (
            <div className="space-y-1.5">
              <label htmlFor={idCodigo} className={ETIQUETA}>
                Código de invitación
              </label>
              <Input
                id={idCodigo}
                type="text"
                name="codigo"
                autoComplete="off"
                autoCapitalize="none"
                spellCheck={false}
                required
                value={codigo}
                onChange={(e) => setCodigo(e.target.value)}
                className="h-11 text-base"
              />
            </div>
          )}

          <div id={idError} role="alert" className="min-h-0">
            {error && (
              <p className="rounded-md bg-rose-50 px-3 py-2 text-sm text-rose-800 dark:bg-rose-950/50 dark:text-rose-200">
                {error}
              </p>
            )}
          </div>

          <Button type="submit" size="lg" className="h-11 w-full" disabled={enviando}>
            {creando
              ? enviando
                ? 'Creando cuenta…'
                : 'Crear cuenta'
              : enviando
                ? 'Entrando…'
                : 'Entrar'}
          </Button>
        </form>

        {registro && (
          <p className="mt-4 text-center text-sm text-slate-600 dark:text-slate-400">
            {creando ? '¿Ya tienes cuenta?' : '¿No tienes cuenta?'}{' '}
            <button
              type="button"
              onClick={cambiarModo}
              disabled={enviando}
              className="inline-flex min-h-11 cursor-pointer items-center rounded-md px-1 font-medium text-indigo-700 underline underline-offset-2 hover:text-indigo-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 dark:text-indigo-300 dark:hover:text-indigo-100"
            >
              {creando ? 'Inicia sesión' : 'Crear cuenta'}
            </button>
          </p>
        )}

        <nav
          aria-label="Información legal"
          className="mt-6 flex items-center justify-center gap-4 text-xs text-slate-500 dark:text-slate-400"
        >
          <Link
            to="/privacidad"
            className="underline underline-offset-2 hover:text-slate-900 dark:hover:text-slate-200"
          >
            Privacidad
          </Link>
          <span aria-hidden>·</span>
          <Link
            to="/terminos"
            className="underline underline-offset-2 hover:text-slate-900 dark:hover:text-slate-200"
          >
            Términos de uso
          </Link>
        </nav>
      </main>
    </div>
  )
}
