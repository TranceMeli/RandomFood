FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# SQLite-Datei und Uploads liegen in /data (persistentes Volume, siehe docker-compose.yml)
ENV DATA_DIR=/data
EXPOSE 8000

# runserver liefert Hot Reload für die Entwicklung. Für Produktion durch gunicorn ersetzen.
# Mit SEED_DEMO=true werden beim Start (idempotent) die Demo-Daten eingespielt.
CMD ["sh", "-c", "python manage.py migrate --noinput && if [ \"$SEED_DEMO\" = \"true\" ]; then python manage.py seed_demo; fi && python manage.py runserver 0.0.0.0:8000"]
