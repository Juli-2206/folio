"""Modelo de datos de Folio.

Auditoría → Alcance (papel de trabajo AP.PT.Ax, con sus imágenes) → Hallazgo → Plan de acción.
Cada auditoría pertenece a un Perfil (Procesos, Centros Operativos, TI & SI).
Cada usuario tiene un Rol (con sus permisos) y uno o varios Perfiles.
"""
from datetime import date, datetime, timezone

from sqlalchemy import JSON, Boolean, Column, Date, DateTime, ForeignKey, Integer, String, Table, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def ahora() -> datetime:
    return datetime.now(timezone.utc)


class Perfil(Base):
    """Clasificación que agrupa auditorías: Procesos, Centros Operativos, TI & SI..."""

    __tablename__ = "perfiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(80), unique=True)
    descripcion: Mapped[str] = mapped_column(String(300), default="")
    activo: Mapped[bool] = mapped_column(Boolean, default=True)


class Rol(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(60), unique=True)
    descripcion: Mapped[str] = mapped_column(String(300), default="")
    permisos: Mapped[list[str]] = mapped_column(JSON, default=list)

    usuarios: Mapped[list["Usuario"]] = relationship(back_populates="rol")


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))
    cargo: Mapped[str] = mapped_column(String(120), default="")
    telefono: Mapped[str] = mapped_column(String(30), default="")
    email: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    rol_id: Mapped[int] = mapped_column(ForeignKey("roles.id"))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    intentos_fallidos: Mapped[int] = mapped_column(Integer, default=0)
    debe_cambiar_password: Mapped[bool] = mapped_column(Boolean, default=True)
    foto: Mapped[str | None] = mapped_column(String(80), nullable=True)  # archivo en FOTOS_DIR
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)
    ultimo_acceso: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    rol: Mapped[Rol] = relationship(back_populates="usuarios", lazy="joined")
    # Perfiles asignados con su nivel por defecto (editar | ver)
    asignaciones: Mapped[list["UsuarioPerfil"]] = relationship(
        back_populates="usuario", cascade="all, delete-orphan", lazy="selectin")
    # Excepciones por auditoría (editar | ver | ninguno)
    accesos: Mapped[list["AccesoAuditoria"]] = relationship(
        back_populates="usuario", cascade="all, delete-orphan", lazy="selectin")

    @property
    def perfiles(self) -> list[Perfil]:
        return sorted((a.perfil for a in self.asignaciones), key=lambda p: p.nombre)

    def tiene(self, permiso: str) -> bool:
        return permiso in (self.rol.permisos or [])

    @property
    def ve_todos_los_perfiles(self) -> bool:
        return self.tiene("perfiles.todos")

    @property
    def tiene_foto(self) -> bool:
        return bool(self.foto)


class UsuarioPerfil(Base):
    """Perfil asignado a un usuario, con el nivel por defecto para sus auditorías."""

    __tablename__ = "usuario_perfil"

    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True)
    perfil_id: Mapped[int] = mapped_column(ForeignKey("perfiles.id"), primary_key=True)
    nivel: Mapped[str] = mapped_column(String(10), default="editar")  # editar | ver

    usuario: Mapped["Usuario"] = relationship(back_populates="asignaciones")
    perfil: Mapped[Perfil] = relationship(lazy="joined")


class AccesoAuditoria(Base):
    """Excepción al nivel del perfil para una auditoría concreta."""

    __tablename__ = "acceso_auditoria"
    __table_args__ = (UniqueConstraint("usuario_id", "auditoria_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"))
    auditoria_id: Mapped[int] = mapped_column(ForeignKey("auditorias.id", ondelete="CASCADE"))
    nivel: Mapped[str] = mapped_column(String(10))  # editar | ver | ninguno

    usuario: Mapped["Usuario"] = relationship(back_populates="accesos")
    auditoria: Mapped["Auditoria"] = relationship(lazy="joined")

    @property
    def perfil_id(self) -> int:
        return self.auditoria.perfil_id


