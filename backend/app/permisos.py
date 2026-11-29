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
    "informe.descargar": {"grupo": "Documentos", "descripcion": "Descargar el informe en Word"},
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
         "revision.comentar", "revision.resolver", "revision.devolver", "informe.descargar"],
    ),
    "Auditor General": (
        "Revisa y aprueba las auditorías de todos los perfiles y administra la aplicación.",
        ["auditorias.ver", "fases.ampliar", "revision.comentar", "revision.resolver", "revision.devolver",
         "auditorias.aprobar", "perfiles.todos", "informe.descargar",
         "usuarios.administrar", "roles.administrar", "perfiles.administrar", "bitacora.ver"],
    ),
}

PERFILES_INICIALES = {
    "Procesos": "Auditorías a procesos de negocio.",
    "Centros Operativos": "Auditorías a centros operativos.",
    "TI & SI": "Auditorías de tecnología y seguridad de la información.",
}
