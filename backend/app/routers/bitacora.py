from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Bitacora, Usuario
from ..schemas import BitacoraOut
from ..security import require_roles

router = APIRouter(prefix="/api/bitacora", tags=["Bitácora"])


@router.get("", response_model=list[BitacoraOut], summary="Consultar la bitácora (solo lectura)")
def listar(limite: int = Query(100, ge=1, le=500), db: Session = Depends(get_db),
           _: Usuario = Depends(require_roles("seguridad", "administrador"))):
    """Acceso de solo lectura para Seguridad de la Información (requisito 5.6)."""
    return db.scalars(select(Bitacora).order_by(Bitacora.id.desc()).limit(limite)).all()
