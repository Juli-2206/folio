"""Fotos de perfil (opcionales).

Seguridad: la imagen se abre con Pillow y se vuelve a codificar como JPEG
cuadrado de 400×400. Así se descarta cualquier contenido que no sea imagen
(metadatos, scripts incrustados) y el nombre del archivo nunca viene del usuario.
"""
import uuid
from io import BytesIO
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import Usuario
from ..schemas import UsuarioOut
from ..security import get_current_user, registrar, require_permiso

router = APIRouter(tags=["Fotos de perfil"])
Image.MAX_IMAGE_PIXELS = 25_000_000  # evita "bombas" de descompresión
TIPOS = {"image/jpeg", "image/png", "image/webp"}


def _carpeta() -> Path:
    carpeta = Path(settings.fotos_dir)
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta


def ruta_foto(usuario: Usuario) -> Path | None:
    if not usuario.foto:
        return None
    ruta = _carpeta() / usuario.foto
    return ruta if ruta.is_file() else None


async def _procesar(archivo: UploadFile) -> bytes:
    if archivo.content_type not in TIPOS:
        raise HTTPException(status_code=415, detail="Formato no permitido. Use JPG, PNG o WEBP")
    datos = await archivo.read(settings.foto_max_bytes + 1)
    if len(datos) > settings.foto_max_bytes:
        raise HTTPException(status_code=413, detail="La foto supera el tamaño máximo de 2 MB")
    try:
        imagen = Image.open(BytesIO(datos))
        imagen.verify()
        imagen = Image.open(BytesIO(datos))
        imagen = ImageOps.exif_transpose(imagen).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(status_code=422, detail="El archivo no es una imagen válida")
    imagen = ImageOps.fit(imagen, (400, 400), method=Image.Resampling.LANCZOS)
    salida = BytesIO()
    imagen.save(salida, "JPEG", quality=85)
    return salida.getvalue()


def _guardar(db: Session, usuario: Usuario, contenido: bytes) -> None:
    anterior = ruta_foto(usuario)
    nombre = f"{uuid.uuid4().hex}.jpg"
    (_carpeta() / nombre).write_bytes(contenido)
    usuario.foto = nombre
    if anterior:
        anterior.unlink(missing_ok=True)


def _quitar(usuario: Usuario) -> None:
    anterior = ruta_foto(usuario)
    usuario.foto = None
    if anterior:
        anterior.unlink(missing_ok=True)


@router.get("/api/usuarios/{usuario_id}/foto", summary="Foto de perfil de un usuario",
            response_class=Response, responses={200: {"content": {"image/jpeg": {}}}})
def ver_foto(usuario_id: int, db: Session = Depends(get_db), _: Usuario = Depends(get_current_user)):
    usuario = db.get(Usuario, usuario_id)
    ruta = ruta_foto(usuario) if usuario else None
    if ruta is None:
        raise HTTPException(status_code=404, detail="El usuario no tiene foto")
    return Response(content=ruta.read_bytes(), media_type="image/jpeg",
                    headers={"Cache-Control": "private, max-age=300"})


@router.put("/api/auth/foto", response_model=UsuarioOut, summary="Subir o cambiar mi foto")
async def subir_mi_foto(request: Request, archivo: UploadFile = File(...), db: Session = Depends(get_db),
                        usuario: Usuario = Depends(get_current_user)):
    _guardar(db, usuario, await _procesar(archivo))
    registrar(db, request, usuario.email, "cambiar_foto", "usuario", usuario.id)
    db.commit()
    return usuario


@router.delete("/api/auth/foto", response_model=UsuarioOut, summary="Quitar mi foto")
def quitar_mi_foto(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)):
    _quitar(usuario)
    registrar(db, request, usuario.email, "quitar_foto", "usuario", usuario.id)
    db.commit()
    return usuario


@router.put("/api/admin/usuarios/{usuario_id}/foto", response_model=UsuarioOut, tags=["Usuarios"],
            summary="Subir o cambiar la foto de un usuario")
async def subir_foto(usuario_id: int, request: Request, archivo: UploadFile = File(...), db: Session = Depends(get_db),
                     admin: Usuario = Depends(require_permiso("usuarios.administrar"))):
    usuario = db.get(Usuario, usuario_id)
    if usuario is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    _guardar(db, usuario, await _procesar(archivo))
    registrar(db, request, admin.email, "cambiar_foto", "usuario", usuario.id)
    db.commit()
    return usuario


@router.delete("/api/admin/usuarios/{usuario_id}/foto", response_model=UsuarioOut, tags=["Usuarios"],
               summary="Quitar la foto de un usuario")
def quitar_foto(usuario_id: int, request: Request, db: Session = Depends(get_db),
                admin: Usuario = Depends(require_permiso("usuarios.administrar"))):
    usuario = db.get(Usuario, usuario_id)
    if usuario is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    _quitar(usuario)
    registrar(db, request, admin.email, "quitar_foto", "usuario", usuario.id)
    db.commit()
    return usuario
