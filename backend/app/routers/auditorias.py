"""Recursos REST de Folio: auditorías, alcances, hallazgos, comentarios y flujo de aprobación."""
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..fechas import dias_habiles, sumar_habiles
from ..models import (
    FASES, Alcance, AmpliacionFase, Auditoria, Comentario, FaseAuditoria, Hallazgo, MacrotemaAlcance, MiembroEquipo,
    Perfil, PlanAccion, Usuario,
)
from ..permisos import CARGOS, CARGOS_APRUEBAN, aspectos_generales, cargo_texto
from ..schemas import (
    AmpliacionIn, CandidatoOut, EquipoIn, FaseOut, MacrotemaFijoOut, MacrotemaIn, MacrotemaOut, MiembroIn, MiembroOut, MoverIn,
    AprobacionAuditadosIn, AuditoriaIn, AuditoriaOut, AuditoriaResumen, ComentarioIn,
    ComentarioOut, HallazgoIn, HallazgoOut, HallazgoUpdate,
)
from ..informe import generar_informe
from ..security import nivel_acceso, perfiles_permitidos, registrar, require_permiso, verificar_acceso

router = APIRouter(prefix="/api/auditorias")



# ---------- utilidades ----------
def _auditoria(db: Session, auditoria_id: int, usuario: Usuario, editar: bool = False) -> Auditoria:
    auditoria = db.get(Auditoria, auditoria_id)
    if auditoria is None:
        raise HTTPException(status_code=404, detail="Auditoría no encontrada")
    verificar_acceso(usuario, auditoria, editar)  # perfil + nivel (editar / ver) del usuario
    return auditoria


def hallazgos_editables(auditoria: Auditoria) -> None:
    """Los hallazgos se pueden editar hasta que los auditados aprueban la versión final del informe."""
    if auditoria.aprobacion_auditados is not None:
        raise HTTPException(status_code=409, detail="Los auditados ya aprobaron el informe final; "
                                                    "los hallazgos no se pueden modificar")


def _editable(auditoria: Auditoria) -> None:
    if auditoria.estado != "borrador":
        raise HTTPException(status_code=409, detail="La auditoría no está en borrador; no se puede modificar")


def _hallazgo(db: Session, hallazgo_id: int, usuario: Usuario, editar: bool = True) -> Hallazgo:
    hallazgo = db.get(Hallazgo, hallazgo_id)
    if hallazgo is None:
        raise HTTPException(status_code=404, detail="Hallazgo no encontrado")
    verificar_acceso(usuario, hallazgo.alcance.auditoria, editar)
    return hallazgo


def _fases(auditoria: Auditoria, planes: list[PlanAccion]) -> list[FaseOut]:
    hoy = date.today()
    salida = []
    for fase in auditoria.fases:
        item = FaseOut.model_validate(fase)
        if fase.inicio and fase.fin:
            item.dias_habiles = dias_habiles(fase.inicio, fase.fin)
            item.estado = "pendiente" if hoy < fase.inicio else "completada" if hoy > fase.fin else "en_curso"
        else:  # seguimiento: depende de los planes de acción y de la aprobación del informe
            pendientes = [p for p in planes if p.fecha_compromiso >= hoy]
            item.estado = ("en_curso" if auditoria.estado == "aprobada" and pendientes
                           else "completada" if auditoria.estado == "aprobada" else "pendiente")
        salida.append(item)
    return salida


def _equipo(auditoria: Auditoria) -> list[MiembroOut]:
    salida = []
    for miembro in auditoria.equipo:
        item = MiembroOut.model_validate(miembro)
        item.cargo_texto = cargo_texto(miembro.cargo, auditoria.perfil.nombre)
        salida.append(item)
    return salida


