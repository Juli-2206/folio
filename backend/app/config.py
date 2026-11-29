"""Configuración de Folio leída desde variables de entorno.

Ningún secreto vive en el código: SECRET_KEY debe definirse en el entorno
(archivo .env local o variables del servidor en producción).
"""
import os
import secrets


class Settings:
    def __init__(self) -> None:
        self.app_name = "Folio API"
        self.environment = os.getenv("FOLIO_ENV", "desarrollo")
        self.database_url = os.getenv("DATABASE_URL", "sqlite:///./folio.db")

        secret = os.getenv("SECRET_KEY")
        if not secret:
            if self.environment == "produccion":
                raise RuntimeError("SECRET_KEY es obligatoria en producción")
            # En desarrollo se genera una clave aleatoria por ejecución.
            secret = secrets.token_urlsafe(48)
        self.secret_key = secret

        self.jwt_algorithm = "HS256"
        self.token_minutes = int(os.getenv("TOKEN_MINUTES", "30"))
        self.cors_origins = [
            o.strip()
            for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
            if o.strip()
        ]
        self.max_login_attempts = int(os.getenv("MAX_LOGIN_ATTEMPTS", "3"))
        # Carpeta de fotos de perfil (fuera de la carpeta web; se sirven por la API con autenticación)
        self.fotos_dir = os.getenv("FOTOS_DIR", "./uploads/fotos")
        self.foto_max_bytes = int(os.getenv("FOTO_MAX_BYTES", str(2 * 1024 * 1024)))
        # Imágenes de los papeles de trabajo (evidencias); también fuera de la carpeta web
        self.papeles_dir = os.getenv("PAPELES_DIR", "./uploads/papeles")
        self.imagen_max_bytes = int(os.getenv("IMAGEN_MAX_BYTES", str(5 * 1024 * 1024)))
        # Logo para el encabezado de los documentos (opcional). Sin él se escribe "Auditoría Interna".
        self.logo_documentos = os.getenv("LOGO_DOCUMENTOS", "")


settings = Settings()
