#!/usr/bin/env bash
set -euo pipefail

COMPOSE_FILE="infrastructure/docker/docker-compose.prod.yml"

echo "Pulling latest base images and building PricePilot production containers..."
docker compose -f "${COMPOSE_FILE}" build --pull

echo "Running database migrations..."
docker compose -f "${COMPOSE_FILE}" run --rm backend alembic upgrade head

echo "Starting production stack..."
docker compose -f "${COMPOSE_FILE}" up -d --remove-orphans

echo "Deployment complete. Checking /health..."
curl -fsS http://localhost/health || true