def _detalle(auditoria: Auditoria, usuario: Usuario) -> AuditoriaOut:
    salida = AuditoriaOut.model_validate(auditoria)
    salida.acceso = nivel_acceso(usuario, auditoria) or "ver"
    planes = [p for a in auditoria.alcances for h in a.hallazgos for p in h.planes]
    salida.fases = _fases(auditoria, planes)
    salida.equipo = _equipo(auditoria)
    salida.aspectos_generales = MacrotemaFijoOut(**aspectos_generales(auditoria.nombre))
    salida.planes_total = len(planes)
    futuros = sorted(p.fecha_compromiso for p in planes if p.fecha_compromiso >= date.today())
    salida.proximo_vencimiento = futuros[0] if futuros else None
    hallazgos = [h for a in auditoria.alcances for h in a.hallazgos]
    salida.conteo_por_nivel = {n: sum(1 for h in hallazgos if h.nivel_riesgo == n) for n in ("alto", "medio", "bajo")}
    salida.comentarios_abiertos = sum(1 for h in hallazgos for c in h.comentarios if not c.resuelto)
    salida.hallazgos_editables = auditoria.aprobacion_auditados is None
    return salida


# ---------- auditorías ----------
@router.get("", response_model=list[AuditoriaResumen], summary="Listar auditorías de los perfiles del usuario", tags=["Auditorías"])
def listar(perfil_id: int | None = None, db: Session = Depends(get_db),
           usuario: Usuario = Depends(require_permiso("auditorias.ver"))):
    consulta = select(Auditoria).order_by(Auditoria.creado_en.desc())
    permitidos = perfiles_permitidos(usuario)
    if permitidos is not None:
        consulta = consulta.where(Auditoria.perfil_id.in_(permitidos))
    if perfil_id is not None:
        consulta = consulta.where(Auditoria.perfil_id == perfil_id)
    salida = []
    for auditoria in db.scalars(consulta):
        nivel = nivel_acceso(usuario, auditoria)
        if nivel:  # excluye las auditorías marcadas "sin acceso"
            item = AuditoriaResumen.model_validate(auditoria)
            item.acceso = nivel
            salida.append(item)
    return salida


@router.post("", response_model=AuditoriaOut, status_code=201, summary="Crear auditoría", tags=["Auditorías"])
def crear(datos: AuditoriaIn, request: Request, db: Session = Depends(get_db),
          usuario: Usuario = Depends(require_permiso("auditorias.crear"))):
    perfil = db.get(Perfil, datos.perfil_id)
    if perfil is None or not perfil.activo:
        raise HTTPException(status_code=422, detail="El perfil indicado no existe o está inactivo")
    permitidos = perfiles_permitidos(usuario)
    asignacion = next((a for a in usuario.asignaciones if a.perfil_id == perfil.id), None)
    if permitidos is not None and (asignacion is None or asignacion.nivel != "editar"):
        raise HTTPException(status_code=403, detail="No tiene permiso de edición en ese perfil")
    if db.scalar(select(Auditoria).where(Auditoria.codigo == datos.codigo)):
        raise HTTPException(status_code=409, detail="Ya existe una auditoría con ese código")
    auditoria = Auditoria(**datos.model_dump(exclude={"fases", "equipo"}), creado_por=usuario.id)
    fases = {f.tipo: f for f in datos.fases}
    auditoria.fases = [
        FaseAuditoria(tipo=tipo, orden=orden, inicio=fases[tipo].inicio if tipo in fases else None,
                      fin=fases[tipo].fin if tipo in fases else None)
        for tipo, (orden, _) in FASES.items()
    ]
    auditoria.equipo = _validar_equipo(db, datos.equipo, perfil, agregar_aprobador=True)
    db.add(auditoria)
    db.flush()
    registrar(db, request, usuario.email, "crear", "auditoria", auditoria.id, datos.codigo)
    db.commit()
    db.refresh(auditoria)
    return _detalle(auditoria, usuario)


@router.get("/{auditoria_id}", response_model=AuditoriaOut, summary="Detalle de una auditoría", tags=["Auditorías"])
def detalle(auditoria_id: int, db: Session = Depends(get_db),
            usuario: Usuario = Depends(require_permiso("auditorias.ver"))):
    return _detalle(_auditoria(db, auditoria_id, usuario), usuario)


