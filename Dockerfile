FROM node:24-bookworm-slim AS frontend
WORKDIR /build
COPY src/frontend/package*.json ./
RUN npm ci
COPY src/frontend/ ./
RUN npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    IMAGEIO_FFMPEG_EXE=/usr/bin/ffmpeg \
    DATABASE_FILE=/data/video_generator.db \
    MEDIA_DIR=/data/media \
    PORT=8000
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY src/backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --system --create-home appuser \
    && install -d -o appuser -g appuser /data
COPY src/backend/app ./src/backend/app
COPY --from=frontend /build/dist ./src/frontend/dist
USER appuser
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn app.main:app --app-dir src/backend --host 0.0.0.0 --port \"${PORT}\""]
