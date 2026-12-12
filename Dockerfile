# syntax=docker/dockerfile:1

# ---- stage 1: build the web app ----
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# ---- stage 2: API + built web app in one image ----
FROM python:3.12-slim AS app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CASEFILE_WEB_DIST=/app/web/dist \
    CASEFILE_STORE_CAPACITY=256
WORKDIR /app
COPY pyproject.toml README.md ./
COPY engine/casefile engine/casefile
COPY api/casefile_api api/casefile_api
RUN pip install --no-cache-dir . && useradd --create-home casefile
COPY --from=web /web/dist /app/web/dist
USER casefile
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["uvicorn", "casefile_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