# ---------- hallazgos (se registran sobre un papel de trabajo) ----------
@router.post("/alcances/{alcance_id}/hallazgos", response_model=HallazgoOut, status_code=201,
             tags=["Hallazgos"], summary="Registrar hallazgo con sus planes de acción")
def crear_hallazgo(alcance_id: int, datos: HallazgoIn, request: Request, db: Session = Depends(get_db),
                   usuario: Usuario = Depends(require_permiso("auditorias.editar"))):
    alcance = db.get(Alcance, alcance_id)
    if alcance is None:
        raise HTTPException(status_code=404, detail="Alcance no encontrado")
    verificar_acceso(usuario, alcance.auditoria, editar=True)
    hallazgos_editables(alcance.auditoria)
    if alcance.estado == "cerrado":
        raise HTTPException(status_code=409, detail="El papel de trabajo está cerrado; los hallazgos nacen "
                                                    "mientras el papel está abierto")
    hallazgo = Hallazgo(alcance_id=alcance.id, **datos.model_dump(exclude={"planes"}))
    hallazgo.planes = [PlanAccion(**p.model_dump()) for p in datos.planes]
    db.add(hallazgo)
    db.flush()
    registrar(db, request, usuario.email, "crear", "hallazgo", hallazgo.id, datos.titulo)
    db.commit()
    db.refresh(hallazgo)
    return hallazgo


@router.put("/hallazgos/{hallazgo_id}", response_model=HallazgoOut, tags=["Hallazgos"],
            summary="Corregir un hallazgo (atiende comentarios de revisión)")
def actualizar_hallazgo(hallazgo_id: int, datos: HallazgoUpdate, request: Request, db: Session = Depends(get_db),
                        usuario: Usuario = Depends(require_permiso("auditorias.editar"))):
    hallazgo = _hallazgo(db, hallazgo_id, usuario)
    hallazgos_editables(hallazgo.alcance.auditoria)
    cambios = []
    for campo, valor in datos.model_dump(exclude={"planes"}).items():
        if getattr(hallazgo, campo) != valor:
            cambios.append(campo)
            setattr(hallazgo, campo, valor)
    nuevos = [p.model_dump() for p in datos.planes]
    actuales = [{"accion": p.accion, "responsable": p.responsable, "fecha_compromiso": p.fecha_compromiso}
                for p in hallazgo.planes]
    if nuevos != actuales:
        cambios.append("planes")
        hallazgo.planes.clear()
        db.flush()
        hallazgo.planes = [PlanAccion(**p) for p in nuevos]
    registrar(db, request, usuario.email, "editar", "hallazgo", hallazgo.id, "campos: " + ", ".join(cambios))
    db.commit()
    db.refresh(hallazgo)
    return hallazgo


@router.delete("/hallazgos/{hallazgo_id}", status_code=204, tags=["Hallazgos"], summary="Eliminar un hallazgo")
def eliminar_hallazgo(hallazgo_id: int, request: Request, db: Session = Depends(get_db),
                      usuario: Usuario = Depends(require_permiso("auditorias.editar"))):
    hallazgo = _hallazgo(db, hallazgo_id, usuario)
    hallazgos_editables(hallazgo.alcance.auditoria)
    registrar(db, request, usuario.email, "eliminar", "hallazgo", hallazgo.id, hallazgo.titulo)
    db.delete(hallazgo)
    db.commit()
    return Response(status_code=204)


# ---------- revisión ----------
@router.post("/hallazgos/{hallazgo_id}/comentarios", response_model=ComentarioOut, status_code=201,
             tags=["Revisión"], summary="Comentar un campo de un hallazgo")
