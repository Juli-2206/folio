"""Conexión a la base de datos con SQLAlchemy.

En desarrollo se usa SQLite; en producción basta con cambiar DATABASE_URL
a SQL Server (mssql+pyodbc://...) sin tocar el resto del código.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """Dependencia de FastAPI: abre una sesión por solicitud y la cierra al final."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
