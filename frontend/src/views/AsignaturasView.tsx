import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Archive, ArchiveRestore, BookMarked, Check, Edit2, Folder, Plus, X } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { MateriaItem } from '@/api/types'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useConfirmar } from '@/hooks/useConfirmar'
import { buscarMateriaPorClave } from '@/lib/asignaturas'
import { cn } from '@/lib/utils'
import { MaterialView } from '@/views/MaterialView'
import { SilabosView } from '@/views/SilabosView'

const PESTANAS = [
  { id: 'clases', nombre: 'Clases', detalle: 'Administra tus clases, fechas y sílabos.' },
  { id: 'material', nombre: 'Material', detalle: 'Sube archivos de clase y consulta tus notas de estudio en Markdown.' },
  { id: 'proyectos', nombre: 'Proyectos', detalle: 'Supervisa el código y notas de proyectos de asignatura.' },
] as const

type Pestana = (typeof PESTANAS)[number]['id']

const FILTRO_ACTIVAS = '__activas__'
const FILTRO_ARCHIVADAS = '__archivadas__'

export function AsignaturasView() {
  const [params, setParams] = useSearchParams()
  const confirmar = useConfirmar()
  const [modoLocal, setModoLocal] = useState(false)

  useEffect(() => {
    let activo = true
    api
      .getConfig()
      .then((cfg) => {
        if (activo) setModoLocal(Boolean(cfg.modo_local))
      })
      .catch(() => {})
    return () => {
      activo = false
    }
  }, [])

  const pestanasVisibles = useMemo(
    () => PESTANAS.filter((p) => p.id !== 'proyectos' || modoLocal),
    [modoLocal]
  )

  // Retrocompatibilidad de pestañas
  const tabParam = params.get('tab')
  const activa: Pestana =
    tabParam === 'material'
      ? 'material'
      : tabParam === 'proyectos' && modoLocal
        ? 'proyectos'
        : 'clases' // 'cronogramas' o cualquier otro valor redirige a 'clases'

  const detalle = PESTANAS.find((p) => p.id === activa)?.detalle

  // Catálogo completo de asignaturas y carpetas
  const [materias, setMaterias] = useState<MateriaItem[]>([])
  const [carpetas, setCarpetas] = useState<string[]>([])
  const [filtroCarpeta, setFiltroCarpeta] = useState<string>(FILTRO_ACTIVAS)
  const [materiaActiva, setMateriaActiva] = useState<string>('')
  const materiaQueryInicial = useRef(params.get('materia'))

  // Acciones sobre la asignatura activa
  const [renombrando, setRenombrando] = useState(false)
  const [nuevoNombre, setNuevoNombre] = useState('')
  const [editandoCarpeta, setEditandoCarpeta] = useState(false)
  const [nuevaCarpetaMateria, setNuevaCarpetaMateria] = useState('')
  const [creando, setCreando] = useState(false)
  const [nombreNueva, setNombreNueva] = useState('')
  const [carpetaNueva, setCarpetaNueva] = useState('')
  const [guardandoNueva, setGuardandoNueva] = useState(false)

  const cargarMaterias = useCallback((seleccionarNombreOSlug?: string) => {
    return api
      .getMaterias()
      .then((res) => {
        const lista: MateriaItem[] =
          res.catalogo && res.catalogo.length > 0
            ? res.catalogo
            : (res.materias || []).map((m) => ({
                slug: m.toLowerCase().replace(/\s+/g, '-'),
                nombre: m,
                carpeta: '',
                archivada: false,
              }))
        setMaterias(lista)
        const carpetasServidor =
          res.carpetas && res.carpetas.length > 0
            ? res.carpetas
            : Array.from(new Set(lista.map((m) => (m.carpeta || '').trim()).filter(Boolean))).sort(
                (a, b) => a.localeCompare(b, 'es')
              )
        setCarpetas(carpetasServidor)

        if (lista.length > 0) {
          if (seleccionarNombreOSlug) {
            const match = buscarMateriaPorClave(lista, seleccionarNombreOSlug)
            if (match) {
              setMateriaActiva(match.slug)
              return
            }
          }
          setMateriaActiva((prev) => {
            if (prev && lista.some((m) => m.slug === prev)) return prev
            const queryMateria = materiaQueryInicial.current
            if (queryMateria) {
              const encontrada = buscarMateriaPorClave(lista, queryMateria)
              if (encontrada) return encontrada.slug
            }
            const primeraActiva = lista.find((m) => !m.archivada)
            return (primeraActiva || lista[0]).slug
          })
        } else {
          setMateriaActiva('')
        }
      })
      .catch((e) => {
        toast.error('No pude cargar el catálogo de asignaturas', {
          description: e instanceof Error ? e.message : String(e),
        })
      })
  }, [])

  useEffect(() => {
    void cargarMaterias()
  }, [cargarMaterias])

  const archivadasCount = useMemo(
    () => materias.filter((m) => Boolean(m.archivada)).length,
    [materias]
  )

  const materiasVisibles = useMemo(() => {
    if (filtroCarpeta === FILTRO_ARCHIVADAS) {
      return materias.filter((m) => Boolean(m.archivada))
    }
    if (filtroCarpeta === FILTRO_ACTIVAS) {
      return materias.filter((m) => !m.archivada)
    }
    return materias.filter(
      (m) => !m.archivada && (m.carpeta || '').toLowerCase() === filtroCarpeta.toLowerCase()
    )
  }, [materias, filtroCarpeta])

  // Si la asignatura activa no está en el filtro actual, usa la primera visible del filtro
  const materiaActivaEfectiva = useMemo(() => {
    if (materiasVisibles.some((m) => m.slug === materiaActiva)) return materiaActiva
    return materiasVisibles[0]?.slug || ''
  }, [materiasVisibles, materiaActiva])

  const materiaActivaObj = materiasVisibles.find((m) => m.slug === materiaActivaEfectiva)

  // La asignatura activa vive en la URL: sobrevive a recargas y se puede compartir el enlace
  useEffect(() => {
    if (!materiaActivaEfectiva) return
    setParams(
      (prev) => {
        if (prev.get('materia') === materiaActivaEfectiva) return prev
        const p = new URLSearchParams(prev)
        p.set('materia', materiaActivaEfectiva)
        return p
      },
      { replace: true }
    )
  }, [materiaActivaEfectiva, setParams])

  const cambiarTab = (pId: Pestana) => {
    const p = new URLSearchParams(params)
    if (pId === 'clases') {
      p.delete('tab')
    } else {
      p.set('tab', pId)
    }
    setParams(p, { replace: true })
  }

  const handleCrearMateria = async () => {
    const limpia = nombreNueva.trim()
    if (!limpia || guardandoNueva) return
    const carpeta = carpetaNueva.trim()
    setGuardandoNueva(true)
    try {
      await api.createMateria(limpia, carpeta)
      toast.success(`Asignatura "${limpia}" creada`, {
        description: carpeta
          ? `Guardada en la carpeta «${carpeta}».`
          : 'Ahora sube su sílabo o genera sus clases con IA.',
      })
      setCreando(false)
      setNombreNueva('')
      setCarpetaNueva('')
      if (carpeta) {
        setFiltroCarpeta(carpeta)
      } else if (filtroCarpeta === FILTRO_ARCHIVADAS) {
        setFiltroCarpeta(FILTRO_ACTIVAS)
      }
      await cargarMaterias(limpia)
    } catch (err) {
      toast.error('No se pudo crear la asignatura', {
        description: err instanceof Error ? err.message : String(err),
      })
    } finally {
      setGuardandoNueva(false)
    }
  }

  const handleRenombrar = async () => {
    const limpia = nuevoNombre.trim()
    if (!limpia || !materiaActivaObj || limpia === materiaActivaObj.nombre) {
      setRenombrando(false)
      return
    }
    try {
      await api.renombrarMateria(materiaActivaObj.slug, limpia)
      toast.success(`Asignatura renombrada a "${limpia}"`)
      setRenombrando(false)
      await cargarMaterias(limpia)
    } catch (err) {
      toast.error('No se pudo renombrar la asignatura', {
        description: err instanceof Error ? err.message : String(err),
      })
    }
  }

  const handleGuardarCarpeta = async () => {
    if (!materiaActivaObj) return
    const limpia = nuevaCarpetaMateria.trim()
    try {
      await api.actualizarMateria(materiaActivaObj.slug, { carpeta: limpia })
      toast.success(
        limpia
          ? `«${materiaActivaObj.nombre}» movida a «${limpia}»`
          : `«${materiaActivaObj.nombre}» sacada de su carpeta`
      )
      setEditandoCarpeta(false)
      if (limpia && filtroCarpeta !== FILTRO_ACTIVAS && filtroCarpeta !== FILTRO_ARCHIVADAS) {
        setFiltroCarpeta(limpia)
      }
      await cargarMaterias(materiaActivaObj.slug)
    } catch (err) {
      toast.error('No se pudo actualizar la carpeta', {
        description: err instanceof Error ? err.message : String(err),
      })
    }
  }

  const handleAlternarArchivo = async () => {
    if (!materiaActivaObj) return
    const vaAArchivar = !materiaActivaObj.archivada
    if (vaAArchivar) {
      const ok = await confirmar({
        titulo: `¿Archivar «${materiaActivaObj.nombre}»?`,
        descripcion:
          'Se ocultará de Hoy, Calendario y del repaso diario sin borrar tus clases ni tus notas. Podrás restaurarla cuando quieras desde Archivadas.',
        textoConfirmar: 'Archivar',
      })
      if (!ok) return
    }
    try {
      await api.actualizarMateria(materiaActivaObj.slug, { archivada: vaAArchivar })
      toast.success(
        vaAArchivar
          ? `«${materiaActivaObj.nombre}» archivada`
          : `«${materiaActivaObj.nombre}» restaurada`
      )
      await cargarMaterias()
    } catch (err) {
      toast.error('No se pudo cambiar el estado de archivo', {
        description: err instanceof Error ? err.message : String(err),
      })
    }
  }

  const handleArchivarCarpetaActual = async () => {
    if (filtroCarpeta === FILTRO_ACTIVAS || filtroCarpeta === FILTRO_ARCHIVADAS) return
    const ok = await confirmar({
      titulo: `¿Archivar toda la carpeta «${filtroCarpeta}»?`,
      descripcion:
        'Todas sus asignaturas o cursos se ocultarán de Hoy, Calendario y el repaso diario sin borrar nada. Podrás restaurarlos cuando quieras desde Archivadas.',
      textoConfirmar: 'Archivar carpeta',
    })
    if (!ok) return
    try {
      const res = await api.archivarCarpeta(filtroCarpeta, true)
      toast.success(`Carpeta «${filtroCarpeta}» archivada (${res.actualizadas})`)
      setFiltroCarpeta(FILTRO_ACTIVAS)
      await cargarMaterias()
    } catch (err) {
      toast.error('No se pudo archivar la carpeta', {
        description: err instanceof Error ? err.message : String(err),
      })
    }
  }

  const esCarpetaConcreta =
    filtroCarpeta !== FILTRO_ACTIVAS && filtroCarpeta !== FILTRO_ARCHIVADAS

  return (
    <div className="space-y-6">
      {/* Cabecera y Selector compartido */}
      <div className="space-y-4">
        <div>
          <h1 className="text-3xl font-semibold text-slate-900 dark:text-white">Asignaturas</h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{detalle}</p>
        </div>

        {/* Barra de carpetas / archivadas */}
        {(carpetas.length > 0 || archivadasCount > 0) && (
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Filtrar por carpeta">
              <Button
                type="button"
                size="sm"
                variant={filtroCarpeta === FILTRO_ACTIVAS ? 'default' : 'outline'}
                className="h-8 text-xs"
                onClick={() => setFiltroCarpeta(FILTRO_ACTIVAS)}
              >
                Activas
              </Button>
              {carpetas.map((c) => (
                <Button
                  key={c}
                  type="button"
                  size="sm"
                  variant={filtroCarpeta === c ? 'default' : 'outline'}
                  className="h-8 gap-1.5 text-xs"
                  onClick={() => setFiltroCarpeta(c)}
                >
                  <Folder className="h-3.5 w-3.5" />
                  {c}
                </Button>
              ))}
              {archivadasCount > 0 && (
                <Button
                  type="button"
                  size="sm"
                  variant={filtroCarpeta === FILTRO_ARCHIVADAS ? 'secondary' : 'ghost'}
                  className="h-8 gap-1.5 text-xs text-slate-600 dark:text-slate-400"
                  onClick={() => setFiltroCarpeta(FILTRO_ARCHIVADAS)}
                >
                  <Archive className="h-3.5 w-3.5" />
                  Archivadas ({archivadasCount})
                </Button>
              )}
            </div>

            {esCarpetaConcreta && materiasVisibles.length > 0 && (
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => void handleArchivarCarpetaActual()}
                className="h-8 gap-1.5 text-xs text-slate-600 dark:text-slate-300"
              >
                <Archive className="h-3.5 w-3.5" />
                Archivar carpeta
              </Button>
            )}
          </div>
        )}

        {/* Selector de Asignatura Único y Compartido */}
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-white p-3 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <div className="flex min-w-0 max-w-full flex-wrap items-center gap-3">
            <div className="flex items-center gap-2">
              <BookMarked className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
              <label
                htmlFor="selector-asignatura"
                className="text-xs font-medium text-slate-600 dark:text-slate-400"
              >
                Asignatura:
              </label>
            </div>

            {materiasVisibles.length > 0 ? (
              <div className="flex min-w-0 max-w-full flex-wrap items-center gap-2">
                <select
                  id="selector-asignatura"
                  value={materiaActivaEfectiva}
                  onChange={(e) => setMateriaActiva(e.target.value)}
                  className="h-8 min-w-0 max-w-full truncate rounded-md border border-slate-200 bg-white px-2.5 text-xs font-semibold text-slate-900 shadow-xs focus:outline-none focus:ring-1 focus:ring-indigo-500 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-200"
                >
                  {materiasVisibles.map((m) => (
                    <option key={m.slug} value={m.slug}>
                      {m.nombre}
                    </option>
                  ))}
                </select>

                {renombrando ? (
                  <div className="flex items-center gap-1.5">
                    <Input
                      value={nuevoNombre}
                      onChange={(e) => setNuevoNombre(e.target.value)}
                      aria-label="Nuevo nombre de la asignatura"
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') void handleRenombrar()
                        if (e.key === 'Escape') setRenombrando(false)
                      }}
                      className="h-8 text-xs font-medium w-48 max-w-full"
                      autoFocus
                    />
                    <Button size="sm" onClick={handleRenombrar} className="h-8 px-2 text-xs">
                      <Check className="h-3.5 w-3.5" />
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => setRenombrando(false)}
                      className="h-8 px-2"
                    >
                      <X className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                ) : (
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => {
                      setNuevoNombre(materiaActivaObj?.nombre || '')
                      setRenombrando(true)
                    }}
                    title="Renombrar asignatura"
                    className="h-8 w-8 text-slate-400 hover:text-slate-600 dark:hover:text-slate-300"
                  >
                    <Edit2 className="h-3.5 w-3.5" />
                  </Button>
                )}

                {editandoCarpeta ? (
                  <div className="flex items-center gap-1.5">
                    <Input
                      list="lista-carpetas-sugeridas"
                      value={nuevaCarpetaMateria}
                      onChange={(e) => setNuevaCarpetaMateria(e.target.value)}
                      aria-label="Carpeta de la asignatura"
                      placeholder="Ej. 6.º Semestre o Cursos IA"
                      maxLength={60}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') void handleGuardarCarpeta()
                        if (e.key === 'Escape') setEditandoCarpeta(false)
                      }}
                      className="h-8 text-xs w-44 max-w-full"
                      autoFocus
                    />
                    <Button size="sm" onClick={handleGuardarCarpeta} className="h-8 px-2 text-xs">
                      <Check className="h-3.5 w-3.5" />
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => setEditandoCarpeta(false)}
                      className="h-8 px-2"
                    >
                      <X className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                ) : (
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => {
                      setNuevaCarpetaMateria(materiaActivaObj?.carpeta || '')
                      setEditandoCarpeta(true)
                    }}
                    title="Asignar o cambiar carpeta"
                    className="h-8 gap-1 px-2 text-xs text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
                  >
                    <Folder className="h-3.5 w-3.5" />
                    {materiaActivaObj?.carpeta ? (
                      <Badge variant="secondary" className="font-normal">
                        {materiaActivaObj.carpeta}
                      </Badge>
                    ) : (
                      <span>Carpeta</span>
                    )}
                  </Button>
                )}

                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => void handleAlternarArchivo()}
                  title={
                    materiaActivaObj?.archivada
                      ? 'Restaurar asignatura'
                      : 'Archivar asignatura (oculta de Hoy, Calendario y Repaso)'
                  }
                  className="h-8 gap-1 px-2 text-xs text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
                >
                  {materiaActivaObj?.archivada ? (
                    <>
                      <ArchiveRestore className="h-3.5 w-3.5" />
                      Restaurar
                    </>
                  ) : (
                    <>
                      <Archive className="h-3.5 w-3.5" />
                      Archivar
                    </>
                  )}
                </Button>
              </div>
            ) : (
              <span className="text-xs text-slate-500 dark:text-slate-400">
                {filtroCarpeta === FILTRO_ARCHIVADAS
                  ? 'No tienes asignaturas archivadas.'
                  : esCarpetaConcreta
                    ? `No hay asignaturas activas en «${filtroCarpeta}».`
                    : 'Aún no tienes asignaturas: crea la primera con «Nueva asignatura».'}
              </span>
            )}
          </div>

          <div>
            {creando ? (
              <div className="flex flex-wrap items-center gap-1.5">
                <Input
                  value={nombreNueva}
                  onChange={(e) => setNombreNueva(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') void handleCrearMateria()
                    if (e.key === 'Escape') setCreando(false)
                  }}
                  placeholder="Nombre de asignatura o curso"
                  aria-label="Nombre de la nueva asignatura"
                  className="h-8 text-xs w-48 max-w-full"
                  maxLength={80}
                  autoFocus
                />
                <Input
                  list="lista-carpetas-sugeridas"
                  value={carpetaNueva}
                  onChange={(e) => setCarpetaNueva(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') void handleCrearMateria()
                    if (e.key === 'Escape') setCreando(false)
                  }}
                  placeholder="Carpeta (opcional)"
                  aria-label="Carpeta de la nueva asignatura"
                  className="h-8 text-xs w-40 max-w-full"
                  maxLength={60}
                />
                <Button
                  size="sm"
                  onClick={handleCrearMateria}
                  disabled={guardandoNueva || !nombreNueva.trim()}
                  className="h-8 px-2.5 text-xs"
                >
                  {guardandoNueva ? 'Guardando…' : 'Guardar'}
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => setCreando(false)}
                  className="h-8 px-2"
                >
                  <X className="h-3.5 w-3.5" />
                </Button>
              </div>
            ) : (
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  setCarpetaNueva(esCarpetaConcreta ? filtroCarpeta : '')
                  setCreando(true)
                }}
                className="h-8 gap-1.5 text-xs"
              >
                <Plus className="h-3.5 w-3.5" /> Nueva asignatura
              </Button>
            )}
          </div>
        </div>

        <datalist id="lista-carpetas-sugeridas">
          {carpetas.map((c) => (
            <option key={c} value={c} />
          ))}
        </datalist>
      </div>

      {/* Selector de Pestañas: Clases, Material (y Proyectos en modo local) */}
      <div role="tablist" className="flex gap-6 border-b border-slate-200 dark:border-slate-800">
        {pestanasVisibles.map((p) => (
          <button
            key={p.id}
            role="tab"
            type="button"
            aria-selected={activa === p.id}
            onClick={() => cambiarTab(p.id)}
            className={cn(
              '-mb-px border-b-2 pb-2.5 text-sm transition-colors cursor-pointer',
              activa === p.id
                ? 'border-indigo-600 font-medium text-slate-950 dark:border-indigo-400 dark:text-white'
                : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
            )}
          >
            {p.nombre}
          </button>
        ))}
      </div>

      {/* Contenido según pestaña */}
      {activa === 'clases' && (
        <SilabosView
          embebido
          materiaActivaSlug={materiaActivaEfectiva}
          onRecargarCatalogo={cargarMaterias}
        />
      )}

      {activa === 'material' && (
        <MaterialView
          embebido
          modo="materiales"
          materiaFiltro={materiaActivaObj?.nombre || '__todas__'}
        />
      )}

      {activa === 'proyectos' && (
        <MaterialView
          embebido
          modo="proyectos"
          materiaFiltro={materiaActivaObj?.nombre || '__todas__'}
        />
      )}
    </div>
  )
}