def comentar(hallazgo_id: int, datos: ComentarioIn, request: Request, db: Session = Depends(get_db),
             usuario: Usuario = Depends(require_permiso("revision.comentar"))):
    hallazgo = _hallazgo(db, hallazgo_id, usuario)
    if hallazgo.alcance.auditoria.estado == "aprobada":
        raise HTTPException(status_code=409, detail="La auditoría ya fue aprobada")
    comentario = Comentario(hallazgo_id=hallazgo.id, autor_id=usuario.id, **datos.model_dump())
    db.add(comentario)
    db.flush()
    registrar(db, request, usuario.email, "comentar", "hallazgo", hallazgo.id, datos.campo)
    db.commit()
    db.refresh(comentario)
    return comentario


@router.patch("/comentarios/{comentario_id}/resolver", response_model=ComentarioOut, tags=["Revisión"],
              summary="Marcar un comentario como resuelto")
def resolver(comentario_id: int, request: Request, db: Session = Depends(get_db),
             usuario: Usuario = Depends(require_permiso("revision.resolver"))):
    comentario = db.get(Comentario, comentario_id)
    if comentario is None:
        raise HTTPException(status_code=404, detail="Comentario no encontrado")
    verificar_acceso(usuario, comentario.hallazgo.alcance.auditoria, editar=True)
    comentario.resuelto = True
    registrar(db, request, usuario.email, "resolver_comentario", "comentario", comentario.id)
    db.commit()
    db.refresh(comentario)
    return comentario


# ---------- flujo de aprobación ----------
@router.post("/{auditoria_id}/enviar-revision", response_model=AuditoriaOut, tags=["Flujo de aprobación"],
             summary="Enviar a revisión del auditor senior")
def enviar_revision(auditoria_id: int, request: Request, db: Session = Depends(get_db),
                    usuario: Usuario = Depends(require_permiso("auditorias.enviar_revision"))):
    auditoria = _auditoria(db, auditoria_id, usuario, editar=True)
    _editable(auditoria)
    if not any(a.hallazgos for a in auditoria.alcances):
        raise HTTPException(status_code=422, detail="La auditoría no tiene hallazgos registrados")
    auditoria.estado = "en_revision"
    registrar(db, request, usuario.email, "enviar_revision", "auditoria", auditoria.id)
    db.commit()
    return _detalle(auditoria, usuario)


@router.post("/{auditoria_id}/devolver", response_model=AuditoriaOut, tags=["Flujo de aprobación"],
             summary="Devolver al auditor para correcciones (nueva ronda)")
def devolver(auditoria_id: int, request: Request, db: Session = Depends(get_db),
             usuario: Usuario = Depends(require_permiso("revision.devolver"))):
    auditoria = _auditoria(db, auditoria_id, usuario, editar=True)
    if auditoria.estado != "en_revision":
        raise HTTPException(status_code=409, detail="Solo se puede devolver una auditoría en revisión")
    auditoria.estado = "borrador"
    registrar(db, request, usuario.email, "devolver", "auditoria", auditoria.id)
    db.commit()
    return _detalle(auditoria, usuario)


@router.post("/{auditoria_id}/aprobar", response_model=AuditoriaOut, tags=["Flujo de aprobación"],
             summary="Aprobación final (permiso auditorias.aprobar)")
def aprobar(auditoria_id: int, request: Request, db: Session = Depends(get_db),
            usuario: Usuario = Depends(require_permiso("auditorias.aprobar"))):
    auditoria = _auditoria(db, auditoria_id, usuario, editar=True)
    if auditoria.estado != "en_revision":
        raise HTTPException(status_code=409, detail="Solo se puede aprobar una auditoría en revisión")
    abiertos = _detalle(auditoria, usuario).comentarios_abiertos
    if abiertos:
        raise HTTPException(status_code=409, detail=f"Hay {abiertos} comentarios de revisión sin resolver")
    auditoria.estado = "aprobada"
    registrar(db, request, usuario.email, "aprobar", "auditoria", auditoria.id)
    db.commit()
    return _detalle(auditoria, usuario)


