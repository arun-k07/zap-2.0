# AutoCloud — Complete Setup Guide

## Quick Start (TL;DR)

```bash
git clone <repo>
cd autocloud
docker compose up --build
```

- **Frontend:** http://localhost:3000
- **API Docs:** http://localhost:8000/api/docs
- **Grafana:** http://localhost:3001 (admin / changeme)
- **Default login:** admin@autocloud.dev / AutoCloud@2024!

---

## Container Overview

| Container | Image | Port | Purpose |
|---|---|---|---|
| `autocloud-api` | Custom (Python 3.12) | 8000 | FastAPI backend — auth, IPAM, provisioning, compliance |
| `autocloud-ui` | node:20-alpine | 3000 | React/Vite frontend SPA |
| `autocloud-postgres` | postgres:16-alpine | 5433 | Primary relational database |
| `autocloud-redis` | redis:7-alpine | 6379 | Cache, rate-limiting, Celery broker |
| `autocloud-celery` | Custom (Python 3.12) | — | Background task worker |
| `autocloud-opa` | openpolicyagent/opa:0.65.0 | 8181 | Policy engine (OPA Rego) |
| `autocloud-prometheus` | prom/prometheus:v2.53.0 | 9090 | Metrics collection |
| `autocloud-grafana` | grafana/grafana:11.0.0 | 3001 | Metrics dashboards |

---

## Prerequisites

- Docker ≥ 24 and Docker Compose v2
- 4 GB free RAM (8 GB recommended)
- Ports 3000, 3001, 5433, 6379, 8000, 8181, 9090 free

---

## Step-by-Step Setup

### 1. Clone and enter the project

```bash
git clone <repository-url>
cd autocloud
```

### 2. Review environment configuration (optional)

All defaults work for development. To customise:

```bash
cp .env.example .env
# Edit .env as needed
```

**Important dev defaults (docker-compose.yml):**

| Variable | Default | Notes |
|---|---|---|
| `JWT_SECRET_KEY` | `dev-secret-change-in-production` | **Change in prod** |
| `JWT_ALGORITHM` | `HS256` | Use `RS256` in prod |
| `DATABASE_URL` | `postgresql+asyncpg://ac_user:changeme@postgres:5432/autocloud` | |
| `REDIS_URL` | `redis://:changeme@redis:6379/0` | |
| `SEED_ADMIN_EMAIL` | `admin@autocloud.dev` | Override to change default admin |
| `SEED_ADMIN_PASSWORD` | `AutoCloud@2024!` | **Change immediately after first login** |
| `MFA_REQUIRED` | `false` | Set `true` to enforce TOTP MFA |

### 3. Build and start all containers

```bash
docker compose up --build
```

This single command will:
1. Build the Python API image
2. Pull all other images
3. Start PostgreSQL and wait for it to be healthy
4. Start Redis and OPA
5. Run the DB seed script (creates tables, tenant, roles, admin user)
6. Start the FastAPI backend with hot-reload
7. Install npm packages and start the Vite dev server
8. Start Celery worker, Prometheus, and Grafana

**First run takes ~3–5 minutes** (npm install + Docker image builds).

### 4. Verify all containers are healthy

```bash
docker compose ps
```

All services should show `running` or `healthy`.

### 5. Access the application

| URL | Service | Credentials |
|---|---|---|
| http://localhost:3000 | Frontend | admin@autocloud.dev / AutoCloud@2024! |
| http://localhost:8000/api/docs | Swagger UI | Use login endpoint to get token |
| http://localhost:3001 | Grafana | admin / changeme |
| http://localhost:9090 | Prometheus | — |
| http://localhost:8181 | OPA | — |

---

## Docker Build & Run Reference

### Build only (no start)
```bash
docker compose build
```

### Start in detached mode
```bash
docker compose up -d
```

### View logs
```bash
docker compose logs -f api        # FastAPI logs
docker compose logs -f frontend   # Vite logs
docker compose logs -f postgres   # DB logs
```

### Stop all containers
```bash
docker compose down
```

### Stop and wipe all data (fresh start)
```bash
docker compose down -v
```

### Rebuild a single service
```bash
docker compose up --build api
```

---

## User Guide

### Logging In

1. Navigate to http://localhost:3000
2. Enter `admin@autocloud.dev` and `AutoCloud@2024!`
3. Click **Sign In**

If MFA is enabled (MFA_REQUIRED=true), you will be prompted for a 6-digit TOTP code after entering credentials.

### Dashboard

The dashboard shows:
- **Landing Zones** count
- **Compliance Score** (% passing controls)
- **Open Findings** (security issues requiring attention)
- **Active Resources** count
- **IP Utilization** donut chart (live from IPAM)
- **Pipeline Success Rate** (30-day rolling)
- **Recent Provisioning Requests** table

### IPAM Manager

Manage your cloud IP address space:

1. Go to **IPAM Manager** in the sidebar
2. **Register Block** — click the button to allocate a new CIDR block (e.g. `10.0.0.0/16`)
3. Fill in: CIDR, Name, Provider (AWS/Azure/GCP), Environment, Region
4. The system checks for CIDR conflicts automatically
5. **Conflict Checker** tab — check any CIDR for clashes before allocation

