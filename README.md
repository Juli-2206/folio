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

Contraseña de todos: `Folio2026*Demo` (puede cambiarla con `DEMO_PASSWORD` en `.env` antes de ejecutar el seed).

| Usuario | Rol | Perfiles | Qué ve |
| --- | --- | --- | --- |
| `junior@folio.demo` | Auditor Junior | TI & SI (editar) | Las dos auditorías de TI & SI; AI_TI_2_2027 en solo ver (excepción) |
| `procesos@folio.demo` | Auditor Junior | Procesos (editar) | Solo la auditoría de Procesos |
| `senior@folio.demo` | Auditor Senior | TI & SI (editar), Procesos (solo ver) | Registra, comenta y devuelve en TI & SI; solo consulta Procesos |
| `centros@folio.demo` | Auditor Senior | Centros Operativos | Ninguna auditoría todavía |
| `general@folio.demo` | Auditor General | Todos | Todas las auditorías; aprueba y administra la aplicación |

Tras 3 intentos fallidos de contraseña la cuenta se bloquea; se desbloquea desde **Administración → Usuarios** (editar y marcar *Activo*, o restablecer la contraseña).

## Usuarios, roles y perfiles

- **Perfiles** (Procesos, Centros Operativos, TI & SI): CRUD en *Administración → Perfiles*. Cada auditoría pertenece a un perfil y cada usuario tiene uno o varios perfiles. Un usuario solo consulta y edita las auditorías de sus perfiles; la API responde 404 si intenta abrir una de otro perfil.
- **Roles**: CRUD en *Administración → Roles y permisos*. Cada rol es una lista de permisos tomados de un catálogo fijo (`backend/app/permisos.py`), así que se pueden crear roles nuevos sin cambiar código. El permiso *Ver y aprobar auditorías de todos los perfiles* es el que tiene el Auditor General.
- **Acceso por perfil y por auditoría**: al asignar un perfil se elige su nivel por defecto (*Editar* o *Solo ver*), que aplica también a las auditorías que se creen después. Debajo aparecen las auditorías del perfil y cada una puede cambiarse a *Editar*, *Solo ver* o *Sin acceso*. Con *Solo ver* el usuario consulta y descarga el informe, pero no registra, comenta ni cambia el estado; *Sin acceso* oculta la auditoría.
- **Cronograma**: al crear la auditoría se registran las fechas de Planeación, Ejecución y Reporte (sin traslaparse); Seguimiento depende de los planes de acción. Solo quien tiene el permiso *Ampliar las fases* (Auditor Senior y Auditor General) puede ampliar una fase: se pide la nueva fecha y el motivo, las fases siguientes se corren los mismos días hábiles y queda el historial. Los días hábiles son de lunes a viernes (los festivos se pueden agregar en `backend/app/fechas.py`).
- **Equipo auditor**: se elige entre los usuarios con acceso de edición al perfil, cada uno con su cargo en la auditoría (Auditor Junior, Auditor Senior, Auditor General o Jefe de Auditoría). Junior y Senior se muestran con el perfil («Auditor Senior de TI & SI»). Al crear la auditoría, si nadie tiene cargo de Auditor General o Jefe de Auditoría, se agrega el Auditor General; al editar el equipo se guarda tal como se deja.
- **Alcance de la auditoría**: en el detalle se registran uno o varios macrotemas, cada uno con sus alcances en viñetas; se pueden editar, ordenar y eliminar mientras la auditoría está en borrador. Al final siempre aparece el macrotema fijo «En la validación de aspectos generales, se tendrá en cuenta:», con el nombre de la auditoría insertado automáticamente. Su texto está en `backend/app/permisos.py` (`ASPECTOS_GENERALES`). Todo esto se lleva a la sección Alcance del informe en Word.
- **Papeles de trabajo (AP.PT.Ax)**: son documentos independientes del informe. En el detalle de la auditoría se crean con *Crear papel de trabajo*: la referencia (AP.PT.Ax) se indica al crearlo, no se puede repetir en la auditoría ni cambiar después; el nombre se elige de la lista de macrotemas del alcance (si se renombra el macrotema, los papeles abiertos toman el nuevo nombre, y un macrotema con papeles no se puede eliminar); el auditor que elaboró puede ser uno o varios integrantes del equipo y se abren en su propia pantalla, que sigue el formato institucional: 1. Identificación de la auditoría, 2. Identificación del control (riesgos y objetivos de la prueba), 3. Definición de la prueba (detalle, información utilizada, trabajo realizado) y Conclusiones. Las secciones de texto admiten párrafos, subtítulos, listas (viñetas, flechas ➢ o números), tablas (se puede pegar un rango de Excel) e imágenes (con el botón o pegando una captura con Ctrl + V). Se guarda con el botón o con Ctrl + S; si otra persona guardó antes, Folio avisa en vez de sobrescribir. Cada papel se descarga en Word por separado (*Descargar papel de trabajo*), y el informe final se genera aparte (*Generar informe final*).
- **Cierre de los papeles de trabajo**: el Auditor Senior y el Auditor General (permiso *papeles.cerrar*) lo cierran al final, cuando están diligenciados todos los campos obligatorios; desde ese momento queda de solo lectura. Solo el Auditor General (permiso *papeles.reabrir*) puede reabrirlo, indicando el motivo, que queda en la bitácora.
- **Hallazgos**: nacen en las *Conclusiones* del papel de trabajo mientras está abierto y se numeran por papel (AP.PT.A2 → 2.1, 2.2…), igual que en el Word del papel. Se pueden corregir (incluidos sus planes de acción) o eliminar en cualquier estado de la auditoría, hasta que se registra la aprobación de los auditados.
- **Aprobación de los auditados**: cuando el Auditor General aprueba la versión final del informe y los auditados la aprueban por correo, el Auditor Senior o el General registra la fecha del correo en el detalle de la auditoría (permiso *informe.aprobacion_auditados*). Desde ese momento los hallazgos quedan bloqueados.
- **Imágenes de los papeles**: JPG, PNG, WEBP o GIF de hasta 5 MB. La API las vuelve a codificar (sin metadatos), las reduce a máximo 1800 px de ancho y las guarda en `PAPELES_DIR` con un nombre aleatorio; solo se entregan a quien tiene acceso a la auditoría. Las que se quitan del papel se borran al guardar. Para usar el logo institucional en el encabezado del Word, indique la ruta en `LOGO_DOCUMENTOS`.
- **Fotos de perfil (opcionales)**: en *Mi cuenta* o en *Administración → Usuarios*. Se aceptan JPG, PNG o WEBP de hasta 2 MB; la API vuelve a codificar la imagen como JPEG cuadrado de 400 px y la guarda en `FOTOS_DIR` (fuera de la carpeta web). Las fotos solo se entregan a usuarios con sesión.
- **Informe en Word**: incluye el cronograma y el equipo auditor como imágenes con el estilo de los formatos institucionales (en la aplicación se muestran con el diseño moderno).
- **Usuarios**: datos del auditor (nombre, cargo de la lista, teléfono), acceso (correo y contraseña temporal), rol, perfiles y estado. El usuario nuevo debe cambiar la contraseña temporal en su primer ingreso, y cualquiera puede cambiar la suya en *Mi cuenta*. Se puede exportar la lista de usuarios, roles y permisos a CSV.
- **Protecciones**: no se puede eliminar un rol o un perfil en uso, ni hacer un cambio que deje la aplicación sin nadie que administre usuarios y roles. Todos los cambios quedan en la bitácora.
- **Política de contraseñas**: mínimo 10 caracteres con mayúscula, minúscula, número y símbolo.

> Si ya tenía una base de datos de una versión anterior, bórrela (`backend\folio.db`) y ejecute de nuevo `python -m app.seed`: el modelo de datos cambió.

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

Las pruebas recorren el flujo completo (crear auditoría, registrar hallazgo, enviar a revisión, comentar, devolver, corregir, aprobar y descargar el informe) y verifican el aislamiento por perfiles, los permisos por rol, la administración de usuarios, roles y perfiles, la política y el cambio obligatorio de contraseña, el bloqueo de cuenta y las validaciones.

## Seguridad

- Contraseñas con bcrypt; sesiones con JWT de 30 minutos.
- El rol se consulta en la base de datos en cada solicitud: un cambio de rol aplica de inmediato.
- Autorización por permiso y por perfil en cada endpoint; la interfaz solo oculta botones, la API es la que decide.
- Bitácora de solo inserción (inicio y cierre de sesión, cambios, descargas) con IP.
- Validación estricta de entradas con Pydantic; consultas solo por ORM.
- Cabeceras de seguridad, CORS restringido y Swagger UI servido sin CDN externos.
- Secretos solo en variables de entorno (`.env` está en `.gitignore`).
- En la versión corporativa la autenticación se delega en Microsoft Entra ID.