@router.post("/{auditoria_id}/aprobacion-auditados", response_model=AuditoriaOut, tags=["Flujo de aprobación"],
             summary="Registrar la fecha en que los auditados aprobaron el informe final (bloquea los hallazgos)")
def aprobacion_auditados(auditoria_id: int, datos: AprobacionAuditadosIn, request: Request,
                         db: Session = Depends(get_db),
                         usuario: Usuario = Depends(require_permiso("informe.aprobacion_auditados"))):
    auditoria = _auditoria(db, auditoria_id, usuario, editar=True)
    if auditoria.estado != "aprobada":
        raise HTTPException(status_code=409, detail="Primero se debe aprobar internamente la versión final del informe")
    if auditoria.aprobacion_auditados is not None:
        raise HTTPException(status_code=409, detail="La aprobación de los auditados ya está registrada")
    if datos.fecha > date.today():
        raise HTTPException(status_code=422, detail="La fecha de aprobación no puede ser futura")
    fases = [f.inicio for f in auditoria.fases if f.inicio]
    if fases and datos.fecha < min(fases):
        raise HTTPException(status_code=422, detail="La fecha de aprobación es anterior al inicio de la auditoría")
    auditoria.aprobacion_auditados = datos.fecha
    auditoria.aprobacion_registrada_por = usuario.id
    registrar(db, request, usuario.email, "aprobacion_auditados", "auditoria", auditoria.id, datos.fecha.isoformat())
    db.commit()
    return _detalle(auditoria, usuario)


# ---------- equipo auditor ----------
def _puede_integrar(usuario: Usuario, perfil_id: int) -> bool:
    """Puede integrar el equipo quien ve todos los perfiles o tiene el perfil con nivel editar."""
    if usuario.ve_todos_los_perfiles:
        return True
    return any(a.perfil_id == perfil_id and a.nivel == "editar" for a in usuario.asignaciones)


def _validar_equipo(db: Session, miembros: list[MiembroIn], perfil: Perfil,
                    agregar_aprobador: bool = False) -> list[MiembroEquipo]:
    usuarios = {u.id: u for u in db.scalars(select(Usuario).where(Usuario.id.in_([m.usuario_id for m in miembros])))}
    for m in miembros:
        u = usuarios.get(m.usuario_id)
        if u is None or not u.activo or not _puede_integrar(u, perfil.id):
            raise HTTPException(status_code=422,
                                detail=f"El usuario {m.usuario_id} no existe, está inactivo o no tiene el perfil {perfil.nombre}")
    equipo = [MiembroEquipo(usuario_id=m.usuario_id, cargo=m.cargo) for m in miembros]
    # Al crear la auditoría, si nadie aprueba se agrega el Auditor General. Al editar el
    # equipo se respeta exactamente lo que el usuario dejó.
    if agregar_aprobador and not any(m.cargo in CARGOS_APRUEBAN for m in miembros):
        for u in db.scalars(select(Usuario).where(Usuario.activo.is_(True)).order_by(Usuario.id)):
            if u.tiene("auditorias.aprobar") and u.id not in usuarios:
                cargo = u.cargo if u.cargo in CARGOS_APRUEBAN else "Auditor General"
                equipo.append(MiembroEquipo(usuario_id=u.id, cargo=cargo))
                break
    return equipo


@router.get("/equipo/candidatos", response_model=list[CandidatoOut], tags=["Equipo auditor"],
            summary="Usuarios que pueden integrar el equipo de una auditoría del perfil")
def candidatos(perfil_id: int, db: Session = Depends(get_db),
               _: Usuario = Depends(require_permiso("auditorias.crear", "auditorias.editar"))):
    activos = db.scalars(select(Usuario).where(Usuario.activo.is_(True)).order_by(Usuario.nombre))
    return [u for u in activos if _puede_integrar(u, perfil_id)]


@router.put("/{auditoria_id}/equipo", response_model=AuditoriaOut, tags=["Equipo auditor"],
            summary="Reemplazar el equipo auditor")
