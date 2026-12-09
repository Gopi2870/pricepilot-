# PricePilot Deployment Guide

## 1. Local Development

```bash
cp .env.example .env
docker compose up -d postgres redis
```

Run backend (`http://localhost:8000`) and frontend (`http://localhost:5173`):

```bash
cd backend && uvicorn app.main:app --reload --port 8000
cd frontend && npm run dev
```

## 2. Production Docker Compose Stack

1. Configure `.env` with production `POSTGRES_PASSWORD`, `GRAFANA_ADMIN_PASSWORD`, `JWT_SECRET_KEY`, `APP_SECRET_KEY`, and `SIMULATED_DATA_MODE=false`.
2. Deploy with:

```bash
bash scripts/deploy_prod.sh
```

This builds containers, applies `alembic upgrade head`, starts PostgreSQL, Redis, FastAPI, Nginx SPA, Prometheus (`:9090`), and Grafana (`:3000`).

## 3. AWS Infrastructure (Terraform)

Modular Terraform definitions live in `infrastructure/aws/terraform/`:

```bash
cd infrastructure/aws/terraform
terraform init
terraform plan -var="backend_image=..." -var="frontend_image=..." -var="app_secrets_arn=..."
terraform apply
```

## 4. Database Backups

Run compressed `pg_dump` backups via:

```bash
BACKUP_DIR=/var/backups/pricepilot bash scripts/backup_db.sh
```
