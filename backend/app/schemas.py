"""Esquemas Pydantic: validan cada dato que entra y definen lo que sale.

Swagger (OpenAPI) toma estos esquemas para documentar la API automáticamente.
"""
import re
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from .permisos import CATALOGO

Nivel = Literal["alto", "medio", "bajo"]
CampoHallazgo = Literal["titulo", "antecedente", "descripcion", "causas", "efectos", "planes"]
NivelPerfil = Literal["editar", "ver"]
NivelAuditoria = Literal["editar", "ver", "ninguno"]


def validar_politica(password: str) -> str:
    """Política de contraseñas: 10+ caracteres con mayúscula, minúscula, número y símbolo."""
    reglas = [
        (len(password) >= 10, "al menos 10 caracteres"),
        (re.search(r"[A-Z]", password), "una mayúscula"),
        (re.search(r"[a-z]", password), "una minúscula"),
        (re.search(r"\d", password), "un número"),
        (re.search(r"[^A-Za-z0-9]", password), "un símbolo"),
    ]
    faltan = [texto for ok, texto in reglas if not ok]
    if faltan:
        raise ValueError("La contraseña debe tener " + ", ".join(faltan))
    return password


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Perfiles ----------
class PerfilIn(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    descripcion: str = Field("", max_length=300)
    activo: bool = True


class PerfilOut(PerfilIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class PerfilAdminOut(PerfilOut):
    usuarios: int = 0
    auditorias: int = 0


class PerfilCorto(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str


class AuditoriaCorta(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    codigo: str
    nombre: str
    estado: str


# ---------- Roles ----------
class RolIn(BaseModel):
    nombre: str = Field(min_length=3, max_length=60)
    descripcion: str = Field("", max_length=300)
    permisos: list[str] = []

    @field_validator("permisos")
    @classmethod
    def permisos_validos(cls, valor: list[str]) -> list[str]:
        desconocidos = [p for p in valor if p not in CATALOGO]
        if desconocidos:
            raise ValueError(f"Permisos desconocidos: {', '.join(desconocidos)}")
        return sorted(set(valor))


class RolOut(RolIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class RolAdminOut(RolOut):
    usuarios: int = 0


class PermisoOut(BaseModel):
    codigo: str
    grupo: str
    descripcion: str


# ---------- Usuarios ----------
class AsignacionIn(BaseModel):
    perfil_id: int
    nivel: NivelPerfil = "editar"


class AccesoIn(BaseModel):
    auditoria_id: int
    nivel: NivelAuditoria


class UsuarioBase(BaseModel):
    nombre: str = Field(min_length=3, max_length=120)
    cargo: str = Field("", max_length=120)
    telefono: str = Field("", max_length=30)
    email: EmailStr
    rol_id: int
    perfiles: list[AsignacionIn] = Field([], description="Perfiles asignados y su nivel por defecto")
    accesos: list[AccesoIn] = Field([], description="Excepciones por auditoría (distintas al nivel del perfil)")
    activo: bool = True


class UsuarioCrear(UsuarioBase):
    password_inicial: str

    @field_validator("password_inicial")
    @classmethod
    def politica(cls, valor: str) -> str:
        return validar_politica(valor)


class UsuarioActualizar(UsuarioBase):
    pass


class AsignacionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    perfil_id: int
    nivel: str
    perfil: PerfilCorto


class AccesoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    auditoria_id: int
    nivel: str
    perfil_id: int


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str
    cargo: str
    telefono: str
    email: str
    activo: bool
    debe_cambiar_password: bool
    ultimo_acceso: datetime | None
    rol: RolOut
    perfiles: list[PerfilCorto]
    asignaciones: list[AsignacionOut]
    accesos: list[AccesoOut]


class CambioPassword(BaseModel):
    actual: str
    nueva: str

    @field_validator("nueva")
    @classmethod
    def politica(cls, valor: str) -> str:
        return validar_politica(valor)


class RestablecerPassword(BaseModel):
    nueva: str

    @field_validator("nueva")
    @classmethod
    def politica(cls, valor: str) -> str:
        return validar_politica(valor)


class AutorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str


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
    autor: AutorOut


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
    perfil_id: int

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
    perfil: PerfilCorto
    acceso: str = "ver"  # nivel del usuario que consulta: editar | ver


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
