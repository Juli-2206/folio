# Folio

**Folio** es una aplicación web para áreas de auditoría interna: se registra una sola vez la información de cada auditoría (alcances, hallazgos y planes de acción) y la aplicación genera el informe final en Word, con revisión por comentarios del auditor senior y aprobación del auditor general.

Proyecto académico — Corporación Universitaria Iberoamericana. Todos los datos de demostración son ficticios.

![Detalle de una auditoría en revisión](docs/capturas/04_revision.png)

## Tecnologías

| Capa | Tecnología |
| --- | --- |
| Back-end | Python 3.12, FastAPI (API REST), SQLAlchemy, Pydantic, JWT, bcrypt, python-docx |
| Documentación de la API | OpenAPI + Swagger UI en `/docs` |
| Front-end | React 18, Vite 8, React Router 7, Axios, Context API y Hooks |
| Base de datos | SQLite en desarrollo; SQL Server en producción (solo cambia `DATABASE_URL`) |
| Despliegue | Docker, Docker Compose y Nginx; integración continua con GitHub Actions |

## Estructura

```
folio/
├── backend/          API REST (FastAPI)
│   ├── app/
│   │   ├── main.py           Aplicación, Swagger, CORS y cabeceras de seguridad
│   │   ├── models.py         Modelo de datos (auditoría → alcance → hallazgo → plan)
│   │   ├── schemas.py        Validación de entradas y salidas (Pydantic)
│   │   ├── security.py       JWT, contraseñas, roles y bitácora
│   │   ├── informe.py        Generación del informe en Word
│   │   └── routers/          Endpoints REST por recurso
│   └── tests/                Pruebas automáticas (pytest)
├── frontend/         Interfaz (React)
│   └── src/
│       ├── api/              Cliente Axios y llamadas a la API
│       ├── context/          AuthContext (Context API + useReducer)
│       ├── hooks/            useApi (useReducer + useEffect)
│       ├── components/       Layout, RutaProtegida, formularios y tarjetas
│       └── pages/            Login, lista y detalle de auditorías, 404
├── docs/             Documento del trabajo y capturas
└── docker-compose.yml
```

## Cómo ejecutarlo en su computador

Requisitos: **Python 3.12 o 3.13** (con 3.14 la librería `lxml` puede no instalarse en Windows) y **Node.js 20.19 o superior** (recomendado 22 LTS).

### 1. Back-end

```bash
cd backend
# Windows (PowerShell):
py -3.12 -m venv .venv
.venv\Scripts\activate
# macOS/Linux:  python3.12 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
copy .env.example .env        # en macOS/Linux: cp .env.example .env
# Edite .env y cambie SECRET_KEY por un valor largo y aleatorio
python -m app.seed            # carga usuarios y una auditoría de ejemplo
python -m uvicorn app.main:app --reload --env-file .env
```

- API: <http://localhost:8000>
- Swagger UI: <http://localhost:8000/docs>

### 2. Front-end (en otra terminal)

```bash
cd frontend
npm install
copy .env.example .env        # en macOS/Linux: cp .env.example .env
npm run dev
```

- Aplicación: <http://localhost:5173>

### Problemas frecuentes en Windows

- **`error: Microsoft Visual C++ 14.0 or greater is required` al instalar `lxml`:** su Python es demasiado nuevo. Cree el entorno con Python 3.12 (`py -3.12 -m venv .venv`).
- **`uvicorn` o `pip` no se reconocen:** use `python -m uvicorn ...` y `python -m pip ...`, o la ruta completa `.venv\Scripts\python.exe`.
- **La ejecución de scripts está deshabilitada:** ejecute `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` en esa ventana.
- **El Bloc de notas guardó `.env.txt`:** renómbrelo con `Rename-Item .env.txt .env`.

### Usuarios de demostración

Contraseña de todos: `Folio2026*` (puede cambiarla con `DEMO_PASSWORD` en `.env` antes de ejecutar el seed).

| Usuario | Rol | Puede |
| --- | --- | --- |
| `auditor@folio.demo` | Auditor | Crear auditorías, alcances y hallazgos; enviar a revisión |
| `senior@folio.demo` | Auditor senior | Comentar campos, resolver comentarios, devolver |
| `general@folio.demo` | Auditor general | Comentar y dar la aprobación final |
| `seguridad@folio.demo` | Seguridad | Consultar la bitácora en `/api/bitacora` |

Tras 3 intentos fallidos de contraseña la cuenta se bloquea.

### Con Docker

```bash
cp backend/.env.example backend/.env   # y cambie SECRET_KEY
docker compose up --build
docker compose exec api python -m app.seed
```

- Aplicación: <http://localhost:8080> · Swagger: <http://localhost:8000/docs>

## Pruebas

```bash
cd backend && pytest -q
```

Las pruebas recorren el flujo completo: crear auditoría, registrar hallazgo, enviar a revisión, comentar, devolver, corregir, aprobar y descargar el informe; además verifican permisos por rol, bloqueo de cuenta y validaciones.

## Seguridad

- Contraseñas con bcrypt; sesiones con JWT de 30 minutos.
- El rol se consulta en la base de datos en cada solicitud: un cambio de rol aplica de inmediato.
- Autorización por rol en cada endpoint; la interfaz solo oculta botones, la API es la que decide.
- Bitácora de solo inserción (inicio y cierre de sesión, cambios, descargas) con IP.
- Validación estricta de entradas con Pydantic; consultas solo por ORM.
- Cabeceras de seguridad, CORS restringido y Swagger UI servido sin CDN externos.
- Secretos solo en variables de entorno (`.env` está en `.gitignore`).
- En la versión corporativa la autenticación se delega en Microsoft Entra ID.
