FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORTAL_DB=/data/portal.db BACKUP_DIR=/data/backups
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY portal ./portal
COPY config ./config
COPY docs ./docs
RUN useradd --create-home --uid 1000 portal && mkdir -p /data && chown -R portal:portal /data /app/config
USER portal
EXPOSE 8000
CMD ["gunicorn", "--workers", "3", "--bind", "0.0.0.0:8000", "--access-logfile", "-", "portal.web:create_app()"]
