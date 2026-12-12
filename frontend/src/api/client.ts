import type {
  ActualizacionDesktopResponse,
  AvisoDatos,
  ActualizarPluginResponse,
  ActualizarUsuarioRequest,
  CambiarContrasenaRequest,
  CrearUsuarioRequest,
  CuotasIAConfig,
  EstadoSesion,
  ImportarNotasResponse,
  InstalarActualizacionResponse,
  LoginRequest,
  RegistroRequest,
  DiaActividad,
  SesionAbierta,
  Usuario,
  UsuarioAdmin,
  ClaseCronograma,
  ClaseGuia,
  Configuracion,
  ConfigurarPluginRequest,
  CronogramasResponse,
  ComprobacionPreguntaResponse,
  EscaneoResponse,
  EstadoSync,
  EvaluarQuizRequest,
  EvaluarQuizResponse,
  ExtraerSilaboResponse,
  FinalizarTutoriaResponse,
  GenerarQuizResponse,
  GuardarConfig,
  GuardarConfigIA,
  GuardarConfigIAResponse,
  GuardarSilaboResponse,
  Guia,
  HistorialResponse,
  IngestarResponse,
  IniciarTutoriaRequest,
  ListaGuiasResponse,
  MaterialRegistrado,
  MateriasResponse,
  ModoSincronizacion,
  NotaMarkdownDetalle,
  NotaMarkdownResumen,
  ParcialItem,
  PluginInfo,
  PluginsResponse,
  ProximasClasesResponse,
  ProyectoCandidato,
  ProyectoInfo,
  EstadoProyectoResponse,
  IngestarProyectoRequest,
  VaciarMaterialesResponse,
  ResolverDudaRequest,
  ResolverDudaResponse,
  ResumenRepaso,
  ResultadoSync,
  RevisionGuiaRequest,
  RevisionGuiaResponse,
  SesionTutoriaResponse,
  StatsResponse,
} from './types'
import { ErrorAPI } from '@/lib/errores'

const BASE_URL = ''

/**
 * `fetch` que convierte un fallo de red (servidor caído, dormido o sin conexión) en un
 * `ErrorAPI` de estado 0, con un mensaje que se entiende. Lo usan todas las llamadas de abajo.
 */
async function fetch(entrada: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  try {
    return await globalThis.fetch(entrada, init)
  } catch (e) {
    if (e instanceof DOMException && e.name === 'AbortError') throw e
    throw new ErrorAPI(0, e instanceof Error ? e.message : String(e))
  }
}

/** Evento global: el servidor respondió 401, la sesión terminó y hay que volver al login. */
export const EVENTO_SESION_EXPIRADA = 'ml:sesion-expirada'

export function avisarSesionExpirada(): void {
  window.dispatchEvent(new Event(EVENTO_SESION_EXPIRADA))
}

/** El primer motivo de un 422 de validación de FastAPI ([{loc, msg}]), legible. */
function detalleDeValidacion(detalle: unknown): string {
  if (Array.isArray(detalle) && detalle.length > 0) {
    const primero = detalle[0] as { loc?: unknown[]; msg?: string }
    const campo = Array.isArray(primero.loc) ? String(primero.loc[primero.loc.length - 1]) : ''
    return campo ? `${campo}: ${primero.msg ?? 'valor no válido'}` : (primero.msg ?? '')
  }
  return JSON.stringify(detalle)
}

async function handleResponse<T>(
  res: Response,
  opciones: { sinAvisoDeSesion?: boolean } = {}
): Promise<T> {
  if (res.status === 401 && !opciones.sinAvisoDeSesion) avisarSesionExpirada()
  if (!res.ok) {
    let detalle = ''
    try {
      const err = await res.json()
      if (err.detail) {
        detalle = typeof err.detail === 'string' ? err.detail : detalleDeValidacion(err.detail)
      }
    } catch {
      // Sin cuerpo JSON: el mensaje lo pone ErrorAPI según el código
    }
    const espera = Number(res.headers.get('Retry-After'))
    throw new ErrorAPI(res.status, detalle, Number.isFinite(espera) && espera > 0 ? espera : null)
  }
  return res.json()
}

