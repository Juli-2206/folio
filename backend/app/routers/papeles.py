"""Papeles de trabajo (AP.PT.Ax): documentos independientes del informe final.

Un papel de trabajo se crea en la auditoría, se va alimentando mientras dura (texto, listas,
tablas e imágenes de evidencia) y al final se cierra: desde ese momento es de solo lectura.
Solo quien tiene el permiso «papeles.reabrir» puede reabrirlo, indicando el motivo.
"""
import uuid
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import Alcance, Auditoria, ImagenPapel, MacrotemaAlcance, Usuario
from ..papel_documento import generar_papel
from ..schemas import ImagenOut, PapelActualizar, PapelCrear, PapelOut, ReabrirIn
from ..security import nivel_acceso, registrar, require_permiso, verificar_acceso

router = APIRouter(tags=["Papeles de trabajo"])

Image.MAX_IMAGE_PIXELS = 40_000_000  # evita "bombas" de descompresión
TIPOS = {"image/jpeg", "image/png", "image/webp", "image/gif"}
ANCHO_MAX = 1800  # px; suficiente para una hoja carta a buena resolución
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


# ---------- utilidades ----------
def carpeta_imagenes() -> Path:
    carpeta = Path(settings.papeles_dir)
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta


def ruta_imagen(imagen: ImagenPapel) -> Path:
    return carpeta_imagenes() / imagen.archivo


def fecha_auditoria(auditoria: Auditoria) -> str:
    """'6 de julio a 21 de agosto de 2026', de la primera a la última fase con fechas."""
    inicios = [f.inicio for f in auditoria.fases if f.inicio]
    fines = [f.fin for f in auditoria.fases if f.fin]
    if not inicios or not fines:
        return ""
    desde, hasta = min(inicios), max(fines)
    if desde.year == hasta.year:
        return f"{desde.day} de {MESES[desde.month - 1]} a {hasta.day} de {MESES[hasta.month - 1]} de {hasta.year}"
    return (f"{desde.day} de {MESES[desde.month - 1]} de {desde.year} a "
            f"{hasta.day} de {MESES[hasta.month - 1]} de {hasta.year}")


def pendientes_cierre(papel: Alcance) -> list[str]:
    """Lo que falta diligenciar para poder cerrar el papel de trabajo."""
    faltan = []
    if not papel.area_proceso.strip():
        faltan.append("Área/Proceso/Procedimiento")
    if not papel.elaboradores:
        faltan.append("Auditor que elaboró")
    if papel.reviso_id is None:
        faltan.append("Auditor que revisó")
    if not papel.riesgos:
        faltan.append("Riesgos")
    if not papel.objetivos:
        faltan.append("Objetivo de la prueba sustantiva")
    for campo, texto in (("detalle_prueba", "Detalle de la prueba"), ("trabajo_realizado", "Trabajo realizado")):
        if not getattr(papel, campo):
            faltan.append(texto)
    if not papel.conclusiones and not papel.hallazgos:
        faltan.append("Conclusiones (texto o hallazgos)")
    return faltan


def _papel(db: Session, papel_id: int, usuario: Usuario, editar: bool = False) -> Alcance:
    papel = db.get(Alcance, papel_id)
    if papel is None:
        raise HTTPException(status_code=404, detail="Papel de trabajo no encontrado")
    verificar_acceso(usuario, papel.auditoria, editar)  # mismo control de perfil/nivel de la auditoría
    return papel


def _abierto(papel: Alcance) -> None:
    if papel.estado == "cerrado":
        raise HTTPException(status_code=409, detail="El papel de trabajo está cerrado; no se puede modificar")
    if papel.auditoria.estado == "aprobada":
        raise HTTPException(status_code=409, detail="La auditoría ya fue aprobada; no se puede modificar")


