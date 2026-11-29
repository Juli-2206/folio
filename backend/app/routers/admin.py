"""Administración: perfiles, roles (con permisos) y usuarios."""
import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AccesoAuditoria, Auditoria, Perfil, Rol, Usuario, UsuarioPerfil
from ..permisos import CATALOGO, CRITICOS
from ..schemas import (
    AuditoriaCorta, PerfilAdminOut, PerfilCorto, PerfilIn, PerfilOut, PermisoOut, RestablecerPassword, RolAdminOut, RolIn,
    RolOut, UsuarioActualizar, UsuarioCrear, UsuarioOut,
)
from ..security import get_current_user, hash_password, registrar, require_permiso

router = APIRouter(prefix="/api/admin")


def _quedan_administradores(db: Session) -> bool:
    """Debe existir al menos un usuario activo con todos los permisos críticos."""
    for usuario in db.scalars(select(Usuario).where(Usuario.activo.is_(True))):
        if all(usuario.tiene(p) for p in CRITICOS):
            return True
    return False


# =====================================================================
# Perfiles
# =====================================================================
@router.get("/perfiles/activos", response_model=list[PerfilCorto], tags=["Perfiles"],
            summary="Perfiles activos (para listas desplegables)")
def perfiles_activos(db: Session = Depends(get_db), _: Usuario = Depends(get_current_user)):
    return db.scalars(select(Perfil).where(Perfil.activo.is_(True)).order_by(Perfil.nombre)).all()


@router.get("/perfiles/{perfil_id}/auditorias", response_model=list[AuditoriaCorta], tags=["Perfiles"],
            summary="Auditorías de un perfil (para asignar accesos por auditoría)")
def auditorias_del_perfil(perfil_id: int, db: Session = Depends(get_db),
                          _: Usuario = Depends(require_permiso("usuarios.administrar"))):
    return db.scalars(select(Auditoria).where(Auditoria.perfil_id == perfil_id).order_by(Auditoria.codigo)).all()


@router.get("/perfiles", response_model=list[PerfilAdminOut], tags=["Perfiles"], summary="Listar perfiles")
def listar_perfiles(db: Session = Depends(get_db), _: Usuario = Depends(require_permiso("perfiles.administrar"))):
    salida = []
    for perfil in db.scalars(select(Perfil).order_by(Perfil.nombre)):
        item = PerfilAdminOut.model_validate(perfil)
        item.usuarios = db.scalar(select(func.count()).select_from(UsuarioPerfil).where(UsuarioPerfil.perfil_id == perfil.id))
        item.auditorias = db.scalar(select(func.count()).select_from(Auditoria).where(Auditoria.perfil_id == perfil.id))
        salida.append(item)
    return salida


@router.post("/perfiles", response_model=PerfilOut, status_code=201, tags=["Perfiles"], summary="Crear perfil")
def crear_perfil(datos: PerfilIn, request: Request, db: Session = Depends(get_db),
                 usuario: Usuario = Depends(require_permiso("perfiles.administrar"))):
    if db.scalar(select(Perfil).where(Perfil.nombre == datos.nombre)):
        raise HTTPException(status_code=409, detail="Ya existe un perfil con ese nombre")
    perfil = Perfil(**datos.model_dump())
    db.add(perfil)
    db.flush()
    registrar(db, request, usuario.email, "crear", "perfil", perfil.id, datos.nombre)
    db.commit()
    return perfil


@router.put("/perfiles/{perfil_id}", response_model=PerfilOut, tags=["Perfiles"], summary="Editar perfil")
def editar_perfil(perfil_id: int, datos: PerfilIn, request: Request, db: Session = Depends(get_db),
                  usuario: Usuario = Depends(require_permiso("perfiles.administrar"))):
    perfil = db.get(Perfil, perfil_id) or _no_existe("Perfil")
    otro = db.scalar(select(Perfil).where(Perfil.nombre == datos.nombre, Perfil.id != perfil_id))
    if otro:
        raise HTTPException(status_code=409, detail="Ya existe un perfil con ese nombre")
    for campo, valor in datos.model_dump().items():
        setattr(perfil, campo, valor)
    registrar(db, request, usuario.email, "editar", "perfil", perfil.id, datos.nombre)
    db.commit()
    return perfil