def editar_equipo(auditoria_id: int, datos: EquipoIn, request: Request, db: Session = Depends(get_db),
                  usuario: Usuario = Depends(require_permiso("auditorias.editar", "fases.ampliar"))):
    auditoria = _auditoria(db, auditoria_id, usuario, editar=True)
    if auditoria.estado == "aprobada":
        raise HTTPException(status_code=409, detail="La auditoría ya fue aprobada")
    ids = [m.usuario_id for m in datos.miembros]
    if len(ids) != len(set(ids)):
        raise HTTPException(status_code=422, detail="Un integrante aparece repetido en el equipo")
    nuevo = _validar_equipo(db, datos.miembros, auditoria.perfil)
    auditoria.equipo.clear()
    db.flush()
    auditoria.equipo = nuevo
    registrar(db, request, usuario.email, "editar_equipo", "auditoria", auditoria.id,
              ", ".join(f"{m.usuario_id}:{m.cargo}" for m in nuevo))
    db.commit()
    db.refresh(auditoria)
    return _detalle(auditoria, usuario)


# ---------- alcance de la auditoría (macrotemas) ----------
def _macrotema(db: Session, macrotema_id: int, usuario: Usuario) -> MacrotemaAlcance:
    macrotema = db.get(MacrotemaAlcance, macrotema_id)
    if macrotema is None:
        raise HTTPException(status_code=404, detail="Macrotema no encontrado")
    verificar_acceso(usuario, macrotema.auditoria, editar=True)
    _editable(macrotema.auditoria)
    return macrotema


@router.post("/{auditoria_id}/macrotemas", response_model=MacrotemaOut, status_code=201, tags=["Alcance"],
             summary="Agregar un macrotema con sus alcances")
def crear_macrotema(auditoria_id: int, datos: MacrotemaIn, request: Request, db: Session = Depends(get_db),
                    usuario: Usuario = Depends(require_permiso("auditorias.editar"))):
    auditoria = _auditoria(db, auditoria_id, usuario, editar=True)
    _editable(auditoria)
    orden = max((m.orden for m in auditoria.macrotemas), default=0) + 1
    macrotema = MacrotemaAlcance(auditoria_id=auditoria.id, orden=orden, **datos.model_dump())
    db.add(macrotema)
    db.flush()
    registrar(db, request, usuario.email, "crear", "macrotema", macrotema.id, datos.titulo)
    db.commit()
    db.refresh(macrotema)
    return macrotema


@router.put("/macrotemas/{macrotema_id}", response_model=MacrotemaOut, tags=["Alcance"], summary="Editar un macrotema")
def editar_macrotema(macrotema_id: int, datos: MacrotemaIn, request: Request, db: Session = Depends(get_db),
                     usuario: Usuario = Depends(require_permiso("auditorias.editar"))):
    macrotema = _macrotema(db, macrotema_id, usuario)
    macrotema.titulo, macrotema.items = datos.titulo, datos.items
    for papel in macrotema.papeles:  # el nombre de los papeles abiertos sigue al macrotema
        if papel.estado == "abierto":
            papel.nombre = datos.titulo
    registrar(db, request, usuario.email, "editar", "macrotema", macrotema.id, datos.titulo)
    db.commit()
    db.refresh(macrotema)
    return macrotema


@router.post("/macrotemas/{macrotema_id}/mover", response_model=list[MacrotemaOut], tags=["Alcance"],
             summary="Subir o bajar un macrotema")
def mover_macrotema(macrotema_id: int, datos: MoverIn, db: Session = Depends(get_db),
                    usuario: Usuario = Depends(require_permiso("auditorias.editar"))):
    macrotema = _macrotema(db, macrotema_id, usuario)
    lista = list(macrotema.auditoria.macrotemas)
    i = lista.index(macrotema)
    j = i - 1 if datos.direccion == "subir" else i + 1
    if 0 <= j < len(lista):
        lista[i], lista[j] = lista[j], lista[i]
        for orden, m in enumerate(lista, start=1):
            m.orden = orden
        db.commit()
    return sorted(macrotema.auditoria.macrotemas, key=lambda m: m.orden)


