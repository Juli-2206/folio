"""Carga datos de demostración FICTICIOS (ningún dato real de auditoría).

Uso:  python -m app.seed
"""
import os
from datetime import date

from sqlalchemy import select

from .database import Base, SessionLocal, engine
from .models import Alcance, Auditoria, Hallazgo, PlanAccion, Usuario
from .security import hash_password

USUARIOS = [
    ("auditor@folio.demo", "Ana Auditora", "auditor"),
    ("senior@folio.demo", "Sergio Senior", "auditor_senior"),
    ("general@folio.demo", "Gloria General", "auditor_general"),
    ("seguridad@folio.demo", "Samuel Seguridad", "seguridad"),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    clave = os.getenv("DEMO_PASSWORD", "Folio2026*")
    with SessionLocal() as db:
        if db.scalar(select(Usuario)):
            print("La base ya tiene datos; no se cargó nada.")
            return
        usuarios = [Usuario(email=e, nombre=n, rol=r, password_hash=hash_password(clave)) for e, n, r in USUARIOS]
        db.add_all(usuarios)
        db.flush()

        auditoria = Auditoria(
            codigo="AI_DEMO_1_2027",
            nombre="Auditoría de infraestructura tecnológica (ejemplo ficticio)",
            objetivo="Evaluar el diseño y la efectividad de los controles de respaldo y del centro de datos.",
            periodo_desde=date(2026, 1, 1),
            periodo_hasta=date(2026, 6, 30),
            creado_por=usuarios[0].id,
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
        auditoria.alcances = [a1, a2]
        db.add(auditoria)
        db.commit()
        print(f"Datos de demostración cargados. Contraseña de los usuarios demo: {clave}")


if __name__ == "__main__":
    main()
