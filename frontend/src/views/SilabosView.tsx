import { Calendar, UploadCloud } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { PanelAsignaturas } from './silabos/PanelAsignaturas'
import { PanelSubirSilabo, RevisionClasesExtraidas } from './silabos/PanelSubirSilabo'
import {
  CabeceraAsignatura,
  FormularioEditarClase,
  FormularioNuevaClase,
  PanelParciales,
  TablaClases,
  ZonaPeligrosaAsignatura,
} from './silabos/TarjetaAsignatura'
import { useSilabos } from './silabos/useSilabos'

/**
 * Cronogramas y sílabos: asignaturas, clases y parciales de la activa, y subida de sílabos.
 * Compone los paneles de `views/silabos/`; el estado vive en `useSilabos`.
 */
export function SilabosView(props: {
  embebido?: boolean
  materiaActivaSlug?: string
  onRecargarCatalogo?: (seleccionar?: string) => Promise<void>
}) {
  const { embebido = false } = props
  const s = useSilabos(props)
  const {
    tabActiva,
    setTabActiva,
    mostrandoSubirSilabo,
    setMostrandoSubirSilabo,
    materiaSeleccionadaObj,
    clasesExtraidas,
  } = s

  return (
    <div className="space-y-6 pb-12">
      {!embebido && (
        <div>
          <h1 className="text-3xl font-semibold text-slate-900 dark:text-white">
            Cronogramas y Sílabos
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Administra tus asignaturas, define dónde termina cada parcial, cambia estados de clase y extrae nuevos sílabos.
          </p>
        </div>
      )}

      {/* Selector de modo: Gestionar vs Subir (solo si no está embebido) */}
      {!embebido && (
        <div className="flex gap-2 border-b border-slate-200 pb-3 dark:border-slate-800">
          <Button
            variant={tabActiva === 'gestionar' ? 'default' : 'ghost'}
            size="sm"
            onClick={() => { setTabActiva('gestionar'); setMostrandoSubirSilabo(false); }}
            className="gap-2"
          >
            <Calendar className="h-4 w-4" />
            Gestionar Asignaturas y Clases
          </Button>
          <Button
            variant={tabActiva === 'subir' ? 'default' : 'ghost'}
            size="sm"
            onClick={() => { setTabActiva('subir'); setMostrandoSubirSilabo(true); }}
            className="gap-2"
          >
            <UploadCloud className="h-4 w-4" />
            Subir e Importar Sílabo
          </Button>
        </div>
      )}

      {(tabActiva === 'gestionar' && !mostrandoSubirSilabo) ? (
        <div className="space-y-6">
          {/* Fila de Asignaturas (solo si no está embebido) */}
          {!embebido && <PanelAsignaturas {...s} />}

          {/* Gestión de la Asignatura Seleccionada */}
          {materiaSeleccionadaObj && (
            <>
            <Card>
              <CabeceraAsignatura {...s} materiaSeleccionadaObj={materiaSeleccionadaObj} />

              <CardContent className="space-y-6">
                {/* Fin de cada parcial */}
                <PanelParciales {...s} />

                {/* Formulario Añadir Clase */}
                {s.mostrandoNuevaClase && (
                  <FormularioNuevaClase {...s} materiaSeleccionadaObj={materiaSeleccionadaObj} />
                )}

                {/* Modal / Formulario Editar Clase */}
                {s.claseEnEdicion && (
                  <FormularioEditarClase {...s} claseEnEdicion={s.claseEnEdicion} />
                )}

                {/* Tabla de Clases */}
                <TablaClases {...s} />
              </CardContent>
            </Card>

            {/* Zona peligrosa */}
            <ZonaPeligrosaAsignatura {...s} materiaSeleccionadaObj={materiaSeleccionadaObj} />
            </>
          )}
        </div>
      ) : (
        /* Modo Subir Nuevo Sílabo */
        <div className="space-y-6">
          <PanelSubirSilabo {...s} />

          {/* Vista Previa Editable del Cronograma Extraído */}
          {clasesExtraidas.length > 0 && <RevisionClasesExtraidas {...s} />}
        </div>
      )}
    </div>
  )
}
