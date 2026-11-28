# BookWise AI : image unique (API + frontend) pour un hÃ©bergeur gratuit.
#
# Les donnÃ©es (catalogue, artefacts M3 compacts, graine du cache de
# couvertures) ne sont PAS dans le dÃ©pÃ´t. Deux faÃ§ons de les fournir :
#   1. build local : placer le contenu de cloud-data/ (voir
#      scripts/package_cloud_data.ps1) dans le contexte de build ;
#   2. build distant : --build-arg DATA_URL=https://... --build-arg DATA_SHA256=...
# Aucune donnÃ©e ne doit Ãªtre publiÃ©e avant confirmation des droits
# (docs/CLOUD_HOSTING.md).

# ---------- 1. frontend ----------
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
# Profils conservÃ©s dans le navigateur : aucun Ã©tat sur le serveur.
ENV VITE_PROFILE_STORAGE=browser
RUN npm run build

# ---------- 2. donnÃ©es ----------
FROM python:3.11-slim AS data
ARG DATA_URL=""
ARG DATA_SHA256=""
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /data
COPY cloud-data/ /data/
RUN if [ -n "$DATA_URL" ]; then \
      curl -fsSL "$DATA_URL" -o bookwise-data.tar.gz \
      && echo "$DATA_SHA256  bookwise-data.tar.gz" | sha256sum -c - \
      && tar -xzf bookwise-data.tar.gz && rm bookwise-data.tar.gz; \
    fi \
    && test -f books.db && test -d m3_engine_compact

# ---------- 3. exÃ©cution ----------
FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HEAVY_CONCURRENCY=2 HEAVY_QUEUE_MAX=8 HEAVY_TIMEOUT_S=90 \
    MALLOC_ARENA_MAX=2 \
    BOOKWISE_ENV=production     TRUST_PROXY=1     RATE_LIMIT_PER_MIN=300     RATE_LIMIT_EXPENSIVE_PER_MIN=120     PROFILE_STORAGE=browser \
    M3_ENGINE_DIR=/app/models/m3_engine_compact \
    BOOKWISE_STATIC_DIR=/app/static \
    COVERS_DB_PATH=/tmp/covers.db \
    APP_DB_PATH=/tmp/app.db
WORKDIR /app
COPY requirements-deploy.txt ./
RUN pip install --no-cache-dir -r requirements-deploy.txt
COPY backend/app backend/app
COPY --from=data /data/m3_engine_compact models/m3_engine_compact
COPY --from=data /data/books.db backend/data/books.db
COPY --from=data /data/covers_seed.db /app/covers_seed.db
COPY --from=web /web/dist /app/static
RUN useradd -m -u 1000 user && chown -R user /app
USER user
EXPOSE 10000
# Le cache de couvertures dÃ©marre depuis la graine (couvertures validÃ©es).
CMD ["sh", "-c", "cp -n /app/covers_seed.db /tmp/covers.db 2>/dev/null; exec uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-10000} --no-server-header"]
