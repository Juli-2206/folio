"""Modelo de datos único de Folio.

Auditoría → Alcance (papel de trabajo AP.PT.Ax) → Hallazgo → Plan de acción.
Los comentarios de revisión y la bitácora dan trazabilidad al proceso.
"""
from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def ahora() -> datetime:
    return datetime.now(timezone.utc)


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    nombre: Mapped[str] = mapped_column(String(120))
    # auditor | auditor_senior | auditor_general | consulta | administrador | seguridad
    rol: Mapped[str] = mapped_column(String(30))
    password_hash: Mapped[str] = mapped_column(String(200))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    intentos_fallidos: Mapped[int] = mapped_column(Integer, default=0)


class Auditoria(Base):
    __tablename__ = "auditorias"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(40), unique=True)
    nombre: Mapped[str] = mapped_column(String(200))
    objetivo: Mapped[str] = mapped_column(Text)
    periodo_desde: Mapped[date] = mapped_column(Date)
    periodo_hasta: Mapped[date] = mapped_column(Date)
    # borrador | en_revision | aprobada
    estado: Mapped[str] = mapped_column(String(20), default="borrador")
    creado_por: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)

    alcances: Mapped[list["Alcance"]] = relationship(
        back_populates="auditoria", cascade="all, delete-orphan", order_by="Alcance.referencia"
    )


class Alcance(Base):
    __tablename__ = "alcances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    auditoria_id: Mapped[int] = mapped_column(ForeignKey("auditorias.id"))
    referencia: Mapped[str] = mapped_column(String(20))  # AP.PT.A1, AP.PT.A2...
    nombre: Mapped[str] = mapped_column(String(200))
    objetivos: Mapped[str] = mapped_column(Text, default="")

    auditoria: Mapped[Auditoria] = relationship(back_populates="alcances")
    hallazgos: Mapped[list["Hallazgo"]] = relationship(
        back_populates="alcance", cascade="all, delete-orphan", order_by="Hallazgo.id"
    )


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
