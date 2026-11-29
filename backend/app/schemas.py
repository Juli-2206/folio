"""Esquemas Pydantic: validan cada dato que entra y definen lo que sale.

Swagger (OpenAPI) toma estos esquemas para documentar la API automáticamente.
"""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Rol = Literal["auditor", "auditor_senior", "auditor_general", "consulta", "administrador", "seguridad"]
Nivel = Literal["alto", "medio", "bajo"]
CampoHallazgo = Literal["titulo", "antecedente", "descripcion", "causas", "efectos", "planes"]


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    nombre: str
    rol: Rol


# ---------- Planes de acción ----------
class PlanIn(BaseModel):
    accion: str = Field(min_length=5, max_length=2000)
    responsable: str = Field(min_length=3, max_length=150)
    fecha_compromiso: date


class PlanOut(PlanIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


# ---------- Comentarios ----------
class ComentarioIn(BaseModel):
    campo: CampoHallazgo
    texto: str = Field(min_length=3, max_length=2000)


class ComentarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    campo: str
    texto: str
    resuelto: bool
    creado_en: datetime
    autor: UsuarioOut


# ---------- Hallazgos ----------
class HallazgoBase(BaseModel):
    titulo: str = Field(min_length=5, max_length=250)
    antecedente: str = Field(min_length=10, description="Criterio: norma o política que debía cumplirse")
    descripcion: str = Field(min_length=10, description="Condición encontrada")
    causas: str = Field(min_length=5)
    efectos: str = Field(min_length=5)
    nivel_riesgo: Nivel


class HallazgoIn(HallazgoBase):
    planes: list[PlanIn] = Field(min_length=1, description="Al menos un plan de acción con responsable")


class HallazgoUpdate(HallazgoBase):
    pass


class HallazgoOut(HallazgoBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    alcance_id: int
    planes: list[PlanOut]
    comentarios: list[ComentarioOut]


# ---------- Alcances ----------
class AlcanceIn(BaseModel):
    referencia: str = Field(pattern=r"^AP\.PT\.A\d{1,2}$", examples=["AP.PT.A1"])
    nombre: str = Field(min_length=3, max_length=200)
    objetivos: str = ""


class AlcanceOut(AlcanceIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    hallazgos: list[HallazgoOut]


# ---------- Auditorías ----------
class AuditoriaIn(BaseModel):
    codigo: str = Field(min_length=3, max_length=40, examples=["AI_TI_1_2027"])
    nombre: str = Field(min_length=5, max_length=200)
    objetivo: str = Field(min_length=10)
    periodo_desde: date
    periodo_hasta: date

    @model_validator(mode="after")
    def periodo_valido(self):
        if self.periodo_hasta < self.periodo_desde:
            raise ValueError("periodo_hasta no puede ser anterior a periodo_desde")
        return self


class AuditoriaResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    codigo: str
    nombre: str
    estado: str
    periodo_desde: date
    periodo_hasta: date


class AuditoriaOut(AuditoriaResumen):
    objetivo: str
    alcances: list[AlcanceOut]
    conteo_por_nivel: dict[str, int] = {}
    comentarios_abiertos: int = 0


class BitacoraOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    fecha: datetime
    usuario_email: str
    accion: str
    entidad: str
    entidad_id: int | None
    detalle: str
    ip: str
