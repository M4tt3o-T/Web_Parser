# Usa una versione slim di Python per ridurre la dimensione base dell'immagine
FROM python:3.11-slim

# Imposta le variabili d'ambiente per ottimizzare Python in Docker
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Installiamo prima i requirements per sfruttare la cache di Docker
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Installiamo solamente Chromium e lasciamo che Playwright installi da solo le dipendenze di sistema corrette
RUN playwright install chromium
RUN playwright install-deps chromium

# Copiamo il codice sorgente e i file dati mantenendo la tua struttura
COPY backend/src/ /app/progetto/backend/src/
COPY gs_data/ /app/progetto/gs_data/
COPY domains.json /app/progetto/
COPY __init__.py /app/progetto/__init__.py

# Esponiamo la porta per FastAPI
EXPOSE 8003

# Comando di avvio
CMD ["uvicorn", "progetto.backend.src.server:app", "--host", "0.0.0.0", "--port", "8003"]