from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import Usuario
from ..schemas import Token, UsuarioOut
from ..security import crear_token, get_current_user, registrar, verify_password

router = APIRouter(prefix="/api/auth", tags=["Autenticación"])


@router.post("/login", response_model=Token, summary="Iniciar sesión")
def login(request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Recibe usuario (correo) y contraseña y devuelve un token JWT.

    Tras `MAX_LOGIN_ATTEMPTS` intentos fallidos la cuenta queda bloqueada.
    """
    usuario = db.scalar(select(Usuario).where(Usuario.email == form.username.lower()))
    error = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario o contraseña incorrectos")

    if usuario is None:
        registrar(db, request, form.username, "login_fallido", "usuario")
        db.commit()
        raise error
    if not usuario.activo:
        raise HTTPException(status_code=status.HTTP_423_LOCKED, detail="Cuenta bloqueada. Contacte al administrador")
    if not verify_password(form.password, usuario.password_hash):
        usuario.intentos_fallidos += 1
        if usuario.intentos_fallidos >= settings.max_login_attempts:
            usuario.activo = False
            registrar(db, request, usuario.email, "cuenta_bloqueada", "usuario", usuario.id)
        registrar(db, request, usuario.email, "login_fallido", "usuario", usuario.id)
        db.commit()
        raise error

    usuario.intentos_fallidos = 0
    registrar(db, request, usuario.email, "login", "usuario", usuario.id)
    db.commit()
    return Token(access_token=crear_token(usuario.id))


@router.get("/me", response_model=UsuarioOut, summary="Usuario de la sesión actual")
def me(usuario: Usuario = Depends(get_current_user)):
    return usuario


@router.post("/logout", status_code=204, summary="Cerrar sesión (queda en la bitácora)")
def logout(request: Request, usuario: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    registrar(db, request, usuario.email, "logout", "usuario", usuario.id)
    db.commit()