@router.delete("/perfiles/{perfil_id}", status_code=204, tags=["Perfiles"],
               summary="Eliminar perfil (solo si no tiene auditorías ni usuarios)")
def eliminar_perfil(perfil_id: int, request: Request, db: Session = Depends(get_db),
                    usuario: Usuario = Depends(require_permiso("perfiles.administrar"))):
    perfil = db.get(Perfil, perfil_id) or _no_existe("Perfil")
    if db.scalar(select(func.count()).select_from(Auditoria).where(Auditoria.perfil_id == perfil_id)):
        raise HTTPException(status_code=409, detail="El perfil tiene auditorías; desactívelo en lugar de eliminarlo")
    if db.scalar(select(func.count()).select_from(UsuarioPerfil).where(UsuarioPerfil.perfil_id == perfil_id)):
        raise HTTPException(status_code=409, detail="El perfil tiene usuarios asignados")
    registrar(db, request, usuario.email, "eliminar", "perfil", perfil.id, perfil.nombre)
    db.delete(perfil)
    db.commit()


# =====================================================================
# Roles y permisos
# =====================================================================
@router.get("/permisos", response_model=list[PermisoOut], tags=["Roles"], summary="Catálogo de permisos")
def catalogo(_: Usuario = Depends(require_permiso("roles.administrar"))):
    return [PermisoOut(codigo=c, **datos) for c, datos in CATALOGO.items()]


@router.get("/roles", response_model=list[RolAdminOut], tags=["Roles"], summary="Listar roles")
def listar_roles(db: Session = Depends(get_db),
                 _: Usuario = Depends(require_permiso("roles.administrar", "usuarios.administrar"))):
    salida = []
    for rol in db.scalars(select(Rol).order_by(Rol.nombre)):
        salida.append(RolAdminOut(id=rol.id, nombre=rol.nombre, descripcion=rol.descripcion,
                                  permisos=rol.permisos or [], usuarios=len(rol.usuarios)))
    return salida


@router.post("/roles", response_model=RolOut, status_code=201, tags=["Roles"], summary="Crear rol")
def crear_rol(datos: RolIn, request: Request, db: Session = Depends(get_db),
              usuario: Usuario = Depends(require_permiso("roles.administrar"))):
    if db.scalar(select(Rol).where(Rol.nombre == datos.nombre)):
        raise HTTPException(status_code=409, detail="Ya existe un rol con ese nombre")
    rol = Rol(**datos.model_dump())
    db.add(rol)
    db.flush()
    registrar(db, request, usuario.email, "crear", "rol", rol.id, f"{datos.nombre}: {', '.join(datos.permisos)}")
    db.commit()
    return rol


@router.put("/roles/{rol_id}", response_model=RolOut, tags=["Roles"], summary="Editar rol y sus permisos")
def editar_rol(rol_id: int, datos: RolIn, request: Request, db: Session = Depends(get_db),
               usuario: Usuario = Depends(require_permiso("roles.administrar"))):
    rol = db.get(Rol, rol_id) or _no_existe("Rol")
    if db.scalar(select(Rol).where(Rol.nombre == datos.nombre, Rol.id != rol_id)):
        raise HTTPException(status_code=409, detail="Ya existe un rol con ese nombre")
    antes = set(rol.permisos or [])
    rol.nombre, rol.descripcion, rol.permisos = datos.nombre, datos.descripcion, datos.permisos
    db.flush()
    if not _quedan_administradores(db):
        db.rollback()
        raise HTTPException(status_code=409, detail="Con este cambio nadie podría administrar usuarios y roles")
    agregados, quitados = set(datos.permisos) - antes, antes - set(datos.permisos)
    registrar(db, request, usuario.email, "editar", "rol", rol.id,
              f"+{sorted(agregados)} -{sorted(quitados)}")
    db.commit()
    return rol