class Auditoria(Base):
    __tablename__ = "auditorias"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(40), unique=True)
    nombre: Mapped[str] = mapped_column(String(200))
    objetivo: Mapped[str] = mapped_column(Text)
    periodo_desde: Mapped[date] = mapped_column(Date)
    periodo_hasta: Mapped[date] = mapped_column(Date)
    perfil_id: Mapped[int] = mapped_column(ForeignKey("perfiles.id"), index=True)
    # borrador | en_revision | aprobada
    estado: Mapped[str] = mapped_column(String(20), default="borrador")
    creado_por: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)
    # Aprobación de la versión final del informe por parte de los auditados (llega por correo).
    # Mientras no se registre, los hallazgos y sus planes de acción se pueden editar.
    aprobacion_auditados: Mapped[date | None] = mapped_column(Date, nullable=True)
    aprobacion_registrada_por: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)

    perfil: Mapped[Perfil] = relationship(lazy="joined")
    alcances: Mapped[list["Alcance"]] = relationship(
        back_populates="auditoria", cascade="all, delete-orphan", order_by="Alcance.referencia"
    )
    fases: Mapped[list["FaseAuditoria"]] = relationship(
        back_populates="auditoria", cascade="all, delete-orphan", order_by="FaseAuditoria.orden"
    )
    equipo: Mapped[list["MiembroEquipo"]] = relationship(
        back_populates="auditoria", cascade="all, delete-orphan", order_by="MiembroEquipo.id"
    )
    macrotemas: Mapped[list["MacrotemaAlcance"]] = relationship(
        back_populates="auditoria", cascade="all, delete-orphan", order_by="MacrotemaAlcance.orden"
    )


# Auditores que elaboraron cada papel de trabajo (pueden ser varios)
papel_elaboradores = Table(
    "papel_elaboradores", Base.metadata,
    Column("papel_id", ForeignKey("alcances.id", ondelete="CASCADE"), primary_key=True),
    Column("usuario_id", ForeignKey("usuarios.id"), primary_key=True),
)


class Alcance(Base):
    """Papel de trabajo (AP.PT.Ax): un documento independiente del informe.

    Sigue la estructura del formato institucional: 1. Identificación de la auditoría,
    2. Identificación del control (riesgos y objetivos de la prueba) y 3. Definición de la prueba
    (detalle, información utilizada, trabajo realizado y conclusiones). El contenido de las
    secciones de texto libre se guarda como una lista de bloques (párrafo, lista, tabla, imagen).
    Se va alimentando durante la auditoría y al final se cierra (queda de solo lectura).
    """

    __tablename__ = "alcances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    auditoria_id: Mapped[int] = mapped_column(ForeignKey("auditorias.id"))
    referencia: Mapped[str] = mapped_column(String(20))  # AP.PT.A1, AP.PT.A2...
    # El nombre del papel es uno de los macrotemas del alcance de la auditoría
    macrotema_id: Mapped[int | None] = mapped_column(ForeignKey("macrotemas_alcance.id"), nullable=True)
    nombre: Mapped[str] = mapped_column(String(300))
    area_proceso: Mapped[str] = mapped_column(String(200), default="")
    reviso_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    riesgos: Mapped[list[str]] = mapped_column(JSON, default=list)
    objetivos: Mapped[list[str]] = mapped_column(JSON, default=list)  # objetivos de la prueba sustantiva
    detalle_prueba: Mapped[list[dict]] = mapped_column(JSON, default=list)
    informacion_utilizada: Mapped[list[dict]] = mapped_column(JSON, default=list)
    trabajo_realizado: Mapped[list[dict]] = mapped_column(JSON, default=list)
    conclusiones: Mapped[list[dict]] = mapped_column(JSON, default=list)
    estado: Mapped[str] = mapped_column(String(10), default="abierto")  # abierto | cerrado
    cerrado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    cerrado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)  # control de concurrencia optimista
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora, onupdate=ahora)

    auditoria: Mapped[Auditoria] = relationship(back_populates="alcances")
    elaboradores: Mapped[list["Usuario"]] = relationship(secondary=papel_elaboradores, lazy="selectin",
                                                         order_by="Usuario.nombre")
    macrotema: Mapped["MacrotemaAlcance | None"] = relationship(back_populates="papeles")
    reviso: Mapped["Usuario | None"] = relationship(foreign_keys=[reviso_id], lazy="joined")
    cerrado_por: Mapped["Usuario | None"] = relationship(foreign_keys=[cerrado_por_id], lazy="joined")
    imagenes: Mapped[list["ImagenPapel"]] = relationship(back_populates="papel", cascade="all, delete-orphan")
    hallazgos: Mapped[list["Hallazgo"]] = relationship(
        back_populates="alcance", cascade="all, delete-orphan", order_by="Hallazgo.id"
    )

    SECCIONES = ("detalle_prueba", "informacion_utilizada", "trabajo_realizado", "conclusiones")


