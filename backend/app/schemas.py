"""Esquemas Pydantic: validan cada dato que entra y definen lo que sale.

Swagger (OpenAPI) toma estos esquemas para documentar la API automáticamente.
"""
import re
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from .permisos import CARGOS, CATALOGO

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
    cargo: str = Field("", description="Auditor Junior, Auditor Senior, Auditor General o Jefe de Auditoría")
    telefono: str = Field("", max_length=30)
    email: EmailStr
    rol_id: int
    perfiles: list[AsignacionIn] = Field([], description="Perfiles asignados y su nivel por defecto")
    accesos: list[AccesoIn] = Field([], description="Excepciones por auditoría (distintas al nivel del perfil)")
    activo: bool = True

    @field_validator("cargo")
    @classmethod
    def cargo_valido(cls, valor: str) -> str:
        if valor and valor not in CARGOS:
            raise ValueError(f"Cargo no válido. Opciones: {', '.join(CARGOS)}")
        return valor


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
    tiene_foto: bool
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


# ---------- Fases y equipo ----------
TipoFase = Literal["planeacion", "ejecucion", "reporte"]
Cargo = Literal["Auditor Junior", "Auditor Senior", "Auditor General", "Jefe de Auditoría"]


class FaseIn(BaseModel):
    tipo: TipoFase
    inicio: date
    fin: date


class MiembroIn(BaseModel):
    usuario_id: int
    cargo: Cargo


class EquipoIn(BaseModel):
    miembros: list[MiembroIn] = Field(min_length=1)


class AmpliacionIn(BaseModel):
    nuevo_fin: date
    motivo: str = Field(min_length=10, max_length=1000)


class AmpliacionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    fin_anterior: date
    fin_nuevo: date
    dias_habiles: int
    motivo: str
    fecha: datetime
    usuario: AutorOut


class FaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    tipo: str
    nombre: str
    orden: int
    inicio: date | None
    fin: date | None
    fin_original: date | None
    dias_habiles: int | None = None
    estado: str = "pendiente"  # pendiente | en_curso | completada
    ampliaciones: list[AmpliacionOut] = []


class MiembroUsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str
    cargo: str
    tiene_foto: bool
    rol: PerfilCorto


class MiembroOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    cargo: str
    cargo_texto: str = ""  # "Auditor Senior de TI & SI"
    usuario: MiembroUsuarioOut


class MacrotemaIn(BaseModel):
    titulo: str = Field(min_length=3, max_length=300)
    items: list[str] = Field(min_length=1, description="Alcances del macrotema, uno por viñeta")

    @field_validator("items")
    @classmethod
    def items_limpios(cls, valor: list[str]) -> list[str]:
        limpios = [i.strip() for i in valor if i.strip()]
        if not limpios:
            raise ValueError("Agregue al menos un alcance")
        if any(len(i) > 1000 for i in limpios):
            raise ValueError("Cada alcance debe tener máximo 1000 caracteres")
        return limpios


class MacrotemaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    orden: int
    titulo: str
    items: list[str]


class MacrotemaFijoOut(BaseModel):
    titulo: str
    items: list[str]


class MoverIn(BaseModel):
    direccion: Literal["subir", "bajar"]


class CandidatoOut(MiembroUsuarioOut):
    pass


# ---------- Auditorías ----------
class AuditoriaIn(BaseModel):
    codigo: str = Field(min_length=3, max_length=40, examples=["AI_TI_1_2027"])
    nombre: str = Field(min_length=5, max_length=200)
    objetivo: str = Field(min_length=10)
    periodo_desde: date
    periodo_hasta: date
    perfil_id: int
    fases: list[FaseIn] = Field(min_length=3, max_length=3,
                                description="Planeación, ejecución y reporte; seguimiento depende de los planes de acción")
    equipo: list[MiembroIn] = Field(min_length=1)

    @model_validator(mode="after")
    def validar(self):
        if self.periodo_hasta < self.periodo_desde:
            raise ValueError("periodo_hasta no puede ser anterior a periodo_desde")
        fases = {f.tipo: f for f in self.fases}
        if set(fases) != {"planeacion", "ejecucion", "reporte"}:
            raise ValueError("Debe indicar una sola vez las fases planeacion, ejecucion y reporte")
        orden = [fases["planeacion"], fases["ejecucion"], fases["reporte"]]
        for fase in orden:
            if fase.fin < fase.inicio:
                raise ValueError(f"En {fase.tipo}, la fecha de fin es anterior a la de inicio")
        for anterior, siguiente in zip(orden, orden[1:]):
            if siguiente.inicio <= anterior.fin:
                raise ValueError(f"{siguiente.tipo} debe empezar después de que termine {anterior.tipo}")
        ids = [m.usuario_id for m in self.equipo]
        if len(ids) != len(set(ids)):
            raise ValueError("Un integrante aparece repetido en el equipo")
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
    fases: list[FaseOut] = []
    equipo: list[MiembroOut] = []
    macrotemas: list[MacrotemaOut] = []
    aspectos_generales: MacrotemaFijoOut | None = None
    planes_total: int = 0
    proximo_vencimiento: date | None = None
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
