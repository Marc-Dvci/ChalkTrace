FROM node:24-alpine AS web-build
WORKDIR /src/apps/web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci
COPY apps/web ./
RUN npm run build

FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CHALKTRACE_HOST=0.0.0.0 \
    CHALKTRACE_PORT=7777 \
    CHALKTRACE_ENVIRONMENT=production
WORKDIR /app
COPY pyproject.toml requirements.lock README.md LICENSE ./
COPY chalktrace ./chalktrace
COPY apps/web/index.html ./apps/web/index.html
COPY apps/web/public ./apps/web/public
COPY apps/web/src ./apps/web/src
COPY tests/unit/test_physics_domain.py ./tests/unit/test_physics_domain.py
COPY scripts/browser_layout_audit.mjs ./scripts/browser_layout_audit.mjs
RUN pip install --no-cache-dir --require-hashes -r requirements.lock
COPY --from=web-build /src/apps/web/dist ./apps/web/dist
COPY sample_course ./sample_course
RUN useradd --create-home --uid 10001 chalktrace \
    && mkdir -p /app/.chalktrace \
    && chown -R chalktrace:chalktrace /app
USER chalktrace
EXPOSE 7777
HEALTHCHECK --interval=20s --timeout=3s --retries=3 CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:7777/health', timeout=2)"]
CMD ["uvicorn", "chalktrace.api.app:app", "--host", "0.0.0.0", "--port", "7777"]