const JSON_HEADERS = { 'Content-Type': 'application/json' }

export const api = {
  // Cuentas y sesión
  async getSesion(): Promise<EstadoSesion> {
    const res = await fetch(`${BASE_URL}/api/auth/yo`)
    return handleResponse<EstadoSesion>(res, { sinAvisoDeSesion: true })
  },

  async login(data: LoginRequest): Promise<{ usuario: Usuario }> {
    const res = await fetch(`${BASE_URL}/api/auth/login`, {
      method: 'POST',
      headers: JSON_HEADERS,
      body: JSON.stringify(data),
    })
    return handleResponse<{ usuario: Usuario }>(res, { sinAvisoDeSesion: true })
  },

  async registrarse(data: RegistroRequest): Promise<{ usuario: Usuario }> {
    const res = await fetch(`${BASE_URL}/api/auth/registro`, {
      method: 'POST',
      headers: JSON_HEADERS,
      body: JSON.stringify(data),
    })
    return handleResponse<{ usuario: Usuario }>(res, { sinAvisoDeSesion: true })
  },

  async logout(): Promise<{ ok: boolean }> {
    const res = await fetch(`${BASE_URL}/api/auth/logout`, { method: 'POST' })
    return handleResponse<{ ok: boolean }>(res, { sinAvisoDeSesion: true })
  },

  async cambiarContrasena(data: CambiarContrasenaRequest): Promise<{ ok: boolean }> {
    const res = await fetch(`${BASE_URL}/api/auth/contrasena`, {
      method: 'POST',
      headers: JSON_HEADERS,
      body: JSON.stringify(data),
    })
    // Aquí un 401 es "contraseña actual incorrecta", no sesión caducada
    return handleResponse<{ ok: boolean }>(res, { sinAvisoDeSesion: true })
  },

  async getSesiones(): Promise<{ sesiones: SesionAbierta[] }> {
    const res = await fetch(`${BASE_URL}/api/auth/sesiones`)
    return handleResponse<{ sesiones: SesionAbierta[] }>(res)
  },

  async cerrarSesion(id: string): Promise<{ ok: boolean }> {
    const res = await fetch(`${BASE_URL}/api/auth/sesiones/${encodeURIComponent(id)}`, {
      method: 'DELETE',
    })
    return handleResponse<{ ok: boolean }>(res)
  },

  async cerrarOtrasSesiones(): Promise<{ cerradas: number }> {
    const res = await fetch(`${BASE_URL}/api/auth/sesiones/cerrar-otras`, { method: 'POST' })
    return handleResponse<{ cerradas: number }>(res)
  },

  async getActividad(dias = 7): Promise<{ dias: DiaActividad[] }> {
    const res = await fetch(`${BASE_URL}/api/auth/actividad?dias=${dias}`)
    return handleResponse<{ dias: DiaActividad[] }>(res)
  },

  async getUsuarios(): Promise<{ usuarios: UsuarioAdmin[] }> {
    const res = await fetch(`${BASE_URL}/api/auth/usuarios`)
    return handleResponse<{ usuarios: UsuarioAdmin[] }>(res)
  },

  async crearUsuario(data: CrearUsuarioRequest): Promise<{ usuario: UsuarioAdmin }> {
    const res = await fetch(`${BASE_URL}/api/auth/usuarios`, {
      method: 'POST',
      headers: JSON_HEADERS,
      body: JSON.stringify(data),
    })
    return handleResponse<{ usuario: UsuarioAdmin }>(res)
  },

  async actualizarUsuario(
    id: string,
    data: ActualizarUsuarioRequest
  ): Promise<{ usuario: UsuarioAdmin }> {
    const res = await fetch(`${BASE_URL}/api/auth/usuarios/${encodeURIComponent(id)}`, {
      method: 'PATCH',
      headers: JSON_HEADERS,
      body: JSON.stringify(data),
    })
    return handleResponse<{ usuario: UsuarioAdmin }>(res)
  },

  async getCuotasIA(): Promise<CuotasIAConfig> {
    const res = await fetch(`${BASE_URL}/api/auth/cuotas`)
    return handleResponse<CuotasIAConfig>(res)
  },

  async guardarCuotasIA(data: { usuario: number; admin: number }): Promise<CuotasIAConfig> {
    const res = await fetch(`${BASE_URL}/api/auth/cuotas`, {
      method: 'PUT',
      headers: JSON_HEADERS,
      body: JSON.stringify(data),
    })
    return handleResponse<CuotasIAConfig>(res)
  },

  // Configuración
  async getConfig(): Promise<Configuracion> {
    const res = await fetch(`${BASE_URL}/api/config`)
    return handleResponse<Configuracion>(res)
  },

  /** Documentos de datos dañados que el usuario aún no ha visto (se guardó una copia de cada uno). */
  async getAvisosDatos(): Promise<{ avisos: AvisoDatos[] }> {
    const res = await fetch(`${BASE_URL}/api/config/avisos-datos`)
    return handleResponse<{ avisos: AvisoDatos[] }>(res)
  },

  async marcarAvisosDatosVistos(respaldos: string[]): Promise<{ avisos: AvisoDatos[] }> {
    const res = await fetch(`${BASE_URL}/api/config/avisos-datos/vistos`, {
      method: 'POST',
      headers: JSON_HEADERS,
      body: JSON.stringify({ respaldos }),
    })
    return handleResponse<{ avisos: AvisoDatos[] }>(res)
  },

  async saveConfig(data: GuardarConfig): Promise<Configuracion> {
    const res = await fetch(`${BASE_URL}/api/config`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    return handleResponse<Configuracion>(res)
  },

  async saveConfigIA(data: GuardarConfigIA): Promise<GuardarConfigIAResponse> {
    const res = await fetch(`${BASE_URL}/api/config/ia`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    return handleResponse<GuardarConfigIAResponse>(res)
  },

  async getActualizacionDesktop(forzar = false): Promise<ActualizacionDesktopResponse> {
    const sufijo = forzar ? '?forzar=true' : ''
    const res = await fetch(`${BASE_URL}/api/config/actualizacion${sufijo}`)
    return handleResponse<ActualizacionDesktopResponse>(res)
  },

  async instalarActualizacionDesktop(): Promise<InstalarActualizacionResponse> {
    const res = await fetch(`${BASE_URL}/api/config/actualizacion/instalar`, {
      method: 'POST',
    })
    return handleResponse<InstalarActualizacionResponse>(res)
  },

  // Materias
  async getMaterias(): Promise<MateriasResponse> {
    const res = await fetch(`${BASE_URL}/api/materias`)
    return handleResponse<MateriasResponse>(res)
  },

  async createMateria(nombre: string, carpeta: string = ''): Promise<MateriasResponse> {
    const res = await fetch(`${BASE_URL}/api/materias`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ nombre, carpeta }),
    })
    return handleResponse<MateriasResponse>(res)
  },

  async renombrarMateria(slug: string, nombre: string): Promise<unknown> {
    const res = await fetch(`${BASE_URL}/api/materias/${encodeURIComponent(slug)}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ nombre }),
    })
    return handleResponse(res)
  },

  async actualizarMateria(
    slug: string,
    datos: { nombre?: string; carpeta?: string; archivada?: boolean }
  ): Promise<MateriasResponse & { materia: { slug: string; nombre: string; carpeta?: string; archivada?: boolean } }> {
    const res = await fetch(`${BASE_URL}/api/materias/${encodeURIComponent(slug)}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(datos),
    })
    return handleResponse(res)
  },

  async archivarCarpeta(carpeta: string, archivada: boolean = true): Promise<MateriasResponse & { actualizadas: number }> {
    const res = await fetch(`${BASE_URL}/api/materias/carpetas/archivar`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ carpeta, archivada }),
    })
    return handleResponse(res)
  },

  async eliminarMateria(slug: string): Promise<unknown> {
    const res = await fetch(`${BASE_URL}/api/materias/${encodeURIComponent(slug)}`, {
      method: 'DELETE',
    })
    return handleResponse(res)
  },

  async getProximasClases(materia: string): Promise<ProximasClasesResponse> {
    const res = await fetch(`${BASE_URL}/api/materias/${encodeURIComponent(materia)}/clases`)
    return handleResponse<ProximasClasesResponse>(res)
  },

  async getCronogramas(): Promise<CronogramasResponse> {
    const res = await fetch(`${BASE_URL}/api/materias/cronogramas`)
    return handleResponse<CronogramasResponse>(res)
  },

  async getCronogramaMateria(materia: string): Promise<{ clases: ClaseCronograma[] }> {
    const res = await fetch(`${BASE_URL}/api/materias/${encodeURIComponent(materia)}/cronograma`)
    return handleResponse<{ clases: ClaseCronograma[] }>(res)
  },

  async eliminarCronograma(materia: string): Promise<unknown> {
    const res = await fetch(`${BASE_URL}/api/materias/${encodeURIComponent(materia)}/cronograma`, {
      method: 'DELETE',
    })
    return handleResponse(res)
  },

  async agregarClase(materia: string, clase: Partial<ClaseCronograma>): Promise<{ clase: ClaseCronograma }> {
    const res = await fetch(`${BASE_URL}/api/materias/${encodeURIComponent(materia)}/clases`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(clase),
    })
    return handleResponse(res)
  },

  async editarClase(
    materia: string,
    clase_id: string,
    campos: Partial<ClaseCronograma>
  ): Promise<{ clase: ClaseCronograma }> {
    const res = await fetch(
      `${BASE_URL}/api/materias/${encodeURIComponent(materia)}/clases/${encodeURIComponent(clase_id)}`,
      {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ campos }),
      }
    )
    return handleResponse(res)
  },

  async eliminarClase(materia: string, clase_id: string): Promise<{ ok: boolean }> {
    const res = await fetch(
      `${BASE_URL}/api/materias/${encodeURIComponent(materia)}/clases/${encodeURIComponent(clase_id)}`,
      {
        method: 'DELETE',
      }
    )
    return handleResponse(res)
  },

  async cambiarEstadoClase(materia: string, clase_id: string, estado: string): Promise<{ ok: boolean }> {
    const res = await fetch(
      `${BASE_URL}/api/materias/${encodeURIComponent(materia)}/clases/${encodeURIComponent(clase_id)}/estado?estado=${encodeURIComponent(estado)}`,
      {
        method: 'PATCH',
      }
    )
    return handleResponse(res)
  },

  async getParciales(materia: string): Promise<{ parciales: ParcialItem[] }> {
    const res = await fetch(`${BASE_URL}/api/materias/${encodeURIComponent(materia)}/parciales`)
    return handleResponse(res)
  },

  async guardarParciales(materia: string, parciales: ParcialItem[]): Promise<{ parciales: ParcialItem[] }> {
    const res = await fetch(`${BASE_URL}/api/materias/${encodeURIComponent(materia)}/parciales`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ parciales }),
    })
    return handleResponse(res)
  },

  // Stats
  async getStats(): Promise<StatsResponse> {
    const res = await fetch(`${BASE_URL}/api/stats`)
    return handleResponse<StatsResponse>(res)
  },

  // Sílabos
  async extraerSilabo(archivo: File, materia?: string): Promise<ExtraerSilaboResponse> {
    const formData = new FormData()
    formData.append('archivo', archivo)
    if (materia) {
      formData.append('materia', materia)
    }
    const res = await fetch(`${BASE_URL}/api/silabo/extraer`, {
      method: 'POST',
      body: formData,
    })
    return handleResponse<ExtraerSilaboResponse>(res)
  },

  /** Borrador de cronograma de introducción a partir del nombre de la materia (no se guarda). */
  async generarCronograma(
    materia: string,
    numClases = 10,
    nivel: 'basico' | 'medio' | 'avanzado' = 'medio'
  ): Promise<ExtraerSilaboResponse> {
    const res = await fetch(`${BASE_URL}/api/silabo/generar`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ materia, num_clases: numClases, nivel }),
    })
    return handleResponse<ExtraerSilaboResponse>(res)
  },

  async guardarSilabo(
    materia: string,
    clases: ClaseCronograma[]
  ): Promise<GuardarSilaboResponse> {
    const res = await fetch(`${BASE_URL}/api/silabo/guardar`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ materia, datos: { clases } }),
    })
    return handleResponse<GuardarSilaboResponse>(res)
  },

  // Material
  async escanearMaterial(materia?: string): Promise<EscaneoResponse> {
    const url = materia
      ? `${BASE_URL}/api/material/escanear?materia=${encodeURIComponent(materia)}`
      : `${BASE_URL}/api/material/escanear`
    const res = await fetch(url)
    return handleResponse<EscaneoResponse>(res)
  },

  async getMaterialesRegistrados(): Promise<{ materiales: MaterialRegistrado[] }> {
    const res = await fetch(`${BASE_URL}/api/material/registrados`)
    return handleResponse(res)
  },

  async getNotasMarkdown(opciones: { materia?: string; tipo?: string } = {}): Promise<{
    notas: NotaMarkdownResumen[]
  }> {
    const q = new URLSearchParams()
    if (opciones.materia && opciones.materia !== '__todas__') q.set('materia', opciones.materia)
    if (opciones.tipo) q.set('tipo', opciones.tipo)
    const sufijo = q.size > 0 ? `?${q.toString()}` : ''
    const res = await fetch(`${BASE_URL}/api/material/notas${sufijo}`)
    return handleResponse<{ notas: NotaMarkdownResumen[] }>(res)
  },

  async leerNotaMarkdown(opciones: { id?: string; ruta?: string }): Promise<NotaMarkdownDetalle> {
    const q = new URLSearchParams()
    if (opciones.id) q.set('id', opciones.id)
    if (opciones.ruta) q.set('ruta', opciones.ruta)
    const res = await fetch(`${BASE_URL}/api/material/notas/ver?${q.toString()}`)
    return handleResponse<NotaMarkdownDetalle>(res)
  },

  async actualizarNotaMarkdown(id: string, contenido: string): Promise<NotaMarkdownDetalle> {
    const res = await fetch(`${BASE_URL}/api/material/notas`, {
      method: 'PUT',
      headers: JSON_HEADERS,
      body: JSON.stringify({ id, contenido }),
    })
    return handleResponse<NotaMarkdownDetalle>(res)
  },

  async importarNotas(
    archivo: File,
    opciones: { materia?: string; sobrescribir?: boolean } = {}
  ): Promise<ImportarNotasResponse> {
    const formData = new FormData()
    formData.append('archivo', archivo)
    if (opciones.materia) formData.append('materia', opciones.materia)
    if (opciones.sobrescribir) formData.append('sobrescribir', 'true')
    const res = await fetch(`${BASE_URL}/api/material/notas/importar`, {
      method: 'POST',
      body: formData,
    })
    return handleResponse<ImportarNotasResponse>(res)
  },

  async exportarNotasZip(materia?: string): Promise<{ blob: Blob; filename: string }> {
    const q = materia && materia !== '__todas__' ? `?materia=${encodeURIComponent(materia)}` : ''
    const res = await fetch(`${BASE_URL}/api/material/notas/exportar${q}`)
    if (!res.ok) {
      let msg = `Error ${res.status}`
      try {
        const err = await res.json()
        if (err && typeof err.detail === 'string') msg = err.detail
      } catch {
        // sin JSON
      }
      throw new Error(msg)
    }
    const disp = res.headers.get('content-disposition') || ''
    const match = /filename="?([^"]+)"?/i.exec(disp)
    const filename = match?.[1] || 'notas-modular-learning.zip'
    return { blob: await res.blob(), filename }
  },

  async eliminarMaterial(archivo: string, borrarNota: boolean = true): Promise<{ ok: boolean }> {
    const res = await fetch(
      `${BASE_URL}/api/material/${encodeURIComponent(archivo)}?borrar_nota=${borrarNota}`,
      {
        method: 'DELETE',
      }
    )
    return handleResponse(res)
  },

  async ingestarArchivo(
    archivo: File,
    materia: string,
    tipo: string = 'material_complementario',
    opciones: { forzar?: boolean; alcance?: 'automatico' | 'toda_la_asignatura' } = {}
  ): Promise<IngestarResponse> {
    const formData = new FormData()
    formData.append('archivo', archivo)
    formData.append('materia', materia)
    formData.append('tipo', tipo)
    if (opciones.forzar) formData.append('forzar', 'true')
    if (opciones.alcance) formData.append('alcance', opciones.alcance)

    const res = await fetch(`${BASE_URL}/api/material/ingestar`, {
      method: 'POST',
      body: formData,
    })
    return handleResponse<IngestarResponse>(res)
  },

  // Plugins
  async getPlugins(): Promise<PluginsResponse> {
    const res = await fetch(`${BASE_URL}/api/plugins`)
    return handleResponse<PluginsResponse>(res)
  },

  async configurarPlugin(data: ConfigurarPluginRequest): Promise<{ ok: boolean; plugins: PluginInfo[] }> {
    const res = await fetch(`${BASE_URL}/api/plugins/config`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    return handleResponse<{ ok: boolean; plugins: PluginInfo[] }>(res)
  },

  async actualizarPlugin(seleccion: string, carpetaOverride?: string): Promise<ActualizarPluginResponse> {
    const res = await fetch(`${BASE_URL}/api/plugins/actualizar`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ seleccion, carpeta_override: carpetaOverride }),
    })
    return handleResponse<ActualizarPluginResponse>(res)
  },

  // Proyectos
  async getProyectos(materia?: string): Promise<{ proyectos: ProyectoInfo[] }> {
    const url = materia ? `${BASE_URL}/api/proyectos?materia=${encodeURIComponent(materia)}` : `${BASE_URL}/api/proyectos`
    const res = await fetch(url)
    return handleResponse<{ proyectos: ProyectoInfo[] }>(res)
  },

  async escanearProyectos(materia?: string): Promise<{ candidatos: ProyectoCandidato[] }> {
    const url = materia ? `${BASE_URL}/api/proyectos/escanear?materia=${encodeURIComponent(materia)}` : `${BASE_URL}/api/proyectos/escanear`
    const res = await fetch(url)
    return handleResponse<{ candidatos: ProyectoCandidato[] }>(res)
  },

  async getEstadoProyecto(idProyecto: string): Promise<EstadoProyectoResponse> {
    const res = await fetch(`${BASE_URL}/api/proyectos/${encodeURIComponent(idProyecto)}/estado`)
    return handleResponse<EstadoProyectoResponse>(res)
  },

  async ingestarProyecto(data: IngestarProyectoRequest): Promise<{ ok: boolean; proyecto: ProyectoInfo }> {
    const res = await fetch(`${BASE_URL}/api/proyectos/ingestar`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    return handleResponse<{ ok: boolean; proyecto: ProyectoInfo }>(res)
  },

  async vincularProyecto(data: IngestarProyectoRequest): Promise<{ ok: boolean; proyecto: ProyectoInfo }> {
    const res = await fetch(`${BASE_URL}/api/proyectos/vincular`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    return handleResponse<{ ok: boolean; proyecto: ProyectoInfo }>(res)
  },

  async actualizarProyecto(idProyecto: string): Promise<{ ok: boolean; proyecto: ProyectoInfo }> {
    const res = await fetch(`${BASE_URL}/api/proyectos/${encodeURIComponent(idProyecto)}/actualizar`, {
      method: 'POST',
    })
    return handleResponse<{ ok: boolean; proyecto: ProyectoInfo }>(res)
  },

  async eliminarProyecto(idProyecto: string): Promise<{ ok: boolean; eliminado: string }> {
    const res = await fetch(`${BASE_URL}/api/proyectos/${encodeURIComponent(idProyecto)}`, {
      method: 'DELETE',
    })
    return handleResponse<{ ok: boolean; eliminado: string }>(res)
  },

  async vaciarMateriales(borrarNotasObsidian = true): Promise<VaciarMaterialesResponse> {
    const res = await fetch(`${BASE_URL}/api/material/vaciar`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ borrar_notas_obsidian: borrarNotasObsidian }),
    })
    return handleResponse<VaciarMaterialesResponse>(res)
  },

  // Tutoría
  async iniciarTutoria(data: IniciarTutoriaRequest): Promise<SesionTutoriaResponse> {
    const res = await fetch(`${BASE_URL}/api/tutoria/iniciar`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    return handleResponse<SesionTutoriaResponse>(res)
  },

  async crearAsignaturaEjemplo(): Promise<
    MateriasResponse & { creada: boolean; materia: { slug: string; nombre: string } }
  > {
    const res = await fetch(`${BASE_URL}/api/materias/ejemplo`, {
      method: 'POST',
    })
    return handleResponse<
      MateriasResponse & { creada: boolean; materia: { slug: string; nombre: string } }
    >(res)
  },

  async resolverDuda(sesion_id: string, data: ResolverDudaRequest): Promise<ResolverDudaResponse> {
    const res = await fetch(`${BASE_URL}/api/tutoria/${encodeURIComponent(sesion_id)}/duda`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    return handleResponse<ResolverDudaResponse>(res)
  },

  async finalizarTutoria(sesion_id: string): Promise<FinalizarTutoriaResponse> {
    const res = await fetch(`${BASE_URL}/api/tutoria/${encodeURIComponent(sesion_id)}/finalizar`, {
      method: 'POST',
    })
    return handleResponse<FinalizarTutoriaResponse>(res)
  },

  // Quiz
  /** Quiz con preguntas nuevas; `materia` lo limita a una asignatura, `cantidad` va de 1 a 10. */
  async generarQuiz(opciones: { materia?: string; cantidad?: number } = {}): Promise<GenerarQuizResponse> {
    const q = new URLSearchParams()
    if (opciones.materia) q.set('materia', opciones.materia)
    if (opciones.cantidad) q.set('cantidad', String(opciones.cantidad))
    const consulta = q.toString()
    const sufijo = consulta ? `?${consulta}` : ''
    const res = await fetch(`${BASE_URL}/api/quiz/generar${sufijo}`)
    return handleResponse<GenerarQuizResponse>(res)
  },

  async comprobarPreguntaQuiz(
    quiz_id: string,
    indice: number,
    respuesta: string
  ): Promise<ComprobacionPreguntaResponse> {
    const res = await fetch(`${BASE_URL}/api/quiz/comprobar`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ quiz_id, indice, respuesta }),
    })
    return handleResponse<ComprobacionPreguntaResponse>(res)
  },

  async evaluarQuiz(data: EvaluarQuizRequest): Promise<EvaluarQuizResponse> {
    const res = await fetch(`${BASE_URL}/api/quiz/evaluar`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    return handleResponse<EvaluarQuizResponse>(res)
  },

  // Repaso espaciado
  async getResumenRepaso(materia?: string): Promise<ResumenRepaso> {
    const sufijo = materia ? `?materia=${encodeURIComponent(materia)}` : ''
    const res = await fetch(`${BASE_URL}/api/repaso/resumen${sufijo}`)
    return handleResponse<ResumenRepaso>(res)
  },

  /** Quiz con las preguntas vencidas (de una asignatura si se indica); se corrige con `evaluarQuiz`. */
  async repasoPendiente(materia?: string): Promise<GenerarQuizResponse> {
    const sufijo = materia ? `?materia=${encodeURIComponent(materia)}` : ''
    const res = await fetch(`${BASE_URL}/api/repaso/pendientes${sufijo}`)
    return handleResponse<GenerarQuizResponse>(res)
  },

  async eliminarTarjeta(tarjeta_id: string): Promise<{ ok: boolean }> {
    const res = await fetch(`${BASE_URL}/api/repaso/tarjetas/${encodeURIComponent(tarjeta_id)}`, {
      method: 'DELETE',
    })
    return handleResponse(res)
  },

  async getHistorial(materia?: string, tema?: string): Promise<HistorialResponse> {
    const q = new URLSearchParams()
    if (materia) q.set('materia', materia)
    if (tema) q.set('tema', tema)
    const res = await fetch(`${BASE_URL}/api/repaso/historial?${q.toString()}`)
    return handleResponse<HistorialResponse>(res)
  },

  // Guías offline
  async listarGuias(): Promise<ListaGuiasResponse> {
    const res = await fetch(`${BASE_URL}/api/guias`)
    return handleResponse<ListaGuiasResponse>(res)
  },

  async getGuiasPendientes(): Promise<ListaGuiasResponse> {
    const res = await fetch(`${BASE_URL}/api/guias/pendientes`)
    return handleResponse<ListaGuiasResponse>(res)
  },

  async getGuia(id: string): Promise<Guia> {
    const res = await fetch(`${BASE_URL}/api/guias/${encodeURIComponent(id)}`)
    return handleResponse<Guia>(res)
  },

  async descargarPdfGuia(id: string): Promise<{ blob: Blob; filename: string }> {
    const res = await fetch(`${BASE_URL}/api/guias/${encodeURIComponent(id)}/pdf`)
    if (!res.ok) {
      let msg = `Error ${res.status}`
      try {
        const err = await res.json()
        if (err && typeof err.detail === 'string') msg = err.detail
      } catch {
        // sin JSON
      }
      throw new Error(msg)
    }
    const disp = res.headers.get('content-disposition') || ''
    const matchUtf8 = /filename\*=UTF-8''([^;]+)/i.exec(disp)
    const matchAscii = /filename="?([^";]+)"?/i.exec(disp)
    let filename = `guia-${id}.pdf`
    if (matchUtf8?.[1]) {
      try {
        filename = decodeURIComponent(matchUtf8[1])
      } catch {
        filename = matchAscii?.[1] || filename
      }
    } else if (matchAscii?.[1]) {
      filename = matchAscii[1]
    }
    return { blob: await res.blob(), filename }
  },

  async eliminarGuia(id: string): Promise<{ ok: boolean }> {
    const res = await fetch(`${BASE_URL}/api/guias/${encodeURIComponent(id)}`, {
      method: 'DELETE',
    })
    return handleResponse(res)
  },

  /** Registra la guía con sus clases; el contenido se genera después, clase a clase. */
  async crearGuia(materia: string, temas: string[], tiempo_minutos?: number): Promise<Guia> {
    const res = await fetch(`${BASE_URL}/api/guias`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ materia, temas, tiempo_minutos }),
    })
    return handleResponse<Guia>(res)
  },

  async generarClaseGuia(id: string, indice: number): Promise<ClaseGuia> {
    const res = await fetch(`${BASE_URL}/api/guias/${encodeURIComponent(id)}/clases/${indice}`, {
      method: 'POST',
    })
    return handleResponse<ClaseGuia>(res)
  },

  async registrarRevisionGuia(id: string, data: RevisionGuiaRequest): Promise<RevisionGuiaResponse> {
    const res = await fetch(`${BASE_URL}/api/guias/${encodeURIComponent(id)}/revision`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    return handleResponse<RevisionGuiaResponse>(res)
  },

  // Sincronización opcional Web <-> Desktop
  async getEstadoSync(): Promise<EstadoSync> {
    const res = await fetch(`${BASE_URL}/api/sync/estado`)
    return handleResponse<EstadoSync>(res)
  },

  async conectarSync(data: {
    url_servidor: string
    correo: string
    contrasena: string
  }): Promise<EstadoSync> {
    const res = await fetch(`${BASE_URL}/api/sync/conectar`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    return handleResponse<EstadoSync>(res)
  },

  async desconectarSync(): Promise<EstadoSync> {
    const res = await fetch(`${BASE_URL}/api/sync/desconectar`, { method: 'POST' })
    return handleResponse<EstadoSync>(res)
  },

  async ejecutarSync(modo: ModoSincronizacion = 'fusionar'): Promise<ResultadoSync> {
    const res = await fetch(`${BASE_URL}/api/sync/ejecutar`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ modo }),
    })
    return handleResponse<ResultadoSync>(res)
  },

  async deshacerRevisionGuia(id: string): Promise<unknown> {
    const res = await fetch(`${BASE_URL}/api/guias/${encodeURIComponent(id)}/deshacer`, {
      method: 'POST',
    })
    return handleResponse(res)
  },
}