class ImagenPapel(Base):
    """Imagen cargada a un papel de trabajo (evidencia, captura de un correo...).

    El archivo se vuelve a codificar al subirlo y se guarda fuera de la carpeta web con un
    nombre aleatorio; solo se entrega por la API a quien tiene acceso a la auditoría.
    """

    __tablename__ = "imagenes_papel"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    papel_id: Mapped[int] = mapped_column(ForeignKey("alcances.id", ondelete="CASCADE"), index=True)
    archivo: Mapped[str] = mapped_column(String(80))
    ancho: Mapped[int] = mapped_column(Integer)
    alto: Mapped[int] = mapped_column(Integer)
    subido_por: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)

    papel: Mapped[Alcance] = relationship(back_populates="imagenes")


class Hallazgo(Base):
    __tablename__ = "hallazgos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    alcance_id: Mapped[int] = mapped_column(ForeignKey("alcances.id"))
    titulo: Mapped[str] = mapped_column(String(250))
    antecedente: Mapped[str] = mapped_column(Text)   # criterio
    descripcion: Mapped[str] = mapped_column(Text)   # condición
    causas: Mapped[str] = mapped_column(Text)
    efectos: Mapped[str] = mapped_column(Text)
    nivel_riesgo: Mapped[str] = mapped_column(String(10))  # alto | medio | bajo

    alcance: Mapped[Alcance] = relationship(back_populates="hallazgos")
    planes: Mapped[list["PlanAccion"]] = relationship(
        back_populates="hallazgo", cascade="all, delete-orphan", order_by="PlanAccion.id"
    )
    comentarios: Mapped[list["Comentario"]] = relationship(
        back_populates="hallazgo", cascade="all, delete-orphan", order_by="Comentario.id"
    )


class PlanAccion(Base):
    __tablename__ = "planes_accion"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    hallazgo_id: Mapped[int] = mapped_column(ForeignKey("hallazgos.id"))
    accion: Mapped[str] = mapped_column(Text)
    responsable: Mapped[str] = mapped_column(String(150))
    fecha_compromiso: Mapped[date] = mapped_column(Date)

    hallazgo: Mapped[Hallazgo] = relationship(back_populates="planes")


class Comentario(Base):
    """Comentario de revisión sobre un campo concreto de un hallazgo."""

    __tablename__ = "comentarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    hallazgo_id: Mapped[int] = mapped_column(ForeignKey("hallazgos.id"))
    campo: Mapped[str] = mapped_column(String(30))
    texto: Mapped[str] = mapped_column(Text)
    autor_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    resuelto: Mapped[bool] = mapped_column(Boolean, default=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)

    hallazgo: Mapped[Hallazgo] = relationship(back_populates="comentarios")
    autor: Mapped[Usuario] = relationship()