def salida(papel: Alcance, usuario: Usuario) -> PapelOut:
    out = PapelOut.model_validate(papel)
    out.acceso = nivel_acceso(usuario, papel.auditoria) or "ver"
    out.editable = (out.acceso == "editar" and usuario.tiene("auditorias.editar")
                    and papel.estado == "abierto" and papel.auditoria.estado != "aprobada")
    out.fecha_auditoria = fecha_auditoria(papel.auditoria)
    out.pendientes_cierre = pendientes_cierre(papel)
    out.hallazgos_editables = (out.acceso == "editar" and usuario.tiene("auditorias.editar")
                               and papel.auditoria.aprobacion_auditados is None)
    return out


def _miembro(auditoria: Auditoria, usuario_id: int | None, campo: str) -> None:
    if usuario_id is not None and usuario_id not in {m.usuario_id for m in auditoria.equipo}:
        raise HTTPException(status_code=422, detail=f"«{campo}» debe ser un integrante del equipo auditor")


def _macrotema(auditoria: Auditoria, macrotema_id: int) -> MacrotemaAlcance:
    macrotema = next((m for m in auditoria.macrotemas if m.id == macrotema_id), None)
    if macrotema is None:
        raise HTTPException(status_code=422, detail="El nombre del papel debe ser uno de los macrotemas del alcance")
    return macrotema


def _imagenes_usadas(papel: Alcance) -> set[int]:
    return {b["imagen_id"] for campo in Alcance.SECCIONES for b in getattr(papel, campo) or []
            if b.get("tipo") == "imagen"}


# ---------- crear y consultar ----------
@router.post("/api/auditorias/{auditoria_id}/papeles", response_model=PapelOut, status_code=201,
             summary="Crear papel de trabajo (AP.PT.Ax)")
def crear(auditoria_id: int, datos: PapelCrear, request: Request, db: Session = Depends(get_db),
          usuario: Usuario = Depends(require_permiso("auditorias.editar"))):
    auditoria = db.get(Auditoria, auditoria_id)
    if auditoria is None:
        raise HTTPException(status_code=404, detail="Auditoría no encontrada")
    verificar_acceso(usuario, auditoria, editar=True)
    if auditoria.estado == "aprobada":
        raise HTTPException(status_code=409, detail="La auditoría ya fue aprobada")
    if any(a.referencia.upper() == datos.referencia.upper() for a in auditoria.alcances):
        raise HTTPException(status_code=409, detail=f"La referencia {datos.referencia} ya se usó en esta auditoría")
    macrotema = _macrotema(auditoria, datos.macrotema_id)
    papel = Alcance(auditoria_id=auditoria.id, referencia=datos.referencia, macrotema_id=macrotema.id,
                    nombre=macrotema.titulo, area_proceso=datos.area_proceso)
    if usuario.id in {m.usuario_id for m in auditoria.equipo}:
        papel.elaboradores = [usuario]  # quien crea el papel queda como primer auditor que elaboró
    db.add(papel)
    db.flush()
    registrar(db, request, usuario.email, "crear", "papel_trabajo", papel.id, datos.referencia)
    db.commit()
    db.refresh(papel)
    return salida(papel, usuario)


@router.get("/api/papeles/{papel_id}", response_model=PapelOut, summary="Consultar un papel de trabajo")
def consultar(papel_id: int, db: Session = Depends(get_db),
              usuario: Usuario = Depends(require_permiso("auditorias.ver"))):
    return salida(_papel(db, papel_id, usuario), usuario)


@router.put("/api/papeles/{papel_id}", response_model=PapelOut,
            summary="Guardar cambios (solo los campos enviados; exige la versión editada)")
