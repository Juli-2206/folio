"""Punto de entrada de la API REST de Folio.

La documentación interactiva (Swagger UI) queda en /docs y la especificación
OpenAPI en /openapi.json.
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import Base, engine
from .routers import admin, auditorias, auth, bitacora, fotos, papeles

DESCRIPCION = """
**Folio** registra una sola vez la información de cada auditoría interna
(alcances, hallazgos y planes de acción) y genera a partir de ella el informe
final, con revisión por comentarios y aprobación del auditor general.

Para probar los servicios: pulse **Authorize**, ingrese un usuario de prueba y
su contraseña, y luego use **Try it out** en cualquier operación.
"""

tags_metadata = [
    {"name": "Autenticación", "description": "Inicio y cierre de sesión con JWT."},
    {"name": "Auditorías", "description": "Creación y consulta de auditorías."},
    {"name": "Alcance", "description": "Macrotemas del alcance de la auditoría; el de aspectos generales se agrega siempre al final."},
    {"name": "Papeles de trabajo", "description": "Papeles de trabajo AP.PT.Ax: se alimentan durante la auditoría (texto, listas, tablas e imágenes) y se cierran al final."},
    {"name": "Cronograma", "description": "Fases de la auditoría y sus ampliaciones."},
    {"name": "Equipo auditor", "description": "Integrantes de la auditoría y su cargo en ella."},
    {"name": "Fotos de perfil", "description": "Fotos opcionales de los usuarios (JPG, PNG o WEBP, máx. 2 MB)."},
    {"name": "Hallazgos", "description": "Hallazgos con antecedente, descripción, causas, efectos y planes."},
    {"name": "Revisión", "description": "Comentarios del auditor senior o general sobre cada campo."},
    {"name": "Flujo de aprobación", "description": "Borrador → en revisión → aprobada."},
    {"name": "Documentos", "description": "Generación del informe final y de cada papel de trabajo en Word."},
    {"name": "Bitácora", "description": "Registro de actividad para Seguridad de la Información."},
    {"name": "Usuarios", "description": "Administración de usuarios, contraseñas y exportación."},
    {"name": "Roles", "description": "Roles y su lista de permisos (catálogo fijo)."},
    {"name": "Perfiles", "description": "Clasificación de auditorías: Procesos, Centros Operativos, TI & SI."},
]

@asynccontextmanager
async def lifespan(_: FastAPI):
    # En producción las tablas se crean con migraciones (Alembic).
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description=DESCRIPCION,
    openapi_tags=tags_metadata,
    lifespan=lifespan,
    docs_url=None,  # Swagger UI se sirve abajo con archivos locales (sin CDN externo)
)

app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")


@app.get("/docs", include_in_schema=False)
def swagger_ui():
    """Swagger UI con recursos propios: funciona en una red corporativa sin internet."""
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=f"{settings.app_name} · Swagger UI",
        swagger_js_url="/static/swagger/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger/swagger-ui.css",
        swagger_favicon_url="/static/swagger/favicon-32x32.png",
        swagger_ui_parameters={"persistAuthorization": False, "docExpansion": "list"},
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def cabeceras_seguridad(request: Request, call_next):
    respuesta = await call_next(request)
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["X-Frame-Options"] = "DENY"
    respuesta.headers["Referrer-Policy"] = "no-referrer"
    if not request.url.path.startswith(("/docs", "/static", "/redoc")):
        respuesta.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    return respuesta


@app.get("/api/salud", tags=["Autenticación"], summary="Verificar que la API está en línea")
def salud():
    return {"estado": "ok"}


app.include_router(auth.router)
app.include_router(auditorias.router)
app.include_router(bitacora.router)
app.include_router(admin.router)
app.include_router(fotos.router)
app.include_router(papeles.router)
