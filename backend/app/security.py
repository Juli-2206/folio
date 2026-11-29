"""Autenticación con JWT y autorización por roles.

Decisión de diseño (requisito 3.11 de Seguridad de la Información): el token
solo identifica al usuario. El rol se consulta en la base de datos en cada
solicitud, así que un cambio de rol o una desactivación aplican de inmediato.
En producción, el inicio de sesión se delega en Microsoft Entra ID (OIDC).
"""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models import Bitacora, Usuario

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def crear_token(usuario_id: int) -> str:
    ahora = datetime.now(timezone.utc)
    payload = {"sub": str(usuario_id), "iat": ahora, "exp": ahora + timedelta(minutes=settings.token_minutes)}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> Usuario:
    no_autorizado = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Sesión inválida o vencida",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        usuario_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise no_autorizado
    usuario = db.get(Usuario, usuario_id)  # rol fresco desde la BD en cada solicitud
    if usuario is None or not usuario.activo:
        raise no_autorizado
    return usuario


def require_roles(*roles: str):
    """Dependencia que permite el acceso solo a los roles indicados."""

    def verificador(usuario: Usuario = Depends(get_current_user)) -> Usuario:
        if usuario.rol not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Su rol no permite esta acción")
        return usuario

    return verificador


def registrar(db: Session, request: Request | None, email: str, accion: str,
              entidad: str, entidad_id: int | None = None, detalle: str = "") -> None:
    """Agrega una entrada a la bitácora (nunca se actualiza ni se borra)."""
    ip = request.client.host if request and request.client else ""
    db.add(Bitacora(usuario_email=email, accion=accion, entidad=entidad,
                    entidad_id=entidad_id, detalle=detalle[:500], ip=ip))
