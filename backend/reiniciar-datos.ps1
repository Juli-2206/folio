# Borra la base de datos local y carga de nuevo los datos de demostración.
# Detenga la API (Ctrl + C) antes de ejecutarlo.
# Uso, desde la carpeta backend:  .\reiniciar-datos.ps1
if (Test-Path folio.db) { Remove-Item folio.db }
.venv\Scripts\python.exe -m app.seed