class Bitacora(Base):
    """Registro de solo inserción: quién hizo qué, cuándo y desde dónde."""

    __tablename__ = "bitacora"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)
    usuario_email: Mapped[str] = mapped_column(String(120))
    accion: Mapped[str] = mapped_column(String(60))
    entidad: Mapped[str] = mapped_column(String(40))
    entidad_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    detalle: Mapped[str] = mapped_column(Text, default="")
    ip: Mapped[str] = mapped_column(String(64), default="")


FASES = {  # tipo: (orden, nombre)
    "planeacion": (1, "Planeación"),
    "ejecucion": (2, "Ejecución"),
    "reporte": (3, "Reporte"),
    "seguimiento": (4, "Seguimiento"),
}



class FaseAuditoria(Base):
    """Fase del cronograma. Seguimiento no tiene fechas propias (dependen de los planes de acción)."""

    __tablename__ = "fases_auditoria"
    __table_args__ = (UniqueConstraint("auditoria_id", "tipo"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    auditoria_id: Mapped[int] = mapped_column(ForeignKey("auditorias.id", ondelete="CASCADE"))
    tipo: Mapped[str] = mapped_column(String(20))
    orden: Mapped[int] = mapped_column(Integer)
    inicio: Mapped[date | None] = mapped_column(Date, nullable=True)
    fin: Mapped[date | None] = mapped_column(Date, nullable=True)
    fin_original: Mapped[date | None] = mapped_column(Date, nullable=True)

    auditoria: Mapped[Auditoria] = relationship(back_populates="fases")
    ampliaciones: Mapped[list["AmpliacionFase"]] = relationship(
        back_populates="fase", cascade="all, delete-orphan", order_by="AmpliacionFase.id", lazy="selectin"
    )

    @property
    def nombre(self) -> str:
        return FASES[self.tipo][1]


class AmpliacionFase(Base):
    """Registro de cada ampliación: quién, cuándo, cuánto y por qué."""

    __tablename__ = "ampliaciones_fase"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fase_id: Mapped[int] = mapped_column(ForeignKey("fases_auditoria.id", ondelete="CASCADE"))
    fin_anterior: Mapped[date] = mapped_column(Date)
    fin_nuevo: Mapped[date] = mapped_column(Date)
    dias_habiles: Mapped[int] = mapped_column(Integer)
    motivo: Mapped[str] = mapped_column(Text)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)

    fase: Mapped[FaseAuditoria] = relationship(back_populates="ampliaciones")
    usuario: Mapped[Usuario] = relationship(lazy="joined")


class MiembroEquipo(Base):
    __tablename__ = "equipo_auditoria"
    __table_args__ = (UniqueConstraint("auditoria_id", "usuario_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    auditoria_id: Mapped[int] = mapped_column(ForeignKey("auditorias.id", ondelete="CASCADE"))
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    cargo: Mapped[str] = mapped_column(String(40))  # Auditor Junior | Auditor Senior | Auditor General | Jefe de Auditoría

    auditoria: Mapped[Auditoria] = relationship(back_populates="equipo")
    usuario: Mapped[Usuario] = relationship(lazy="joined")


class MacrotemaAlcance(Base):
    """Título (macrotema) del alcance de la auditoría con sus alcances en viñetas."""

    __tablename__ = "macrotemas_alcance"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    auditoria_id: Mapped[int] = mapped_column(ForeignKey("auditorias.id", ondelete="CASCADE"))
    orden: Mapped[int] = mapped_column(Integer, default=0)
    titulo: Mapped[str] = mapped_column(String(300))
    items: Mapped[list[str]] = mapped_column(JSON, default=list)

    auditoria: Mapped[Auditoria] = relationship(back_populates="macrotemas")
    papeles: Mapped[list["Alcance"]] = relationship(back_populates="macrotema")