@router.delete("/roles/{rol_id}", status_code=204, tags=["Roles"], summary="Eliminar rol (solo si no tiene usuarios)")
def eliminar_rol(rol_id: int, request: Request, db: Session = Depends(get_db),
                 usuario: Usuario = Depends(require_permiso("roles.administrar"))):
    rol = db.get(Rol, rol_id) or _no_existe("Rol")
    if rol.usuarios:
        raise HTTPException(status_code=409, detail="El rol tiene usuarios asignados")
    registrar(db, request, usuario.email, "eliminar", "rol", rol.id, rol.nombre)
    db.delete(rol)
    db.commit()


# =====================================================================
# Usuarios
# =====================================================================
def _aplicar(db: Session, usuario: Usuario, datos: UsuarioCrear | UsuarioActualizar) -> None:
    if db.get(Rol, datos.rol_id) is None:
        raise HTTPException(status_code=422, detail="El rol indicado no existe")

    # Perfiles con su nivel por defecto
    ids_perfil = [a.perfil_id for a in datos.perfiles]
    if len(ids_perfil) != len(set(ids_perfil)):
        raise HTTPException(status_code=422, detail="Un perfil aparece repetido")
    existentes = set(db.scalars(select(Perfil.id).where(Perfil.id.in_(ids_perfil)))) if ids_perfil else set()
    if existentes != set(ids_perfil):
        raise HTTPException(status_code=422, detail="Alguno de los perfiles indicados no existe")

    # Excepciones por auditoría: solo para auditorías de los perfiles asignados
    ids_auditoria = [a.auditoria_id for a in datos.accesos]
    if len(ids_auditoria) != len(set(ids_auditoria)):
        raise HTTPException(status_code=422, detail="Una auditoría aparece repetida")
    auditorias = {a.id: a for a in db.scalars(select(Auditoria).where(Auditoria.id.in_(ids_auditoria)))} if ids_auditoria else {}
    for acceso in datos.accesos:
        auditoria = auditorias.get(acceso.auditoria_id)
        if auditoria is None or auditoria.perfil_id not in existentes:
            raise HTTPException(status_code=422,
                                detail=f"La auditoría {acceso.auditoria_id} no pertenece a los perfiles asignados")

    usuario.nombre, usuario.cargo, usuario.telefono = datos.nombre, datos.cargo, datos.telefono
    usuario.email = datos.email.lower()
    usuario.rol_id = datos.rol_id
    # Se borran primero las asignaciones anteriores para no chocar con las claves únicas
    usuario.asignaciones.clear()
    usuario.accesos.clear()
    if usuario.id is not None:
        db.flush()
    usuario.asignaciones = [UsuarioPerfil(perfil_id=a.perfil_id, nivel=a.nivel) for a in datos.perfiles]
    niveles_perfil = {a.perfil_id: a.nivel for a in datos.perfiles}
    # Solo se guardan las excepciones que difieren del nivel del perfil
    usuario.accesos = [
        AccesoAuditoria(auditoria_id=a.auditoria_id, nivel=a.nivel)
        for a in datos.accesos
        if a.nivel != niveles_perfil[auditorias[a.auditoria_id].perfil_id]
    ]
    if datos.activo and not usuario.activo:
        usuario.intentos_fallidos = 0  # reactivar = desbloquear
    usuario.activo = datos.activo


def _resumen_accesos(datos: UsuarioCrear | UsuarioActualizar) -> str:
    perfiles = ", ".join(f"{a.perfil_id}:{a.nivel}" for a in datos.perfiles)
    accesos = ", ".join(f"{a.auditoria_id}:{a.nivel}" for a in datos.accesos)
    return f"perfiles=[{perfiles}] auditorias=[{accesos}]"


@router.get("/usuarios", response_model=list[UsuarioOut], tags=["Usuarios"], summary="Listar usuarios")
def listar_usuarios(db: Session = Depends(get_db), _: Usuario = Depends(require_permiso("usuarios.administrar"))):
    return db.scalars(select(Usuario).order_by(Usuario.nombre)).all()


@router.get("/usuarios/exportar", tags=["Usuarios"], summary="Exportar usuarios, roles y permisos (CSV)",
            response_class=Response, responses={200: {"content": {"text/csv": {}}}})
