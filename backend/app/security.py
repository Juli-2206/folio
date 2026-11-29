"""Autenticación con JWT y autorización por permisos y perfiles.

Decisión de diseño (requisito 3.11 de Seguridad de la Información): el token
solo identifica al usuario. El rol, sus permisos y los perfiles se consultan
en la base de datos en cada solicitud, así que cualquier cambio aplica de
inmediato. En producción, el inicio de sesión se delega en Microsoft Entra ID.
"""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models import Auditoria, Bitacora, Usuario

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
    usuario = db.get(Usuario, usuario_id)  # rol, permisos y perfiles frescos en cada solicitud
    if usuario is None or not usuario.activo:
        raise no_autorizado
    return usuario


def require_permiso(*permisos: str):
    """Dependencia que exige al menos uno de los permisos indicados."""

    def verificador(usuario: Usuario = Depends(get_current_user)) -> Usuario:
        if usuario.debe_cambiar_password:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                                detail="Debe cambiar su contraseña antes de continuar")
        if not any(usuario.tiene(p) for p in permisos):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Su rol no permite esta acción")
        return usuario

    return verificador


def perfiles_permitidos(usuario: Usuario) -> set[int] | None:
    """None = todos los perfiles (Auditor General); si no, los ids asignados."""
    if usuario.ve_todos_los_perfiles:
        return None
    return {a.perfil_id for a in usuario.asignaciones}


def nivel_acceso(usuario: Usuario, auditoria: Auditoria) -> str | None:
    """Nivel efectivo del usuario sobre una auditoría: 'editar', 'ver' o None (sin acceso).

    1. Quien ve todos los perfiles (Auditor General) tiene acceso completo; su rol limita qué puede hacer.
    2. Si hay una excepción para esa auditoría, manda la excepción.
    3. Si no, manda el nivel por defecto del perfil asignado.
    """
    if usuario.ve_todos_los_perfiles:
        return "editar"
    asignacion = next((a for a in usuario.asignaciones if a.perfil_id == auditoria.perfil_id), None)
    if asignacion is None:
        return None
    excepcion = next((x for x in usuario.accesos if x.auditoria_id == auditoria.id), None)
    nivel = excepcion.nivel if excepcion else asignacion.nivel
    return None if nivel == "ninguno" else nivel


def verificar_acceso(usuario: Usuario, auditoria: Auditoria, editar: bool = False) -> str:
    nivel = nivel_acceso(usuario, auditoria)
    if nivel is None:
        # 404 y no 403: no se revela que la auditoría existe
        raise HTTPException(status_code=404, detail="Auditoría no encontrada")
    if editar and nivel != "editar":
        raise HTTPException(status_code=403, detail="Tiene acceso de solo lectura a esta auditoría")
    return nivel


def registrar(db: Session, request: Request | None, email: str, accion: str,
              entidad: str, entidad_id: int | None = None, detalle: str = "") -> None:
    """Agrega una entrada a la bitácora (nunca se actualiza ni se borra)."""
    ip = request.client.host if request and request.client else ""
    db.add(Bitacora(usuario_email=email, accion=accion, entidad=entidad,
                    entidad_id=entidad_id, detalle=detalle[:500], ip=ip))