def actualizar(papel_id: int, datos: PapelActualizar, request: Request, db: Session = Depends(get_db),
               usuario: Usuario = Depends(require_permiso("auditorias.editar"))):
    papel = _papel(db, papel_id, usuario, editar=True)
    _abierto(papel)
    if datos.version != papel.version:
        raise HTTPException(status_code=409, detail="Otra persona guardó cambios en este papel de trabajo. "
                                                    "Recargue la página para ver la versión actual.")
    cambios = datos.model_dump(exclude_unset=True, exclude={"version"})
    if "macrotema_id" in cambios:
        macrotema = _macrotema(papel.auditoria, cambios["macrotema_id"])
        cambios["nombre"] = macrotema.titulo
    if "elaboradores" in cambios:
        ids = list(dict.fromkeys(cambios["elaboradores"]))  # sin repetidos, en el orden elegido
        for uid in ids:
            _miembro(papel.auditoria, uid, "Auditor que elaboró")
        cambios["elaboradores"] = [db.get(Usuario, uid) for uid in ids]
    if "reviso_id" in cambios:
        _miembro(papel.auditoria, cambios["reviso_id"], "Auditor que revisó")
    propias = {i.id for i in papel.imagenes}
    for campo in Alcance.SECCIONES:
        if campo in cambios and any(b["tipo"] == "imagen" and b["imagen_id"] not in propias for b in cambios[campo]):
            raise HTTPException(status_code=422, detail="Una imagen no pertenece a este papel de trabajo")
    for campo, valor in cambios.items():
        setattr(papel, campo, valor)
    # Las imágenes que ya no aparecen en ninguna sección se borran
    usadas = _imagenes_usadas(papel)
    for imagen in [i for i in papel.imagenes if i.id not in usadas]:
        ruta_imagen(imagen).unlink(missing_ok=True)
        papel.imagenes.remove(imagen)
    papel.version += 1
    registrar(db, request, usuario.email, "editar", "papel_trabajo", papel.id, ", ".join(cambios))
    db.commit()
    db.refresh(papel)
    return salida(papel, usuario)


@router.delete("/api/papeles/{papel_id}", status_code=204, summary="Eliminar un papel de trabajo sin hallazgos")
def eliminar(papel_id: int, request: Request, db: Session = Depends(get_db),
             usuario: Usuario = Depends(require_permiso("auditorias.editar"))):
    papel = _papel(db, papel_id, usuario, editar=True)
    _abierto(papel)
    if papel.hallazgos:
        raise HTTPException(status_code=409, detail="El papel de trabajo tiene hallazgos; no se puede eliminar")
    for imagen in papel.imagenes:
        ruta_imagen(imagen).unlink(missing_ok=True)
    registrar(db, request, usuario.email, "eliminar", "papel_trabajo", papel.id, papel.referencia)
    db.delete(papel)
    db.commit()
    return Response(status_code=204)


# ---------- imágenes ----------
@router.post("/api/papeles/{papel_id}/imagenes", response_model=ImagenOut, status_code=201,
             summary="Cargar una imagen (JPG, PNG, WEBP o GIF; máx. 5 MB)")
async def subir_imagen(papel_id: int, request: Request, archivo: UploadFile = File(...),
                       db: Session = Depends(get_db), usuario: Usuario = Depends(require_permiso("auditorias.editar"))):
    papel = _papel(db, papel_id, usuario, editar=True)
    _abierto(papel)
    if archivo.content_type not in TIPOS:
        raise HTTPException(status_code=415, detail="Formato no permitido. Use JPG, PNG, WEBP o GIF")
    datos = await archivo.read(settings.imagen_max_bytes + 1)
    if len(datos) > settings.imagen_max_bytes:
        raise HTTPException(status_code=413, detail="La imagen supera el tamaño máximo de 5 MB")
    try:
        Image.open(BytesIO(datos)).verify()
        imagen = ImageOps.exif_transpose(Image.open(BytesIO(datos)))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError):
        raise HTTPException(status_code=422, detail="El archivo no es una imagen válida")
    if imagen.width > ANCHO_MAX:
        imagen = imagen.resize((ANCHO_MAX, round(imagen.height * ANCHO_MAX / imagen.width)), Image.Resampling.LANCZOS)
    # Se vuelve a codificar: PNG para capturas (texto nítido), JPEG para fotos. Se descartan los metadatos.
    salida_png = archivo.content_type in {"image/png", "image/gif"}
    buffer = BytesIO()
    if salida_png:
        imagen.convert("RGBA" if imagen.mode in ("RGBA", "LA", "P") else "RGB").save(buffer, "PNG", optimize=True)
    else:
        imagen.convert("RGB").save(buffer, "JPEG", quality=88)
    nombre = f"{uuid.uuid4().hex}.{'png' if salida_png else 'jpg'}"
    (carpeta_imagenes() / nombre).write_bytes(buffer.getvalue())
    registro = ImagenPapel(papel_id=papel.id, archivo=nombre, ancho=imagen.width, alto=imagen.height,
                           subido_por=usuario.id)
    db.add(registro)
    db.flush()
    registrar(db, request, usuario.email, "cargar_imagen", "papel_trabajo", papel.id, str(registro.id))
    db.commit()
    return registro


