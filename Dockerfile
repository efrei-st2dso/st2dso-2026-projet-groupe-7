# Base index digest verified from Docker Hub; updates are reviewed through Dependabot.
FROM python:3.12-alpine@sha256:f78d4aeebc7903c6a445e7480e2d765dc0f67e6d235564e66f1f556172e60612
ARG BUILD_COMMIT=unbuilt
ARG BUILD_RUN_URL=unbuilt
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORTELUNE_ENV=production \
    BUILD_COMMIT=${BUILD_COMMIT} BUILD_RUN_URL=${BUILD_RUN_URL}
LABEL org.opencontainers.image.revision=${BUILD_COMMIT} org.opencontainers.image.source="https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7"
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir --only-binary=:all: --require-hashes -r requirements.txt \
    && addgroup -g 10001 app && adduser -D -H -u 10001 -G app app
COPY --chown=10001:10001 portelune ./portelune
USER 10001:10001
EXPOSE 8000
CMD ["gunicorn", "--bind=0.0.0.0:8000", "--workers=2", "--threads=4", "--timeout=30", "--access-logfile=/dev/null", "portelune.app:create_app()"]
