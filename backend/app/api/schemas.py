"""Contratos de la API (lo que ve el frontend)."""
from typing import Literal
from pydantic import BaseModel, Field


class Razon(BaseModel):
    pct: float
    texto: str
    tipo: str


class PrediccionPlato(BaseModel):
    platoId: str
    fecha: str
    esperado: int
    bajo: int
    alto: int
    sugerido: int
    razones: list[Razon]


class Clima(BaseModel):
    lluvia: int
    temp: float
    tipo: str


class InfoModelo(BaseModel):
    algoritmo: str
    entrenado_con_dias: int
    wape_modelo: float
    wape_ingenuo: float
    datos: str
    version: int | None = None
    algoritmo_id: str | None = None
    wape_candidatos: dict[str, float] | None = None   # WAPE de cada candidato en la validación


class PlanSemana(BaseModel):
    dias: dict[str, dict[str, PrediccionPlato]]   # fecha -> plato -> predicción
    clima: dict[str, Clima]
    info: InfoModelo


class Salud(BaseModel):
    ok: bool
    base_de_datos: bool
    modelo_listo: bool
    datos: str | None = None


Rol = Literal["administrador", "jefe_cocina"]


class LoginIn(BaseModel):
    correo: str = Field(min_length=3, max_length=160)
    clave: str = Field(min_length=1, max_length=200)


class UsuarioOut(BaseModel):
    id: int
    nombre: str
    correo: str
    rol: Rol
    activo: bool

    model_config = {"from_attributes": True}


class SesionOut(BaseModel):
    token: str
    usuario: UsuarioOut


class UsuarioNuevo(BaseModel):
    nombre: str = Field(min_length=2, max_length=120)
    correo: str = Field(min_length=3, max_length=160, pattern=r"^[^@\s]+@[^@\s]+$")
    rol: Rol
    clave: str = Field(min_length=8, max_length=200)


class EstadoAsistente(BaseModel):
    disponible: bool
    modelo: str
    motivo: str | None = None


class MensajeIn(BaseModel):
    texto: str = Field(min_length=1, max_length=1000)


class MensajeOut(BaseModel):
    rol: Literal["usuario", "asistente"]
    texto: str


class RespuestaAsistente(BaseModel):
    respuesta: str
    herramientas: list[str]
