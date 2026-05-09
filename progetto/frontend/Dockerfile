# Usiamo la versione slim per ridurre drasticamente il peso dell'immagine
FROM python:3.11-slim

# Impostiamo le variabili d'ambiente per l'ottimizzazione di Python in Docker
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Copiamo prima i requirements per sfruttare la cache dei layer di Docker.
# Li mettiamo direttamente nella directory di lavoro corrente (.)
COPY frontend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiamo il codice sorgente e i template mantenendo la struttura del modulo
COPY frontend/templates/ /app/progetto/frontend/templates/
COPY frontend/src/ /app/progetto/frontend/src/
COPY __init__.py /app/progetto/__init__.py

# Esponiamo la porta 8004 su cui girerà il frontend
EXPOSE 8004

# Comando di avvio per il server web
CMD ["uvicorn", "progetto.frontend.src.frontend:app", "--host", "0.0.0.0", "--port", "8004"]