def exportar(request: Request, db: Session = Depends(get_db),
             usuario: Usuario = Depends(require_permiso("usuarios.administrar"))):
    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=";")
    escritor.writerow(["Nombre", "Cargo", "Correo", "Rol", "Perfiles (nivel)", "Excepciones por auditoría",
                       "Activo", "Permisos del rol"])
    for u in db.scalars(select(Usuario).order_by(Usuario.nombre)):
        perfiles = ", ".join(f"{a.perfil.nombre} ({a.nivel})" for a in u.asignaciones)
        excepciones = ", ".join(
            f"{(db.get(Auditoria, x.auditoria_id) or Auditoria(codigo='?')).codigo} ({x.nivel})" for x in u.accesos)
        escritor.writerow([u.nombre, u.cargo, u.email, u.rol.nombre, perfiles, excepciones,
                           "Sí" if u.activo else "No", ", ".join(u.rol.permisos or [])])
    registrar(db, request, usuario.email, "exportar", "usuario")
    db.commit()
    return Response(content="﻿" + salida.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="usuarios_roles_permisos.csv"'})


@router.post("/usuarios", response_model=UsuarioOut, status_code=201, tags=["Usuarios"], summary="Crear usuario")
def crear_usuario(datos: UsuarioCrear, request: Request, db: Session = Depends(get_db),
                  admin: Usuario = Depends(require_permiso("usuarios.administrar"))):
    if db.scalar(select(Usuario).where(Usuario.email == datos.email.lower())):
        raise HTTPException(status_code=409, detail="Ya existe un usuario con ese correo")
    usuario = Usuario(password_hash=hash_password(datos.password_inicial), debe_cambiar_password=True)
    _aplicar(db, usuario, datos)
    db.add(usuario)
    db.flush()
    registrar(db, request, admin.email, "crear", "usuario", usuario.id,
              f"{usuario.email} rol={usuario.rol_id} {_resumen_accesos(datos)}")
    db.commit()
    db.refresh(usuario)
    return usuario


@router.put("/usuarios/{usuario_id}", response_model=UsuarioOut, tags=["Usuarios"],
            summary="Editar datos, rol, perfiles o estado de un usuario")
def editar_usuario(usuario_id: int, datos: UsuarioActualizar, request: Request, db: Session = Depends(get_db),
                   admin: Usuario = Depends(require_permiso("usuarios.administrar"))):
    usuario = db.get(Usuario, usuario_id) or _no_existe("Usuario")
    if db.scalar(select(Usuario).where(Usuario.email == datos.email.lower(), Usuario.id != usuario_id)):
        raise HTTPException(status_code=409, detail="Ya existe un usuario con ese correo")
    antes = (f"rol={usuario.rol_id} perfiles={[(a.perfil_id, a.nivel) for a in usuario.asignaciones]} "
             f"excepciones={[(x.auditoria_id, x.nivel) for x in usuario.accesos]} activo={usuario.activo}")
    _aplicar(db, usuario, datos)
    db.flush()
    if not _quedan_administradores(db):
        db.rollback()
        raise HTTPException(status_code=409, detail="Con este cambio nadie podría administrar usuarios y roles")
    despues = f"rol={usuario.rol_id} {_resumen_accesos(datos)} activo={usuario.activo}"
    registrar(db, request, admin.email, "editar", "usuario", usuario.id, f"{antes} -> {despues}")
    db.commit()
    db.refresh(usuario)
    return usuario


@router.post("/usuarios/{usuario_id}/restablecer-password", status_code=204, tags=["Usuarios"],
             summary="Asignar una contraseña temporal (el usuario deberá cambiarla)")
def restablecer(usuario_id: int, datos: RestablecerPassword, request: Request, db: Session = Depends(get_db),
                admin: Usuario = Depends(require_permiso("usuarios.administrar"))):
    usuario = db.get(Usuario, usuario_id) or _no_existe("Usuario")
    usuario.password_hash = hash_password(datos.nueva)
    usuario.debe_cambiar_password = True
    usuario.intentos_fallidos = 0
    registrar(db, request, admin.email, "restablecer_password", "usuario", usuario.id)
    db.commit()


def _no_existe(entidad: str):
    raise HTTPException(status_code=404, detail=f"{entidad} no encontrado")
