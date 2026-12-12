"""DTOs Pydantic para el API web de Modular Learning."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field


class NuevaMateria(BaseModel):
    nombre: str = Field(min_length=1)
    carpeta: str = ""


class RenombrarMateria(BaseModel):
    nombre: str = Field(min_length=1)


class ActualizarMateria(BaseModel):
    nombre: str | None = None
    carpeta: str | None = None
    archivada: bool | None = None


class ArchivarCarpeta(BaseModel):
    carpeta: str = Field(min_length=1)
    archivada: bool = True


class IniciarTutoria(BaseModel):
    materia: str = Field(min_length=1)
    tema: str = Field(min_length=1)
    nivel_profundidad: str = "INTERMEDIO"
    enfoque: str | None = None
    clase_id: str | None = None
    modo_expres: bool = False


class Duda(BaseModel):
    paso: int
    duda: str = Field(min_length=1)


class NuevaGuia(BaseModel):
    materia: str = Field(min_length=1)
    temas: list[str] = Field(min_length=1)
    tiempo_minutos: int | None = None


class ResultadoClaseGuia(BaseModel):
    indice: int = Field(ge=0)
    resultado: str
    dudas: str = ""


class RevisionGuia(BaseModel):
    resultados: list[ResultadoClaseGuia]


class RespuestaQuiz(BaseModel):
    quiz_id: str
    respuestas: list[str]


class ComprobarPreguntaQuiz(BaseModel):
    quiz_id: str
    indice: int = Field(ge=0)
    respuesta: str


class GenerarCronograma(BaseModel):
    materia: str = Field(min_length=1, max_length=200)
    num_clases: int = Field(default=10, ge=6, le=16)
    nivel: Literal["basico", "medio", "avanzado"] = "medio"


class GuardarCronograma(BaseModel):
    materia: str = Field(min_length=1)
    datos: dict[str, Any] | list[Any]


class ActualizarPlugin(BaseModel):
    seleccion: str
    carpeta_override: str | None = None


class ConfigurarPlugin(BaseModel):
    clave: str = Field(min_length=1)
    carpeta: str | None = None
    materia: str | None = None


class AvisosVistos(BaseModel):
    respaldos: list[Annotated[str, Field(max_length=500)]] = Field(max_length=200)


class GuardarConfig(BaseModel):
    carpeta_material: str = Field(min_length=1)
    ruta_obsidian: str = Field(min_length=1)


class GuardarConfigIA(BaseModel):
    proveedor: Literal["gemini", "openai"] = "gemini"
    api_key: str = ""
    modelo: str | None = None
    base_url: str | None = None


class SincronizarMaterial(BaseModel):
    materia: str = Field(min_length=1)


class EditarClase(BaseModel):
    campos: dict[str, Any]


class NuevaClase(BaseModel):
    tema: str = Field(min_length=1)
    fecha: str = ""
    objetivo: str = ""
    contenido: str = ""
    estado: str = "pendiente"


class GuardarParciales(BaseModel):
    parciales: list[dict[str, Any]]


class IngestarProyectoRequest(BaseModel):
    materia: str = Field(min_length=1)
    nombre: str = Field(min_length=1)
    parcial: str = "general"
    ruta: str = Field(min_length=1)
    tipo: str | None = None


class VaciarMaterialesRequest(BaseModel):
    borrar_notas_obsidian: bool = True


class ActualizarNotaRequest(BaseModel):
    id: str = Field(min_length=1, max_length=500)
    contenido: str = Field(max_length=1_500_000)
