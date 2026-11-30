"""Esquemas Pydantic: validan cada dato que entra y definen lo que sale.

Swagger (OpenAPI) toma estos esquemas para documentar la API automáticamente.
"""
import re
from datetime import date, datetime
from typing import Annotated, Literal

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
    planes: list[PlanIn] = Field(min_length=1, description="Lista completa de planes (reemplaza la anterior)")


class HallazgoOut(HallazgoBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    alcance_id: int
    planes: list[PlanOut]
    comentarios: list[ComentarioOut]


# ---------- Papeles de trabajo (AP.PT.Ax) ----------
# El contenido libre de cada sección es una lista de bloques. Guardar bloques (y no HTML)
# evita inyectar código en la página y permite armar el Word con el formato institucional.
Texto = Field(default="", max_length=10_000)


class BloqueParrafo(BaseModel):
    tipo: Literal["parrafo"]
    texto: str = Texto


class BloqueSubtitulo(BaseModel):
    tipo: Literal["subtitulo"]
    texto: str = Field(default="", max_length=500)


class BloqueLista(BaseModel):
    tipo: Literal["lista"]
    estilo: Literal["vinetas", "flechas", "numeros"] = "vinetas"
    items: list[str] = Field(default_factory=list, max_length=200)

    @field_validator("items")
    @classmethod
    def _items(cls, valor: list[str]) -> list[str]:
        if any(len(i) > 5_000 for i in valor):
            raise ValueError("Cada elemento de la lista admite máximo 5.000 caracteres")
        return valor


class BloqueTabla(BaseModel):
    tipo: Literal["tabla"]
    encabezados: list[str] = Field(min_length=1, max_length=15)
    filas: list[list[str]] = Field(default_factory=list, max_length=500)
    numerar: bool = False  # agrega la columna "#" como en el formato

    @model_validator(mode="after")
    def _forma(self):
        columnas = len(self.encabezados)
        if any(len(f) != columnas for f in self.filas):
            raise ValueError("Todas las filas de la tabla deben tener el mismo número de columnas que el encabezado")
        if any(len(c) > 2_000 for f in self.filas for c in f) or any(len(c) > 200 for c in self.encabezados):
            raise ValueError("Una celda de la tabla supera el tamaño máximo")
        return self


class BloqueImagen(BaseModel):
    tipo: Literal["imagen"]
    imagen_id: int
    pie: str = Field(default="", max_length=300)
    ancho: Literal["pequena", "media", "completa"] = "completa"


Bloque = Annotated[
    BloqueParrafo | BloqueSubtitulo | BloqueLista | BloqueTabla | BloqueImagen, Field(discriminator="tipo")
]
Bloques = Annotated[list[Bloque], Field(max_length=300)]


def _limpiar_lista(valor: list[str]) -> list[str]:
    limpios = [v.strip() for v in valor if v and v.strip()]
    if any(len(v) > 1_000 for v in limpios):
        raise ValueError("Cada elemento admite máximo 1.000 caracteres")
    return limpios


class PapelCrear(BaseModel):
    referencia: str = Field(pattern=r"^AP\.PT\.A\d{1,2}$", examples=["AP.PT.A1"],
                            description="Se define al crear el papel y no se puede repetir en la auditoría")
    macrotema_id: int = Field(description="Macrotema del alcance de la auditoría que da nombre al papel")
    area_proceso: str = Field(default="", max_length=200)


class PapelActualizar(BaseModel):
    """Cambios a un papel de trabajo. Solo se modifican los campos enviados."""

    version: int = Field(description="Versión que se editó; si otra persona guardó antes, la API responde 409")
    macrotema_id: int | None = None
    area_proceso: str | None = Field(default=None, max_length=200)
    elaboradores: list[int] | None = Field(default=None, max_length=10, description="Ids de los auditores que elaboraron")
    reviso_id: int | None = None
    riesgos: list[str] | None = Field(default=None, max_length=50)
    objetivos: list[str] | None = Field(default=None, max_length=50)
    detalle_prueba: Bloques | None = None
    informacion_utilizada: Bloques | None = None
    trabajo_realizado: Bloques | None = None
    conclusiones: Bloques | None = None

    _listas = field_validator("riesgos", "objetivos")(lambda cls, v: _limpiar_lista(v) if v is not None else v)


class ReabrirIn(BaseModel):
    motivo: str = Field(min_length=10, max_length=1000)


class UsuarioCorto(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str


class ImagenOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ancho: int
    alto: int


class PapelResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    referencia: str
    nombre: str
    area_proceso: str
    estado: str
    macrotema_id: int | None = None
    elaboradores: list[UsuarioCorto] = []
    cerrado_en: datetime | None = None
    actualizado_en: datetime | None = None


class PapelOut(PapelResumen):
    auditoria_id: int
    reviso: UsuarioCorto | None = None
    cerrado_por: UsuarioCorto | None = None
    riesgos: list[str]
    objetivos: list[str]
    detalle_prueba: list[Bloque]
    informacion_utilizada: list[Bloque]
    trabajo_realizado: list[Bloque]
    conclusiones: list[Bloque]
    version: int
    # Datos de contexto para la pantalla
    fecha_auditoria: str = ""
    editable: bool = False
    acceso: str = "ver"
    pendientes_cierre: list[str] = []
    hallazgos: list[HallazgoOut] = []
    hallazgos_editables: bool = False


class AlcanceOut(PapelResumen):
    """Papel de trabajo dentro del detalle de la auditoría, con sus hallazgos."""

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
    aprobacion_auditados: date | None = None
    hallazgos_editables: bool = True  # hasta que los auditados aprueban el informe final


class AprobacionAuditadosIn(BaseModel):
    fecha: date = Field(description="Fecha del correo en que los auditados aprobaron la versión final del informe")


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