@router.get("/api/papeles/imagenes/{imagen_id}", summary="Descargar una imagen de un papel de trabajo",
            response_class=FileResponse)
def ver_imagen(imagen_id: int, db: Session = Depends(get_db),
               usuario: Usuario = Depends(require_permiso("auditorias.ver"))):
    imagen = db.get(ImagenPapel, imagen_id)
    if imagen is None:
        raise HTTPException(status_code=404, detail="Imagen no encontrada")
    verificar_acceso(usuario, imagen.papel.auditoria)
    ruta = ruta_imagen(imagen)
    if not ruta.is_file():
        raise HTTPException(status_code=404, detail="Imagen no encontrada")
    tipo = "image/png" if ruta.suffix == ".png" else "image/jpeg"
    return FileResponse(ruta, media_type=tipo, headers={"Cache-Control": "private, max-age=3600"})


# ---------- cierre ----------
@router.post("/api/papeles/{papel_id}/cerrar", response_model=PapelOut, summary="Cerrar el papel de trabajo")
def cerrar(papel_id: int, request: Request, db: Session = Depends(get_db),
           usuario: Usuario = Depends(require_permiso("papeles.cerrar"))):
    papel = _papel(db, papel_id, usuario, editar=True)
    _abierto(papel)
    faltan = pendientes_cierre(papel)
    if faltan:
        raise HTTPException(status_code=422, detail="Para cerrar el papel de trabajo falta: " + ", ".join(faltan))
    papel.estado = "cerrado"
    papel.cerrado_por_id = usuario.id
    papel.cerrado_en = datetime.now(timezone.utc)
    papel.version += 1
    registrar(db, request, usuario.email, "cerrar", "papel_trabajo", papel.id, papel.referencia)
    db.commit()
    db.refresh(papel)
    return salida(papel, usuario)


@router.post("/api/papeles/{papel_id}/reabrir", response_model=PapelOut, summary="Reabrir un papel de trabajo cerrado")
def reabrir(papel_id: int, datos: ReabrirIn, request: Request, db: Session = Depends(get_db),
            usuario: Usuario = Depends(require_permiso("papeles.reabrir"))):
    papel = _papel(db, papel_id, usuario, editar=True)
    if papel.estado != "cerrado":
        raise HTTPException(status_code=409, detail="El papel de trabajo no está cerrado")
    if papel.auditoria.estado == "aprobada":
        raise HTTPException(status_code=409, detail="La auditoría ya fue aprobada")
    papel.estado = "abierto"
    papel.cerrado_por_id = None
    papel.cerrado_en = None
    papel.version += 1
    registrar(db, request, usuario.email, "reabrir", "papel_trabajo", papel.id, datos.motivo)
    db.commit()
    db.refresh(papel)
    return salida(papel, usuario)


# ---------- documento ----------
@router.get("/api/papeles/{papel_id}/documento.docx", tags=["Documentos"], response_class=Response,
            summary="Generar el papel de trabajo en Word (formato AP.PT)",
            responses={200: {"content": {DOCX: {}}}})
def documento(papel_id: int, request: Request, db: Session = Depends(get_db),
              usuario: Usuario = Depends(require_permiso("informe.descargar"))):
    papel = _papel(db, papel_id, usuario)
    contenido = generar_papel(papel, fecha_auditoria(papel.auditoria), {i.id: ruta_imagen(i) for i in papel.imagenes})
    registrar(db, request, usuario.email, "descargar_papel", "papel_trabajo", papel.id)
    db.commit()
    nombre = f"{papel.referencia}_{papel.auditoria.codigo}.docx".replace(" ", "_")
    return Response(content=contenido, media_type=DOCX,
                    headers={"Content-Disposition": f'attachment; filename="{nombre}"'})
