FROM python:3.13-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
# Librerías que WeasyPrint necesita para dibujar los PDF
RUN apt-get update && apt-get install -y --no-install-recommends \
      libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home --uid 1000 app
WORKDIR /srv
COPY requirements.txt .
RUN pip install -r requirements.txt

# Imagen para correr pruebas y linter: docker compose run --rm pruebas
FROM base AS pruebas
COPY requirements-dev.txt .
RUN pip install -r requirements-dev.txt
COPY pyproject.toml .
COPY app/ app/
USER app
CMD ["sh", "-c", "ruff check app && ruff format --check app && pytest"]

# Imagen de producción
FROM base AS produccion
COPY app/ app/
WORKDIR /srv/app
RUN SECRET_KEY=build python manage.py collectstatic --noinput -v0
COPY entrypoint.sh /entrypoint.sh
USER app
EXPOSE 8000
ENTRYPOINT ["/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "90", "--access-logfile", "-"]
