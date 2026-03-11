# AutoCloud — Enterprise Cloud Automation Platform

AutoCloud is a production-grade, multi-cloud governance and self-service provisioning platform for regulated enterprises.

## Features

| Module | Description |
|--------|-------------|
| **IPAM Manager** | Full IP Address Management — CIDR planning, conflict detection, subnet lifecycle |
| **Self-Service Provisioning** | Form-driven cloud resource creation with Terraform generation |
| **Compliance Engine** | CIS, NIST 800-53, SOC 2, ISO 27001 compliance scoring |
| **CI/CD Pipeline Manager** | Policy-gated, approval-workflow pipelines |
| **Audit & Splunk** | Structured audit logging streamed to Splunk HEC |
| **OPA Policy Engine** | Fail-closed policy enforcement via OPA REST API |
| **Landing Zone Manager** | Multi-cloud landing zone provisioning |

## Tech Stack

### Backend
- **Python 3.12** + **FastAPI 0.111**
- **PostgreSQL 16** with SQLAlchemy async ORM
- **Redis** for caching and Celery task queue
- **OPA 0.65** for policy enforcement (REST API — no python client package needed)
- **Splunk HEC** for log streaming
- **HashiCorp Vault** for secret management

### Frontend
- **React 18** + **TypeScript** (Vite)
- **Redux Toolkit** for state management
- **Axios** with JWT interceptors and token refresh
- **Ant Design** + **React Bootstrap** for UI components

## OPA Client — Important Note

The original codebase referenced `opa-python-client` which does not exist on PyPI.
AutoCloud uses **direct httpx REST calls** to the OPA server's `/v1/data/` endpoint.
This is the correct and supported approach. See `app/services/opa_service.py`.

## Quick Start

```bash
# Start all services
docker-compose up -d

# Run DB migrations
docker-compose exec api alembic upgrade head

# Access the UI
open http://localhost:3000

# API docs (dev only)
open http://localhost:8000/api/docs
```

## Project Structure

```
autocloud/
├── app/
│   ├── api/v1/endpoints/
│   │   ├── auth.py
│   │   ├── landing_zones.py
│   │   ├── compliance.py
│   │   ├── ipam.py          ← NEW: IPAM Manager
│   │   └── provisioning.py  ← NEW: Self-Service Provisioning
│   ├── models/
│   │   ├── models.py        (existing)
│   │   ├── ipam_models.py   ← NEW
│   │   └── provisioning_models.py ← NEW
│   ├── services/
│   │   ├── opa_service.py   ← FIXED: REST API, no broken pip package
│   │   ├── splunk_service.py ← NEW: Splunk HEC streaming
│   │   ├── ipam_service.py  ← NEW: IPAM logic
│   │   └── provisioning_service.py ← NEW: Terraform generation
│   └── schemas/
│       ├── ipam_schemas.py  ← NEW
│       └── provisioning_schemas.py ← NEW
├── frontend/
│   └── src/
│       ├── services/        ← Axios service layer
│       ├── store/slices/    ← Redux Toolkit slices
│       ├── pages/           ← Feature pages
│       └── components/      ← Shared components
├── policies/autocloud/      ← OPA Rego policies
├── docker-compose.yml
└── requirements.txt         ← Fixed: no opa-python-client
```

## Compliance

- SOC 2 Type II controls implemented throughout
- CIS AWS 1.5 / CIS Azure 1.5 compliance in generated Terraform
- NIST 800-53 control annotations on all modules
- ISO 27001 A.12.4 audit logging
- PCI-DSS ready architecture

## Security Model

- JWT RS256 asymmetric signing (production) / HS256 (dev)
- MFA enforcement via TOTP (pyotp)
- OPA fail-closed: if OPA unreachable, all policy checks DENY
- Vault-backed secrets — credentials never stored in DB
- bcrypt(12) password hashing
- Immutable audit log (append-only table)
- Row-level security in PostgreSQL
