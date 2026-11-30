"""Carga datos de demostración FICTICIOS (ningún dato real de auditoría).

Uso:  python -m app.seed
Crea los perfiles y roles iniciales, cinco usuarios de prueba y tres auditorías.
"""
import os
from datetime import date

from sqlalchemy import select

from .database import Base, SessionLocal, engine
from .models import (
    AccesoAuditoria, Alcance, Auditoria, FaseAuditoria, Hallazgo, ImagenPapel, MacrotemaAlcance, MiembroEquipo, Perfil, PlanAccion,
    Rol, Usuario,
    UsuarioPerfil,
)
from .permisos import PERFILES_INICIALES, ROLES_INICIALES
from .security import hash_password

# correo, nombre, cargo, rol, {perfil: nivel por defecto}
USUARIOS = [
    ("junior@folio.demo", "Julián Junior", "Auditor Junior", "Auditor Junior", {"TI & SI": "editar"}),
    ("senior@folio.demo", "Sara Senior", "Auditor Senior", "Auditor Senior", {"TI & SI": "editar", "Procesos": "ver"}),
    ("procesos@folio.demo", "Pedro Procesos", "Auditor Junior", "Auditor Junior", {"Procesos": "editar"}),
    ("centros@folio.demo", "Carla Centros", "Auditor Senior", "Auditor Senior", {"Centros Operativos": "editar"}),
    ("general@folio.demo", "Gloria General", "Auditor General", "Auditor General", {}),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    clave = os.getenv("DEMO_PASSWORD", "Folio2026*Demo")
    with SessionLocal() as db:
        if db.scalar(select(Usuario)):
            print("La base ya tiene datos; no se cargó nada.")
            return

        perfiles = {n: Perfil(nombre=n, descripcion=d) for n, d in PERFILES_INICIALES.items()}
        roles = {n: Rol(nombre=n, descripcion=d, permisos=sorted(p)) for n, (d, p) in ROLES_INICIALES.items()}
        db.add_all([*perfiles.values(), *roles.values()])
        db.flush()

        usuarios = {}
        for email, nombre, cargo, rol, sus_perfiles in USUARIOS:
            u = Usuario(email=email, nombre=nombre, cargo=cargo, rol=roles[rol],
                        asignaciones=[UsuarioPerfil(perfil=perfiles[p], nivel=n) for p, n in sus_perfiles.items()],
                        password_hash=hash_password(clave), debe_cambiar_password=False)
            usuarios[email] = u
        db.add_all(usuarios.values())
        db.flush()

        # Auditoría 1: perfil TI & SI
        ti = Auditoria(
            codigo="AI_TI_1_2027", nombre="Auditoría de infraestructura tecnológica (ejemplo ficticio)",
            objetivo="Evaluar el diseño y la efectividad de los controles de respaldo y del centro de datos.",
            periodo_desde=date(2026, 1, 1), periodo_hasta=date(2026, 6, 30),
            perfil=perfiles["TI & SI"], creado_por=usuarios["junior@folio.demo"].id,
        )
        junior, senior = usuarios["junior@folio.demo"], usuarios["senior@folio.demo"]
        a1 = Alcance(
            referencia="AP.PT.A1", nombre="Copias de respaldo", area_proceso="Infraestructura TI",
            elaboradores=[junior, senior], reviso_id=senior.id,
            riesgos=["Pérdida de información por fallas en la ejecución de las copias de respaldo.",
                     "Imposibilidad de recuperar los servicios por falta de pruebas de restauración."],
            objetivos=["Verificar la ejecución de las copias de respaldo programadas en una muestra de servidores.",
                       "Validar que las pruebas de restauración se realicen y documenten cada trimestre."],
            detalle_prueba=[
                {"tipo": "parrafo", "texto": "Con el objetivo de evaluar la efectividad de los controles de respaldo "
                 "de la información, se realizarán las siguientes pruebas de auditoría:"},
                {"tipo": "lista", "estilo": "numeros", "items": [
                    "Solicitar la política de respaldo y el calendario de copias vigente.",
                    "Seleccionar una muestra de servidores y validar la ejecución de las copias en el periodo.",
                    "Solicitar las actas de las pruebas de restauración trimestrales."]},
            ],
            informacion_utilizada=[{"tipo": "lista", "estilo": "vinetas", "items": [
                "Política de respaldo de la información (documento de ejemplo).",
                "Reporte de ejecución de copias «reporte_copias_ejemplo.xlsx»."]}],
            trabajo_realizado=[
                {"tipo": "subtitulo", "texto": "1.1. Se validó la ejecución de las copias de respaldo en una muestra de servidores."},
                {"tipo": "parrafo", "texto": "Se tomó una muestra de 4 servidores y se revisó el reporte de ejecución "
                 "del periodo evaluado, con el siguiente resultado:"},
                {"tipo": "tabla", "numerar": True, "encabezados": ["Servidor", "Copias programadas", "Copias exitosas", "Observaciones"],
                 "filas": [["SRV-APP-01", "26", "26", "Sin novedad"], ["SRV-APP-02", "26", "24", "Dos copias fallidas sin reproceso"],
                           ["SRV-DB-01", "182", "182", "Sin novedad"], ["SRV-FILE-01", "26", "25", "Una copia fallida con reproceso"]]},
            ],
            conclusiones=[{"tipo": "subtitulo", "texto": "1.1 Pruebas de restauración sin evidencia formal"},
                          {"tipo": "parrafo", "texto": "En el periodo evaluado no se encontró acta de dos de las cuatro "
                           "pruebas trimestrales de restauración."}],
        )
        a2 = Alcance(referencia="AP.PT.A2", nombre="Centro de datos", area_proceso="Infraestructura TI",
                     elaboradores=[junior],
                     objetivos=["Verificar los controles de acceso físico y ambientales del centro de datos."])
        h1 = Hallazgo(
            titulo="Pruebas de restauración sin evidencia formal",
            antecedente="La política de respaldo exige una prueba de restauración trimestral documentada.",
            descripcion="En el periodo evaluado no se encontró acta de dos de las cuatro pruebas trimestrales.",
            causas="No existe un responsable asignado para documentar las pruebas.",
            efectos="Riesgo de no poder recuperar la información ante un incidente.",
            nivel_riesgo="alto",
        )
        h1.planes = [PlanAccion(accion="Asignar responsable y formato de acta para las pruebas de restauración.",
                                responsable="Coordinador de infraestructura", fecha_compromiso=date(2027, 3, 31))]
        a1.hallazgos = [h1]
        ti.alcances = [a1, a2]

        # Auditoría 2: perfil Procesos (no la ve el usuario junior de TI & SI)
        procesos = Auditoria(
            codigo="AI_PRO_1_2027", nombre="Auditoría al proceso de compras (ejemplo ficticio)",
            objetivo="Evaluar los controles de aprobación de órdenes de compra.",
            periodo_desde=date(2026, 1, 1), periodo_hasta=date(2026, 9, 30),
            perfil=perfiles["Procesos"], creado_por=usuarios["procesos@folio.demo"].id,
        )
        m_compras = MacrotemaAlcance(orden=1, titulo="Aprobación de órdenes de compra", items=[
            "Verificación de los niveles de aprobación de las órdenes de compra."])
        procesos.macrotemas = [m_compras]
        procesos.alcances = [Alcance(referencia="AP.PT.A1", nombre=m_compras.titulo, macrotema=m_compras)]
        # Auditoría 3: perfil TI & SI, con excepción de "solo ver" para el auditor junior
        seguridad = Auditoria(
            codigo="AI_TI_2_2027", nombre="Auditoría de seguridad de la información (ejemplo ficticio)",
            objetivo="Evaluar la gestión de accesos y de vulnerabilidades.",
            periodo_desde=date(2026, 3, 1), periodo_hasta=date(2026, 8, 31),
            perfil=perfiles["TI & SI"], creado_por=usuarios["senior@folio.demo"].id,
        )
        m_accesos = MacrotemaAlcance(orden=1, titulo="Gestión de accesos", items=[
            "Revisión de la creación, modificación y retiro de usuarios."])
        seguridad.macrotemas = [m_accesos]
        seguridad.alcances = [Alcance(referencia="AP.PT.A1", nombre=m_accesos.titulo, macrotema=m_accesos)]
        u = usuarios
        cronogramas = {
            ti: [(date(2026, 7, 6), date(2026, 7, 17)), (date(2026, 7, 21), date(2026, 8, 11)),
                 (date(2026, 8, 12), date(2026, 8, 21))],
            procesos: [(date(2026, 11, 2), date(2026, 11, 13)), (date(2026, 11, 16), date(2026, 12, 4)),
                       (date(2026, 12, 7), date(2026, 12, 18))],
            seguridad: [(date(2026, 11, 23), date(2026, 12, 4)), (date(2026, 12, 7), date(2026, 12, 22)),
                        (date(2027, 1, 12), date(2027, 1, 22))],
        }
        for auditoria, fechas in cronogramas.items():
            auditoria.fases = [
                FaseAuditoria(tipo="planeacion", orden=1, inicio=fechas[0][0], fin=fechas[0][1]),
                FaseAuditoria(tipo="ejecucion", orden=2, inicio=fechas[1][0], fin=fechas[1][1]),
                FaseAuditoria(tipo="reporte", orden=3, inicio=fechas[2][0], fin=fechas[2][1]),
                FaseAuditoria(tipo="seguimiento", orden=4),
            ]
        for auditoria in (ti, seguridad):
            auditoria.equipo = [MiembroEquipo(usuario=u["senior@folio.demo"], cargo="Auditor Senior"),
                                MiembroEquipo(usuario=u["junior@folio.demo"], cargo="Auditor Junior"),
                                MiembroEquipo(usuario=u["general@folio.demo"], cargo="Auditor General")]
        procesos.equipo = [MiembroEquipo(usuario=u["procesos@folio.demo"], cargo="Auditor Junior"),
                           MiembroEquipo(usuario=u["general@folio.demo"], cargo="Auditor General")]
        ti.macrotemas = [
            MacrotemaAlcance(orden=1, titulo="Copias de respaldo", items=[
                "Verificación de la ejecución de las copias de respaldo programadas.",
                "Validación de las pruebas de restauración y su documentación."]),
            MacrotemaAlcance(orden=2, titulo="Centro de datos", items=[
                "Revisión de los controles de acceso físico.",
                "Verificación de los controles ambientales y su monitoreo."]),
            MacrotemaAlcance(orden=3, titulo="Gestión de cambios", items=[
                "Validación de la aprobación de los cambios por el comité."]),
        ]
        a1.macrotema, a2.macrotema = ti.macrotemas[0], ti.macrotemas[1]
        db.add_all([ti, procesos, seguridad])
        db.flush()
        usuarios["junior@folio.demo"].accesos = [AccesoAuditoria(auditoria_id=seguridad.id, nivel="ver")]
        _imagen_de_ejemplo(db, a1, junior.id)
        db.commit()
        print(f"Datos de demostración cargados. Contraseña de los usuarios demo: {clave}")


def _imagen_de_ejemplo(db, papel: Alcance, usuario_id: int) -> None:
    """Agrega al papel AP.PT.A1 una captura ficticia de un correo, como evidencia de ejemplo."""
    import uuid

    from PIL import Image, ImageDraw

    from .routers.papeles import carpeta_imagenes

    imagen = Image.new("RGB", (900, 260), "white")
    dibujo = ImageDraw.Draw(imagen)
    dibujo.rectangle([0, 0, 899, 259], outline="#B8C4D6", width=2)
    lineas = ["De: Coordinador de infraestructura (ejemplo)", "Para: Auditoría Interna",
              "Asunto: RE: Solicitud de reporte de copias de respaldo", "",
              "Buenos días, adjunto el reporte de ejecución de las copias del periodo solicitado.",
              "Quedo atento a cualquier inquietud.", "", "(Imagen generada como ejemplo; no es una evidencia real)"]
    for i, texto in enumerate(lineas):
        dibujo.text((24, 20 + i * 28), texto, fill="#1F2937")
    nombre = f"{uuid.uuid4().hex}.png"
    imagen.save(carpeta_imagenes() / nombre, "PNG")
    registro = ImagenPapel(papel_id=papel.id, archivo=nombre, ancho=900, alto=260, subido_por=usuario_id)
    db.add(registro)
    db.flush()
    papel.trabajo_realizado = [
        papel.trabajo_realizado[0],
        {"tipo": "parrafo", "texto": "El coordinador de infraestructura compartió el reporte de ejecución mediante "
                                     "el siguiente correo electrónico:"},
        {"tipo": "imagen", "imagen_id": registro.id, "pie": "Correo con el reporte de ejecución (ejemplo)",
         "ancho": "completa"},
        *papel.trabajo_realizado[1:],
    ]


if __name__ == "__main__":
    main()
