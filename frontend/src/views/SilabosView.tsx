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
 * Compone los paneles de `views/silabos/` y les pasa solo el grupo de estado o las acciones que
 * usa cada uno; el estado vive en los hooks que reúne `useSilabos`.
 */
export function SilabosView(props: {
  embebido?: boolean
  materiaActivaSlug?: string
  onRecargarCatalogo?: (seleccionar?: string) => Promise<void>
}) {
  const { embebido = false } = props
  const { catalogo, cronograma, subida } = useSilabos(props)
  const { vista, revision } = subida
  const asignatura = catalogo.seleccionada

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
            variant={vista.tab === 'gestionar' ? 'default' : 'ghost'}
            size="sm"
            onClick={vista.irAGestionar}
            className="gap-2"
          >
            <Calendar className="h-4 w-4" />
            Gestionar Asignaturas y Clases
          </Button>
          <Button
            variant={vista.tab === 'subir' ? 'default' : 'ghost'}
            size="sm"
            onClick={vista.irASubir}
            className="gap-2"
          >
            <UploadCloud className="h-4 w-4" />
            Subir e Importar Sílabo
          </Button>
        </div>
      )}

      {(vista.tab === 'gestionar' && !vista.panelAbierto) ? (
        <div className="space-y-6">
          {/* Fila de Asignaturas (solo si no está embebido) */}
          {!embebido && <PanelAsignaturas catalogo={catalogo} />}

          {/* Gestión de la Asignatura Seleccionada */}
          {asignatura && (
            <>
            <Card>
              <CabeceraAsignatura
                asignatura={asignatura}
                renombre={catalogo.renombre}
                totalClases={cronograma.clases.lista.length}
                subidaAbierta={vista.panelAbierto}
                alAlternarSubida={vista.alternarPanel}
                alAnadirClase={cronograma.nuevaClase.abrir}
              />

              <CardContent className="space-y-6">
                {/* Fin de cada parcial */}
                <PanelParciales parciales={cronograma.parciales} clases={cronograma.clases.lista} />

                {/* Formulario Añadir Clase */}
                {cronograma.nuevaClase.visible && (
                  <FormularioNuevaClase asignatura={asignatura} nuevaClase={cronograma.nuevaClase} />
                )}

                {/* Modal / Formulario Editar Clase */}
                {cronograma.edicion.clase && (
                  <FormularioEditarClase
                    clase={cronograma.edicion.clase}
                    edicion={cronograma.edicion}
                  />
                )}

                {/* Tabla de Clases */}
                <TablaClases
                  clases={cronograma.clases}
                  generacion={subida.generacion}
                  alEditar={cronograma.edicion.editar}
                  alAnadirClase={cronograma.nuevaClase.abrir}
                  alSubirSilabo={vista.abrirPanel}
                />
              </CardContent>
            </Card>

            {/* Zona peligrosa */}
            <ZonaPeligrosaAsignatura
              asignatura={asignatura}
              alVaciarCronograma={() => cronograma.clases.vaciar(asignatura.nombre)}
              alEliminarAsignatura={catalogo.eliminar}
            />
            </>
          )}
        </div>
      ) : (
        /* Modo Subir Nuevo Sílabo */
        <div className="space-y-6">
          <PanelSubirSilabo
            archivo={subida.archivo}
            destino={subida.destino}
            extraccion={subida.extraccion}
          />

          {/* Vista Previa Editable del Cronograma Extraído */}
          {revision.clases.length > 0 && <RevisionClasesExtraidas revision={revision} />}
        </div>
      )}
    </div>
  )
}
