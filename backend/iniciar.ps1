# Arranca la API de Folio en http://localhost:8000 (Swagger en /docs)
# Uso, desde la carpeta backend:  .\iniciar.ps1
$env_file = if (Test-Path .env) { ".env" } else { ".env.example" }
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --env-file $env_file
