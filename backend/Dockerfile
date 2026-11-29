FROM python:3.12-slim

# Usuario sin privilegios (buena práctica de seguridad en contenedores)
RUN useradd --create-home folio
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
USER folio

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