@router.delete("/macrotemas/{macrotema_id}", status_code=204, tags=["Alcance"], summary="Eliminar un macrotema")
def eliminar_macrotema(macrotema_id: int, request: Request, db: Session = Depends(get_db),
                       usuario: Usuario = Depends(require_permiso("auditorias.editar"))):
    macrotema = _macrotema(db, macrotema_id, usuario)
    if macrotema.papeles:
        refs = ", ".join(p.referencia for p in macrotema.papeles)
        raise HTTPException(status_code=409, detail=f"El macrotema da nombre a papeles de trabajo ({refs}); no se puede eliminar")
    registrar(db, request, usuario.email, "eliminar", "macrotema", macrotema.id, macrotema.titulo)
    db.delete(macrotema)
    db.commit()


# ---------- cronograma ----------
@router.post("/{auditoria_id}/fases/{tipo}/ampliar", response_model=AuditoriaOut, tags=["Cronograma"],
             summary="Ampliar una fase (corre las fases siguientes)")
def ampliar_fase(auditoria_id: int, tipo: str, datos: AmpliacionIn, request: Request, db: Session = Depends(get_db),
                 usuario: Usuario = Depends(require_permiso("fases.ampliar"))):
    auditoria = _auditoria(db, auditoria_id, usuario, editar=True)
    if auditoria.estado == "aprobada":
        raise HTTPException(status_code=409, detail="La auditoría ya fue aprobada")
    fase = next((f for f in auditoria.fases if f.tipo == tipo), None)
    if fase is None or fase.fin is None:
        raise HTTPException(status_code=422, detail="Esa fase no existe o no tiene fechas propias")
    if datos.nuevo_fin <= fase.fin:
        raise HTTPException(status_code=422, detail="La nueva fecha de fin debe ser posterior a la actual")

    dias = dias_habiles(fase.fin + timedelta(days=1), datos.nuevo_fin)
    if dias == 0:
        raise HTTPException(status_code=422, detail="La ampliación no suma días hábiles")
    if fase.fin_original is None:
        fase.fin_original = fase.fin
    fase.ampliaciones.append(AmpliacionFase(fin_anterior=fase.fin, fin_nuevo=datos.nuevo_fin, dias_habiles=dias,
                                            motivo=datos.motivo, usuario_id=usuario.id))
    fase.fin = datos.nuevo_fin
    # Las fases siguientes se corren la misma cantidad de días hábiles
    for siguiente in auditoria.fases:
        if siguiente.orden > fase.orden and siguiente.inicio and siguiente.fin:
            siguiente.inicio = sumar_habiles(siguiente.inicio, dias)
            siguiente.fin = sumar_habiles(siguiente.fin, dias)
    registrar(db, request, usuario.email, "ampliar_fase", "auditoria", auditoria.id,
              f"{tipo}: +{dias} días hábiles hasta {datos.nuevo_fin}. Motivo: {datos.motivo}")
    db.commit()
    db.refresh(auditoria)
    return _detalle(auditoria, usuario)


# ---------- documentos ----------
@router.get("/{auditoria_id}/informe.docx", tags=["Documentos"], summary="Generar el informe final en Word",
            response_class=Response,
            responses={200: {"content": {"application/vnd.openxmlformats-officedocument.wordprocessingml.document": {}}}})
def informe(auditoria_id: int, request: Request, db: Session = Depends(get_db),
            usuario: Usuario = Depends(require_permiso("informe.descargar"))):
    auditoria = _auditoria(db, auditoria_id, usuario)
    contenido = generar_informe(auditoria)
    registrar(db, request, usuario.email, "descargar_informe", "auditoria", auditoria.id)
    db.commit()
    nombre = f"Informe_{auditoria.codigo}.docx".replace(" ", "_")
    return Response(
        content=contenido,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )
