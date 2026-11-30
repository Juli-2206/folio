"""Catálogo de permisos de Folio.

Los permisos son fijos porque cada uno corresponde a una verificación en el
código. Los roles sí son administrables: cada rol guarda la lista de permisos
que tiene, y se pueden crear roles nuevos combinando estos permisos.
"""

CATALOGO: dict[str, dict[str, str]] = {
    "auditorias.ver": {"grupo": "Auditorías", "descripcion": "Consultar auditorías de sus perfiles"},
    "auditorias.crear": {"grupo": "Auditorías", "descripcion": "Crear auditorías en sus perfiles"},
    "auditorias.editar": {"grupo": "Auditorías", "descripcion": "Registrar y corregir alcances y hallazgos"},
    "auditorias.enviar_revision": {"grupo": "Auditorías", "descripcion": "Enviar una auditoría a revisión"},
    "fases.ampliar": {"grupo": "Auditorías", "descripcion": "Ampliar las fases del cronograma y editar el equipo"},
    "revision.comentar": {"grupo": "Revisión", "descripcion": "Comentar campos de los hallazgos"},
    "revision.resolver": {"grupo": "Revisión", "descripcion": "Marcar comentarios como resueltos"},
    "revision.devolver": {"grupo": "Revisión", "descripcion": "Devolver una auditoría para corrección"},
    "auditorias.aprobar": {"grupo": "Aprobación", "descripcion": "Dar la aprobación final"},
    "perfiles.todos": {"grupo": "Aprobación", "descripcion": "Ver y aprobar auditorías de todos los perfiles"},
    "informe.descargar": {"grupo": "Documentos", "descripcion": "Descargar el informe y los papeles de trabajo en Word"},
    "papeles.cerrar": {"grupo": "Documentos", "descripcion": "Cerrar los papeles de trabajo al final de la auditoría"},
    "papeles.reabrir": {"grupo": "Documentos", "descripcion": "Reabrir un papel de trabajo cerrado (con motivo)"},
    "informe.aprobacion_auditados": {"grupo": "Documentos",
                                     "descripcion": "Registrar la fecha en que los auditados aprobaron el informe final"},
    "usuarios.administrar": {"grupo": "Administración", "descripcion": "Crear y editar usuarios, restablecer contraseñas"},
    "roles.administrar": {"grupo": "Administración", "descripcion": "Crear y editar roles y sus permisos"},
    "perfiles.administrar": {"grupo": "Administración", "descripcion": "Crear y editar perfiles"},
    "bitacora.ver": {"grupo": "Administración", "descripcion": "Consultar la bitácora de actividad"},
}

# Permisos sin los cuales nadie podría volver a administrar la aplicación.
CRITICOS = ("usuarios.administrar", "roles.administrar")

ROLES_INICIALES = {
    "Auditor Junior": (
        "Registra la información de las auditorías de sus perfiles.",
        ["auditorias.ver", "auditorias.crear", "auditorias.editar", "auditorias.enviar_revision", "informe.descargar"],
    ),
    "Auditor Senior": (
        "Registra y revisa las auditorías de sus perfiles.",
        ["auditorias.ver", "auditorias.crear", "auditorias.editar", "auditorias.enviar_revision", "fases.ampliar",
         "revision.comentar", "revision.resolver", "revision.devolver", "informe.descargar", "papeles.cerrar",
         "informe.aprobacion_auditados"],
    ),
    "Auditor General": (
        "Revisa y aprueba las auditorías de todos los perfiles y administra la aplicación.",
        ["auditorias.ver", "fases.ampliar", "revision.comentar", "revision.resolver", "revision.devolver",
         "auditorias.aprobar", "perfiles.todos", "informe.descargar", "papeles.cerrar", "papeles.reabrir",
         "informe.aprobacion_auditados",
         "usuarios.administrar", "roles.administrar", "perfiles.administrar", "bitacora.ver"],
    ),
}

PERFILES_INICIALES = {
    "Procesos": "Auditorías a procesos de negocio.",
    "Centros Operativos": "Auditorías a centros operativos.",
    "TI & SI": "Auditorías de tecnología y seguridad de la información.",
}

# Cargos del equipo auditor (los mismos nombres de los roles, más Jefe de Auditoría)
CARGOS = ["Auditor Junior", "Auditor Senior", "Auditor General", "Jefe de Auditoría"]
CARGOS_CON_PERFIL = {"Auditor Junior", "Auditor Senior"}  # se muestran como "Auditor Senior de TI & SI"
CARGOS_APRUEBAN = {"Auditor General", "Jefe de Auditoría"}

# Macrotema que siempre cierra el alcance de la auditoría. {auditoria} se reemplaza por su nombre.
ASPECTOS_GENERALES = {
    "titulo": "En la validación de aspectos generales, se tendrá en cuenta:",
    "items": [
        "Verificación al cumplimiento de las políticas, manuales y procedimientos.",
        "Validación a la adecuada segregación de funciones.",
        "Verificación de la adecuada salvaguarda de la información.",
        "Revisión de indicadores que soportan los procesos relacionados con {auditoria}.",
        "Validación de la existencia de riesgos y testeo controles en el proceso.",
    ],
}


def cargo_texto(cargo: str, perfil: str) -> str:
    """'Auditor Senior' + 'TI & SI' -> 'Auditor Senior de TI & SI'."""
    return f"{cargo} de {perfil}" if cargo in CARGOS_CON_PERFIL else cargo


def aspectos_generales(nombre_auditoria: str) -> dict:
    return {"titulo": ASPECTOS_GENERALES["titulo"],
            "items": [i.replace("{auditoria}", nombre_auditoria) for i in ASPECTOS_GENERALES["items"]]}
