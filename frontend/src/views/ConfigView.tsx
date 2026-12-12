import React, { useEffect, useRef, useState } from 'react'
import {
  AlertCircle,
  CheckCircle2,
  Download,
  ExternalLink,
  Folder,
  FolderOpen,
  HardDrive,
  KeyRound,
  Palette,
  RefreshCw,
  Save,
  Upload,
} from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import { TarjetaSyncDesktop } from '@/components/TarjetaSyncDesktop'
import type { ActualizacionDesktopResponse, Configuracion } from '@/api/types'
import { ThemeToggle } from '@/components/ThemeToggle'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import {
  abrirArchivoLocal,
  abrirEnlaceExterno,
  cerrarAppDesktop,
  descargarArchivo,
  elegirCarpetaNativa,
  esEscritorio,
} from '@/lib/desktop'

export function ConfigView() {
  const [config, setConfig] = useState<Configuracion | null>(null)
  const [carpetaMaterial, setCarpetaMaterial] = useState('')
  const [rutaObsidian, setRutaObsidian] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [exportando, setExportando] = useState(false)
  const [importando, setImportando] = useState(false)
  const inputImportarRef = useRef<HTMLInputElement | null>(null)
  const [actualizacion, setActualizacion] = useState<ActualizacionDesktopResponse | null>(null)
  const [buscandoActualizacion, setBuscandoActualizacion] = useState(false)
  const [instalandoActualizacion, setInstalandoActualizacion] = useState(false)
  const [proveedorIA, setProveedorIA] = useState<'gemini' | 'openai'>('gemini')
  const [apiKeyIA, setApiKeyIA] = useState('')
  const [baseUrlIA, setBaseUrlIA] = useState('')
  const [guardandoIA, setGuardandoIA] = useState(false)

  useEffect(() => {
    async function loadConfig() {
      try {
        setLoading(true)
        const data = await api.getConfig()
        setConfig(data)
        setCarpetaMaterial(data.carpeta_material || '')
        setRutaObsidian(data.ruta_obsidian || '')
        if (data.proveedor_ia === 'openai' || data.proveedor_ia === 'gemini') {
          setProveedorIA(data.proveedor_ia)
        }
      } catch (err) {
        toast.error('No pude leer la configuración', {
          description: err instanceof Error ? err.message : String(err),
        })
      } finally {
        setLoading(false)
      }
    }
    loadConfig()
  }, [])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!carpetaMaterial.trim()) {
      toast.error('Revisa las rutas', {
        description: 'La ruta de la carpeta de material no puede estar vacía.',
      })
      return
    }

    if (!rutaObsidian.trim()) {
      toast.error('Revisa las rutas', {
        description: 'La carpeta de notas no puede estar vacía.',
      })
      return
    }

    try {
      setSaving(true)
      const res = await api.saveConfig({
        carpeta_material: carpetaMaterial.trim(),
        ruta_obsidian: rutaObsidian.trim(),
      })
      setConfig(res)
      toast.success('Configuración guardada', {
        description: 'Las rutas locales han sido verificadas y guardadas.',
      })
    } catch (err) {
      toast.error('No pude guardar la configuración', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setSaving(false)
    }
  }

  const handleGuardarIA = async (e: React.FormEvent) => {
    e.preventDefault()
    if (proveedorIA === 'gemini' && !apiKeyIA.trim()) {
      toast.error('Falta la clave de API', {
        description: 'Introduce tu clave de Google Gemini para activarla.',
      })
      return
    }
    if (proveedorIA === 'openai' && !apiKeyIA.trim() && !baseUrlIA.trim()) {
      toast.error('Faltan datos del proveedor', {
        description: 'Introduce la clave de API o la URL de tu servidor local (ej. Ollama).',
      })
      return
    }
    try {
      setGuardandoIA(true)
      const res = await api.saveConfigIA({
        proveedor: proveedorIA,
        api_key: apiKeyIA.trim(),
        base_url: proveedorIA === 'openai' && baseUrlIA.trim() ? baseUrlIA.trim() : undefined,
      })
      setConfig((prev) =>
        prev
          ? { ...prev, ia_configurada: res.ia_configurada, proveedor_ia: res.proveedor_ia }
          : prev
      )
      setApiKeyIA('')
      toast.success('Inteligencia Artificial configurada', {
        description: 'La clave se guardó localmente y ya está activa.',
      })
    } catch (err) {
      toast.error('No pude guardar la clave de IA', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setGuardandoIA(false)
    }
  }

  const handleElegirCarpeta = async (campo: 'material' | 'obsidian') => {
    const titulo =
      campo === 'material' ? 'Seleccionar carpeta de material' : 'Seleccionar bóveda de Obsidian'
    const ruta = await elegirCarpetaNativa(titulo)
    if (!ruta) return
    if (campo === 'material') {
      setCarpetaMaterial(ruta)
    } else {
      setRutaObsidian(ruta)
    }
  }

  const handleExportarNotas = async () => {
    try {
      setExportando(true)
      const { blob, filename } = await api.exportarNotasZip()
      const res = await descargarArchivo(filename, blob, 'application/zip')
      if (!res.guardado) {
        toast.error('No se pudo guardar el archivo en Descargas.')
        return
      }
      toast.success('Notas exportadas', {
        description: res.ruta ? `Guardado en ${res.ruta}` : `Se descargó ${filename}.`,
        ...(res.ruta
          ? {
              action: {
                label: 'Abrir archivo',
                onClick: () => void abrirArchivoLocal(res.ruta!),
              },
            }
          : {}),
      })
    } catch (err) {
      toast.error('No se pudieron exportar las notas', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setExportando(false)
    }
  }

  if (loading) {
    return (
      <div className="flex h-96 items-center justify-center">
        <div className="flex flex-col items-center gap-2">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
          <p className="text-sm text-slate-500">Cargando configuración…</p>
        </div>
      </div>
    )
  }

  const modoLocal = Boolean(config?.modo_local)
  const matExiste =
    config?.existe_carpeta_material ?? config?.carpeta_material_existe ?? false
  const obsExiste =
    config?.existe_ruta_obsidian ?? config?.ruta_obsidian_existe ?? false

  return (
    <div className="space-y-8 pb-12 max-w-4xl mx-auto">
      <div>
        <h1 className="text-3xl font-semibold text-slate-900 dark:text-white">
          Configuración
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          {modoLocal
            ? 'Dónde está tu material de clase, apariencia de la aplicación y modo de trabajo.'
            : 'Apariencia de la aplicación, uso de la IA y exportación de tus notas.'}
        </p>
      </div>

      {/* Selector de Apariencia / Tema */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Palette className="h-5 w-5 text-indigo-500" />
            Apariencia
          </CardTitle>
          <CardDescription>
            Elige el tema visual: claro, oscuro o sincronizado automáticamente con tu sistema operativo.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ThemeToggle compacto={false} />
        </CardContent>
      </Card>

      {/* Uso de la IA hoy (solo con cuentas y cuota activa) */}
      {config?.cuota_ia && (
        <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-baseline justify-between gap-3 text-sm">
            <p className="font-semibold text-slate-900 dark:text-slate-100">Uso de la IA hoy</p>
            <p className="font-mono text-xs text-slate-600 dark:text-slate-400">
              {config.cuota_ia.usadas} de {config.cuota_ia.limite} consultas
            </p>
          </div>
          <div
            role="progressbar"
            aria-label="Consultas de IA usadas hoy"
            aria-valuemin={0}
            aria-valuemax={config.cuota_ia.limite}
            aria-valuenow={Math.min(config.cuota_ia.usadas, config.cuota_ia.limite)}
            className="mt-3 h-2 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800"
          >
            <div
              className="h-full rounded-full bg-indigo-600 dark:bg-indigo-400"
              style={{
                width: `${Math.min(100, (config.cuota_ia.usadas / config.cuota_ia.limite) * 100)}%`,
              }}
            />
          </div>
          <p className="mt-2 text-xs text-slate-600 dark:text-slate-400">
            Cada explicación, duda, cuestionario o archivo procesado cuenta como una consulta.
            El contador vuelve a cero cada día.
          </p>
        </div>
      )}

      {/* Aviso: falta la clave de la IA */}
      {config?.ia_configurada === false && (
        <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-4 dark:border-amber-900 dark:bg-amber-950/30">
          <div className="flex items-start gap-3">
            <AlertCircle className="h-5 w-5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
            <div className="text-xs space-y-1">
              <p className="font-semibold text-amber-950 dark:text-amber-200">
                La IA no está configurada
              </p>
              <p className="text-slate-600 dark:text-slate-300">
                {config.proveedor_ia === 'openai' ? (
                  <>
                    Falta la clave del proveedor compatible con OpenAI (<code>OPENAI_API_KEY</code>,
                    o <code>OPENAI_BASE_URL</code> si es un servidor local).
                  </>
                ) : (
                  <>
                    Falta la clave de Gemini (<code>GEMINI_API_KEY</code>).
                  </>
                )}{' '}
                Puedes ver tus asignaturas,
                cronogramas y progreso, pero la tutoría, los cuestionarios, la ingesta de material y
                la lectura de sílabos no funcionarán hasta que la definas en el archivo <code>.env</code>{' '}
                y reinicies la aplicación.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Exportar e importar notas */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Download className="h-5 w-5 text-indigo-500" />
            Notas: exportar e importar
          </CardTitle>
          <CardDescription>
            Descarga todas tus notas en Markdown (.zip) para respaldo, o importa archivos .md y
            paquetes .zip sin consumir cuota de IA.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap items-center gap-3">
          <input
            ref={inputImportarRef}
            type="file"
            accept=".md,.zip"
            aria-label="Seleccionar archivo .md o .zip para importar notas"
            className="sr-only"
            onChange={(e) => {
              const archivo = e.target.files?.[0] || null
              e.target.value = ''
              if (!archivo) return
              void (async () => {
                try {
                  setImportando(true)
                  const res = await api.importarNotas(archivo)
                  const partes = [
                    res.importadas === 1 ? '1 nota importada' : `${res.importadas} notas importadas`,
                  ]
                  if (res.omitidas > 0) {
                    partes.push(
                      res.omitidas === 1
                        ? '1 omitida por duplicado'
                        : `${res.omitidas} omitidas por duplicado`
                    )
                  }
                  toast.success('Importación completada', { description: partes.join(' · ') })
                } catch (err) {
                  toast.error('No se pudieron importar las notas', {
                    description: err instanceof Error ? err.message : String(err),
                  })
                } finally {
                  setImportando(false)
                }
              })()
            }}
          />
          <Button
            type="button"
            variant="outline"
            onClick={handleExportarNotas}
            disabled={exportando}
            className="gap-2"
          >
            <Download className="h-4 w-4" />
            {exportando ? 'Preparando archivo…' : 'Descargar todas las notas (.zip)'}
          </Button>
          <Button
            type="button"
            variant="outline"
            onClick={() => inputImportarRef.current?.click()}
            disabled={importando}
            className="gap-2"
          >
            <Upload className="h-4 w-4" />
            {importando ? 'Importando…' : 'Importar notas (.zip / .md)'}
          </Button>
        </CardContent>
      </Card>

      {/* Actualizaciones de escritorio */}
      {modoLocal && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <RefreshCw className="h-5 w-5 text-indigo-500" />
              Actualizaciones
            </CardTitle>
            <CardDescription>
              Comprueba si hay una nueva versión publicada en GitHub Releases y actualiza en un clic
              con verificación SHA-256.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex flex-wrap items-center gap-3">
              <Button
                type="button"
                variant="outline"
                disabled={buscandoActualizacion || instalandoActualizacion}
                onClick={() => {
                  void (async () => {
                    try {
                      setBuscandoActualizacion(true)
                      const res = await api.getActualizacionDesktop(true)
                      setActualizacion(res)
                      if (res.error) {
                        toast.error('No se pudo comprobar actualizaciones', {
                          description: res.error,
                        })
                      } else if (res.disponible) {
                        toast.success(`Nueva versión disponible: v${res.version_nueva}`)
                      } else {
                        toast.info(`Ya tienes la versión más reciente (v${res.version_actual}).`)
                      }
                    } catch (err) {
                      toast.error('Error al buscar actualizaciones', {
                        description: err instanceof Error ? err.message : String(err),
                      })
                    } finally {
                      setBuscandoActualizacion(false)
                    }
                  })()
                }}
                className="gap-2"
              >
                <RefreshCw className={`h-4 w-4 ${buscandoActualizacion ? 'animate-spin' : ''}`} />
                {buscandoActualizacion ? 'Comprobando…' : 'Buscar actualizaciones'}
              </Button>

              {actualizacion?.disponible && actualizacion.descarga_url && (
                <Button
                  type="button"
                  disabled={instalandoActualizacion}
                  onClick={() => {
                    void (async () => {
                      try {
                        setInstalandoActualizacion(true)
                        const res = await api.instalarActualizacionDesktop()
                        toast.success('Instalador verificado', { description: res.mensaje })
                        setTimeout(() => {
                          void cerrarAppDesktop()
                        }, 1200)
                      } catch (err) {
                        toast.error('No se pudo instalar la actualización', {
                          description: err instanceof Error ? err.message : String(err),
                        })
                        setInstalandoActualizacion(false)
                      }
                    })()
                  }}
                  className="gap-2 bg-indigo-600 text-white hover:bg-indigo-500"
                >
                  <Download className="h-4 w-4" />
                  {instalandoActualizacion
                    ? 'Descargando y verificando…'
                    : `Actualizar a v${actualizacion.version_nueva}`}
                </Button>
              )}

              {actualizacion?.disponible && actualizacion.url_release && (
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    const url = actualizacion.url_release!
                    if (!abrirEnlaceExterno(url)) {
                      window.open(url, '_blank', 'noopener,noreferrer')
                    }
                  }}
                  className="gap-1.5 text-xs"
                >
                  <ExternalLink className="h-3.5 w-3.5" />
                  Ver novedades
                </Button>
              )}
            </div>

            {actualizacion && !actualizacion.error && (
              <p className="text-xs text-slate-600 dark:text-slate-400">
                {actualizacion.disponible
                  ? `Versión instalada: v${actualizacion.version_actual} · Disponible: v${actualizacion.version_nueva}`
                  : `Estás al día con la versión v${actualizacion.version_actual}.`}
              </p>
            )}
          </CardContent>
        </Card>
      )}

      {/* Formulario de carpetas locales y clave de IA (solo en modo local/escritorio) */}
      {modoLocal && (
        <>
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <KeyRound className="h-5 w-5 text-indigo-500" />
                Inteligencia Artificial
              </CardTitle>
              <CardDescription>
                Configura tu clave de API sin editar archivos manualmente. Se guarda solo en tu equipo.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleGuardarIA} className="space-y-4">
                <div className="flex items-center gap-2 text-xs">
                  {config?.ia_configurada ? (
                    <span className="inline-flex items-center gap-1.5 font-medium text-emerald-700 dark:text-emerald-400">
                      <CheckCircle2 className="h-4 w-4" />
                      Clave configurada ({config.proveedor_ia === 'openai' ? 'Compatible OpenAI' : 'Google Gemini'})
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1.5 font-medium text-amber-700 dark:text-amber-400">
                      <AlertCircle className="h-4 w-4" />
                      Sin clave configurada todavía
                    </span>
                  )}
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <label htmlFor="config-ia-proveedor" className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                      Proveedor
                    </label>
                    <select
                      id="config-ia-proveedor"
                      value={proveedorIA}
                      onChange={(e) => setProveedorIA(e.target.value as 'gemini' | 'openai')}
                      className="h-9 w-full rounded-md border border-slate-200 bg-white px-3 text-xs text-slate-900 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-100"
                    >
                      <option value="gemini">Google Gemini (por defecto)</option>
                      <option value="openai">Compatible con OpenAI (OpenAI, Groq, Ollama…)</option>
                    </select>
                  </div>

                  <div className="space-y-1.5">
                    <label htmlFor="config-ia-key" className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                      Clave de API
                    </label>
                    <Input
                      id="config-ia-key"
                      type="password"
                      autoComplete="off"
                      value={apiKeyIA}
                      onChange={(e) => setApiKeyIA(e.target.value)}
                      placeholder={config?.ia_configurada ? 'Escribe una nueva clave para reemplazarla' : 'Pega aquí tu API key'}
                      className="font-mono text-xs"
                    />
                  </div>
                </div>

                {proveedorIA === 'openai' && (
                  <div className="space-y-1.5">
                    <label htmlFor="config-ia-url" className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                      URL base (opcional)
                    </label>
                    <Input
                      id="config-ia-url"
                      value={baseUrlIA}
                      onChange={(e) => setBaseUrlIA(e.target.value)}
                      placeholder="Ej. https://api.openai.com/v1 o http://localhost:11434/v1"
                      className="font-mono text-xs"
                    />
                  </div>
                )}

                <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                  {proveedorIA === 'gemini' ? (
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">
                      ¿No tienes clave? Créala gratis en{' '}
                      <a
                        href="https://aistudio.google.com/apikey"
                        target="_blank"
                        rel="noreferrer noopener"
                        className="font-medium text-indigo-600 underline hover:text-indigo-500 dark:text-indigo-400"
                      >
                        Google AI Studio
                      </a>{' '}
                      (Iniciar sesión → «Create API key» → pegar aquí).
                    </p>
                  ) : (
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">
                      Compatible con OpenAI, Groq, OpenRouter, DeepSeek, Ollama o LM Studio.
                    </p>
                  )}
                  <Button type="submit" disabled={guardandoIA} size="sm" className="gap-2 shrink-0">
                    <Save className="h-4 w-4" />
                    {guardandoIA ? 'Guardando…' : 'Guardar configuración de IA'}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Carpetas</CardTitle>
              <CardDescription>
                Usa rutas completas o selecciónalas directamente desde tu equipo.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className="space-y-6">
                <div className="space-y-2">
                  <label htmlFor="config-carpeta-material" className="text-xs font-semibold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
                    <Folder className="h-3.5 w-3.5 text-indigo-500" />
                    Carpeta de material
                  </label>
                  <div className="flex gap-2">
                    <Input
                      id="config-carpeta-material"
                      value={carpetaMaterial}
                      onChange={(e) => setCarpetaMaterial(e.target.value)}
                      placeholder="Ej. C:/Users/tu_usuario/Estudios"
                      className="font-mono text-xs"
                      required
                    />
                    {esEscritorio() && (
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => void handleElegirCarpeta('material')}
                        className="shrink-0 gap-1.5"
                      >
                        <FolderOpen className="h-4 w-4" />
                        Examinar…
                      </Button>
                    )}
                  </div>
                  <p className="text-[11px] text-slate-500">
                    <span className={matExiste ? 'text-emerald-700 dark:text-emerald-400' : 'text-amber-700 dark:text-amber-400'}>
                      {matExiste ? 'La carpeta existe.' : 'Esta carpeta no existe todavía.'}
                    </span>{' '}
                    Dentro debe haber una subcarpeta por asignatura.
                  </p>
                </div>

                <div className="space-y-2">
                  <label htmlFor="config-ruta-obsidian" className="text-xs font-semibold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
                    <HardDrive className="h-3.5 w-3.5 text-purple-500" />
                    Carpeta de notas (Obsidian)
                  </label>
                  <div className="flex gap-2">
                    <Input
                      id="config-ruta-obsidian"
                      value={rutaObsidian}
                      onChange={(e) => setRutaObsidian(e.target.value)}
                      placeholder="Ej. C:/Users/tu_usuario/Documents/Obsidian"
                      className="font-mono text-xs"
                      required
                    />
                    {esEscritorio() && (
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => void handleElegirCarpeta('obsidian')}
                        className="shrink-0 gap-1.5"
                      >
                        <FolderOpen className="h-4 w-4" />
                        Examinar…
                      </Button>
                    )}
                  </div>
                  <p className="text-[11px] text-slate-500">
                    <span className={obsExiste ? 'text-emerald-700 dark:text-emerald-400' : 'text-amber-700 dark:text-amber-400'}>
                      {obsExiste ? 'La carpeta existe.' : 'Esta carpeta no existe todavía.'}
                    </span>{' '}
                    Aquí se guardan las notas y las guías de cada tutoría: es la carpeta de tu bóveda en la app Obsidian.
                  </p>
                </div>

                <div className="flex justify-end pt-2">
                  <Button
                    type="submit"
                    disabled={saving}
                    className="gap-2 bg-indigo-600 hover:bg-indigo-500 text-white px-6"
                  >
                    {saving ? (
                      <>
                        <div className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
                        Guardando…
                      </>
                    ) : (
                      <>
                        <Save className="h-4 w-4" /> Guardar
                      </>
                    )}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          <TarjetaSyncDesktop />
        </>
      )}

      {/* Software libre (AGPL): quien use esta web puede obtener su código fuente */}
      <p className="text-center text-[11px] text-slate-500">
        Modular Learning es software libre bajo licencia AGPL-3.0.{' '}
        <a
          href="https://github.com/tcuenca1/modular-learning"
          target="_blank"
          rel="noreferrer noopener"
          className="underline hover:text-slate-700 dark:hover:text-slate-300"
        >
          Código fuente
        </a>
      </p>
    </div>
  )
}
