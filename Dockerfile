FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# curl — healthcheck; pango + DejaVu — WeasyPrint (chek, hisobot PDF, o'zbek harflari bilan)
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
       libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

COPY requirements/ requirements/
RUN pip install --only-binary :all: -c requirements/constraints.txt -r requirements/prod.txt

RUN groupadd --system app && useradd --system --gid app --home-dir /app --no-create-home app
COPY --chown=app:app apps/ apps/
COPY --chown=app:app config/ config/
COPY --chown=app:app core/ core/
COPY --chown=app:app manage.py .
COPY --chown=app:app docker/ docker/
RUN mkdir -p /app/media && chown app:app /app/media

# Statik fayllar (admin, swagger) whitenoise orqali. Build paytida MB kerak emas.
RUN DJANGO_SETTINGS_MODULE=config.settings.prod \
    DJANGO_SECRET_KEY=build-only \
    DATABASE_URL=postgres://x:x@localhost:5432/x \
    python manage.py collectstatic --noinput

RUN chmod +x docker/entrypoint.sh

USER app

EXPOSE 8000
ENTRYPOINT ["docker/entrypoint.sh"]
CMD ["uvicorn", "config.asgi:application", "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--forwarded-allow-ips", "*"]