### Provision Resources

Self-service cloud resource provisioning with compliance guardrails:

1. Go to **Provision Resources**
2. Select a resource type (e.g. AWS VPC, EC2 Instance)
3. Fill in the dynamic form — each field includes:
   - **Help text** — what the field does
   - **Enterprise Guidance** — architectural best practices
   - **Compliance Hint** — relevant CIS/NIST control
4. Click **Preview Terraform** to see generated IaC before submitting
5. Click **Submit Request** — high-risk resources require approval

### Compliance

Compliance findings view:
- Filter by severity (Critical/High/Medium/Low)
- Filter by framework (CIS, NIST, SOC2, PCI)
- Suppress or remediate individual findings
- Executive summary report available

### Pipelines

View IaC pipeline execution history:
- Status (Success / Running / Awaiting Approval / Failed)
- Per-stage status (Secrets Scan → SAST → Policy → Plan → Apply)
- Change record linkage (ServiceNow CHG numbers)
- Approval workflow for production changes

---

## API Documentation

### Base URL
```
http://localhost:8000/api/v1
```

### Authentication

All endpoints (except `/auth/login` and `/auth/refresh`) require a Bearer token.

```bash
# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@autocloud.dev","password":"AutoCloud@2024!"}'

# Response includes access_token — use in subsequent requests:
curl http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer <access_token>"
```

### Auth Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/auth/login` | Authenticate with email + password (+ MFA code if enabled) |
| `POST` | `/auth/refresh` | Exchange refresh token for new token pair |
| `POST` | `/auth/logout` | Revoke current session |
| `GET` | `/auth/me` | Get current user profile |
| `POST` | `/auth/mfa/setup` | Begin TOTP MFA setup (returns QR URI) |
| `POST` | `/auth/mfa/verify` | Confirm TOTP code to activate MFA |
| `GET` | `/auth/sessions` | List active sessions |
| `DELETE` | `/auth/sessions/{id}` | Force-revoke a session |

### IPAM Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/ipam/blocks` | List all IP blocks (filter by provider/environment) |
| `POST` | `/ipam/blocks` | Register a new CIDR block |
| `POST` | `/ipam/blocks/{id}/subnets` | Allocate a subnet within a block |
| `GET` | `/ipam/blocks/{id}/subnets/suggest` | Auto-suggest available subnets |
| `GET` | `/ipam/conflict-check?cidr=X.X.X.X/X` | Check CIDR for conflicts |
| `GET` | `/ipam/utilization` | Overall IP address utilization stats |

### Provisioning Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/provisioning/resource-types` | List supported resource types |
| `GET` | `/provisioning/resource-types/{type}` | Get form schema for a resource type |
| `POST` | `/provisioning/preview` | Preview generated Terraform code |
| `POST` | `/provisioning/requests` | Submit a provisioning request |
| `POST` | `/provisioning/requests/{id}/approve` | Approve or reject a request |

### Compliance Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/compliance/score` | Overall compliance score and framework breakdown |
| `GET` | `/compliance/findings` | Paginated list of findings (filter by severity/framework) |
| `GET` | `/compliance/findings/{id}` | Single finding detail |
| `POST` | `/compliance/findings/{id}/suppress` | Suppress a finding with justification |
| `POST` | `/compliance/findings/{id}/remediate` | Trigger auto-remediation |
| `GET` | `/compliance/reports/executive` | Executive summary report |

### Landing Zone Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/landing-zones` | List all landing zones |
| `POST` | `/landing-zones` | Create a new landing zone |
| `GET` | `/landing-zones/{id}` | Get landing zone details |
| `POST` | `/landing-zones/{id}/drift-check` | Trigger drift detection |
| `POST` | `/landing-zones/{id}/compliance-assessment` | Run compliance scan |
| `DELETE` | `/landing-zones/{id}` | Decommission a landing zone |

### System Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/healthz` | Liveness probe |
| `GET` | `/readyz` | Readiness probe |
| `GET` | `/internal/metrics` | Prometheus metrics (internal only) |
| `GET` | `/api/docs` | Swagger UI (dev mode only) |
| `GET` | `/api/redoc` | ReDoc UI (dev mode only) |

---

## Troubleshooting

### Frontend can't reach the backend
The Vite dev server proxies `/api/*` requests to `http://api:8000` inside Docker. If you get network errors:
1. Ensure the `api` container is running: `docker compose ps api`
2. Check API logs: `docker compose logs api`
3. Verify the API is healthy: `curl http://localhost:8000/healthz`

### Login fails with "Invalid credentials"
- Ensure the seed script ran successfully: `docker compose logs api | grep seed`
- The default credentials are: `admin@autocloud.dev` / `AutoCloud@2024!`
- If needed, force re-seed: `docker compose down -v && docker compose up --build`

### Port conflicts
If ports 3000, 8000 etc. are in use, modify the `ports` mapping in `docker-compose.yml`:
```yaml
ports:
  - "3001:3000"   # host:container
```

### Reset everything
```bash
docker compose down -v    # Removes containers AND volumes (wipes DB)
docker compose up --build
```
