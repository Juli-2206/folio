"""Carga datos de demostración FICTICIOS (ningún dato real de auditoría).

Uso:  python -m app.seed
Crea los perfiles y roles iniciales, cinco usuarios de prueba y tres auditorías.
"""
import os
from datetime import date

from sqlalchemy import select

from .database import Base, SessionLocal, engine
from .models import AccesoAuditoria, Alcance, Auditoria, Hallazgo, Perfil, PlanAccion, Rol, Usuario, UsuarioPerfil
from .permisos import PERFILES_INICIALES, ROLES_INICIALES
from .security import hash_password

# correo, nombre, cargo, rol, {perfil: nivel por defecto}
USUARIOS = [
    ("junior@folio.demo", "Julián Junior", "Auditor junior", "Auditor Junior", {"TI & SI": "editar"}),
    ("senior@folio.demo", "Sara Senior", "Auditora senior", "Auditor Senior", {"TI & SI": "editar", "Procesos": "ver"}),
    ("procesos@folio.demo", "Pedro Procesos", "Auditor junior", "Auditor Junior", {"Procesos": "editar"}),
    ("centros@folio.demo", "Carla Centros", "Auditora senior", "Auditor Senior", {"Centros Operativos": "editar"}),
    ("general@folio.demo", "Gloria General", "Auditora general", "Auditor General", {}),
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
        a1 = Alcance(referencia="AP.PT.A1", nombre="Copias de respaldo",
                     objetivos="Verificar la ejecución y la prueba de las copias de respaldo.")
        a2 = Alcance(referencia="AP.PT.A2", nombre="Centro de datos",
                     objetivos="Verificar los controles de acceso físico y ambientales.")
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
        procesos.alcances = [Alcance(referencia="AP.PT.A1", nombre="Aprobación de órdenes de compra")]
        # Auditoría 3: perfil TI & SI, con excepción de "solo ver" para el auditor junior
        seguridad = Auditoria(
            codigo="AI_TI_2_2027", nombre="Auditoría de seguridad de la información (ejemplo ficticio)",
            objetivo="Evaluar la gestión de accesos y de vulnerabilidades.",
            periodo_desde=date(2026, 3, 1), periodo_hasta=date(2026, 8, 31),
            perfil=perfiles["TI & SI"], creado_por=usuarios["senior@folio.demo"].id,
        )
        seguridad.alcances = [Alcance(referencia="AP.PT.A1", nombre="Gestión de accesos")]
        db.add_all([ti, procesos, seguridad])
        db.flush()
        usuarios["junior@folio.demo"].accesos = [AccesoAuditoria(auditoria_id=seguridad.id, nivel="ver")]
        db.commit()
        print(f"Datos de demostración cargados. Contraseña de los usuarios demo: {clave}")


if __name__ == "__main__":
    main()
