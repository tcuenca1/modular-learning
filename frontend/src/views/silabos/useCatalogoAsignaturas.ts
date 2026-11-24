import { useCallback, useEffect, useRef, useState } from 'react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import type { MateriaItem } from '@/api/types'
import { useConfirmar } from '@/hooks/useConfirmar'
import { buscarMateriaPorClave } from '@/lib/asignaturas'

function descripcion(err: unknown) {
  return { description: err instanceof Error ? err.message : String(err) }
}

function listaDeMaterias(res: { catalogo?: MateriaItem[]; materias?: string[] }): MateriaItem[] {
  return res.catalogo && res.catalogo.length > 0
    ? res.catalogo
    : (res.materias || []).map((m) => ({ slug: m.toLowerCase().replace(/\s+/g, '-'), nombre: m }))
}

/**
 * Catálogo de asignaturas y asignatura activa (la propia o la que elige el padre si la vista
 * está embebida): elegir, crear, renombrar y eliminar.
 *
 * `recarga` sube cada vez que se recarga el catálogo, para que el cronograma vuelva a pedirse.
 */
export function useCatalogoAsignaturas({
  embebido,
  materiaActivaSlug,
  onRecargarCatalogo,
}: {
  embebido: boolean
  materiaActivaSlug?: string
  onRecargarCatalogo?: (seleccionar?: string) => Promise<void>
}) {
  const confirmar = useConfirmar()
  const [materias, setMaterias] = useState<MateriaItem[]>([])
  const [internalMateriaActiva, setMateriaActiva] = useState<string>('')
  const materiaActiva = materiaActivaSlug || internalMateriaActiva
  const [recarga, setRecarga] = useState(0)

  // Renombrar y crear asignatura
  const [renombrando, setRenombrando] = useState(false)
  const [nuevoNombreMateria, setNuevoNombreMateria] = useState('')
  const [creandoMateria, setCreandoMateria] = useState(false)
  const [nombreNuevaMateria, setNombreNuevaMateria] = useState('')

  const seleccionada = materias.find((m) => m.slug === materiaActiva)

  /** Vuelve a pedir el catálogo y elige `seleccionar` (o la activa, o la primera). */
  const cargar = useCallback(async (seleccionar?: string) => {
    try {
      const lista = listaDeMaterias(await api.getMaterias())
      setMaterias(lista)
      if (lista.length > 0) {
        let destino = ''
        if (seleccionar) {
          const coincidencia = buscarMateriaPorClave(lista, seleccionar)
          if (coincidencia) {
            destino = coincidencia.slug
          }
        }
        if (!destino && materiaActiva && lista.some((m) => m.slug === materiaActiva)) {
          destino = materiaActiva
        }
        if (!destino) {
          destino = lista[0].slug
        }
        setMateriaActiva(destino)
        setRecarga((r) => r + 1)
      } else {
        setMateriaActiva('')
      }
    } catch (err) {
      toast.error('No pude cargar las asignaturas', descripcion(err))
    }
  }, [materiaActiva])

  const cambiar = (slug: string) => {
    if (slug === materiaActiva) return
    setMateriaActiva(slug)
    setRenombrando(false)
  }

  useEffect(() => {
    api
      .getMaterias()
      .then((res) => {
        const lista = listaDeMaterias(res)
        setMaterias(lista)
        if (lista.length > 0) {
          setMateriaActiva(lista[0].slug)
        }
      })
      .catch((err) => {
        toast.error('No pude cargar las asignaturas', descripcion(err))
      })
  }, [])

  // Embebido, la asignatura activa la elige el padre: si es una recién creada que este panel
  // aún no conoce, se recarga el catálogo (una vez por asignatura) para no quedar en blanco.
  const catalogoPedidoPara = useRef('')
  useEffect(() => {
    if (!embebido || !materiaActivaSlug || materias.some((m) => m.slug === materiaActivaSlug)) return
    if (catalogoPedidoPara.current === materiaActivaSlug) return
    catalogoPedidoPara.current = materiaActivaSlug
    void cargar(materiaActivaSlug)
  }, [embebido, materiaActivaSlug, materias, cargar])

  const renombrar = async () => {
    if (!nuevoNombreMateria.trim()) {
      toast.error('El nombre no puede estar vacío.')
      return
    }
    try {
      await api.renombrarMateria(materiaActiva, nuevoNombreMateria.trim())
      toast.success('Asignatura renombrada')
      setRenombrando(false)
      await cargar(materiaActiva)
    } catch (err) {
      toast.error('No se pudo renombrar', descripcion(err))
    }
  }

  const crear = async () => {
    if (!nombreNuevaMateria.trim()) {
      toast.error('Escribe el nombre de la asignatura.')
      return
    }
    try {
      await api.createMateria(nombreNuevaMateria.trim())
      toast.success('Asignatura añadida')
      setNombreNuevaMateria('')
      setCreandoMateria(false)
      await cargar()
    } catch (err) {
      toast.error('No se pudo crear la asignatura', descripcion(err))
    }
  }

  const eliminar = async () => {
    const nombre = seleccionada?.nombre || materiaActiva
    const aceptado = await confirmar({
      titulo: `¿Eliminar la asignatura «${nombre}»?`,
      descripcion:
        'Esto eliminará permanentemente su cronograma y desvinculará sus materiales registrados.',
      textoConfirmar: 'Eliminar asignatura',
      destructivo: true,
    })
    if (!aceptado) {
      return
    }

    try {
      await api.eliminarMateria(materiaActiva)
      toast.success(`Asignatura "${nombre}" eliminada`)
      await cargar()
      if (onRecargarCatalogo) {
        await onRecargarCatalogo()
      }
    } catch (err) {
      toast.error('No se pudo eliminar la asignatura', descripcion(err))
    }
  }

  return {
    materias,
    materiaActiva,
    seleccionada,
    recarga,
    cambiar,
    cargar,
    eliminar,
    creacion: {
      abierta: creandoMateria,
      abrir: () => setCreandoMateria(true),
      cerrar: () => setCreandoMateria(false),
      nombre: nombreNuevaMateria,
      setNombre: setNombreNuevaMateria,
      crear,
    },
    renombre: {
      activo: renombrando,
      /** Abre el campo con el nombre actual de la asignatura. */
      empezar: () => {
        setNuevoNombreMateria(seleccionada?.nombre || '')
        setRenombrando(true)
      },
      cancelar: () => setRenombrando(false),
      nombre: nuevoNombreMateria,
      setNombre: setNuevoNombreMateria,
      renombrar,
    },
  }
}

export type CatalogoAsignaturas = ReturnType<typeof useCatalogoAsignaturas>
