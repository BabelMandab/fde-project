# RelayOps — Enterprise Integration & AI Workflow Platform

RelayOps is a production-minded reference implementation for deploying AI-assisted operational workflows into enterprise environments. It accepts signed customer-system webhooks, normalizes and deduplicates events, applies deterministic or model-assisted triage, routes sensitive actions through human approval, and exposes tenant-scoped operational visibility.

> **Scope:** This repository is an implementation-ready portfolio system with a working local demo. The bundled connector is a simulator; no live CRM, ticketing, ERP, or customer data is contacted by default. Complete the environment-specific connector and security review before production deployment.

## Why this is an FDE project

A Forward Deployed Engineer has to turn an ambiguous customer problem into a reliable system that works inside the customer's environment. RelayOps demonstrates that delivery loop:

- **Discovery and contracts:** versioned event schemas, integration configuration, provider mapping, and explicit failure states.
- **Systems integration:** signed inbound webhooks, idempotency, tenant-scoped APIs, and a connector boundary.
- **Applied AI:** optional OpenAI-compatible structured triage with deterministic fallback and no autonomous write access.
- **Operational delivery:** approvals, audit records, health endpoints, structured logs, container deployment, CI, and a runbook.
- **Customer outcomes:** a dashboard that shows event throughput, triage decisions, pending approvals, and failures.

## Architecture

```text
Customer System
   |  HTTPS webhook + timestamp + HMAC signature
   v
FastAPI Ingress ----> Signature / replay checks
   |                         |
   |                         v
   +----> Idempotent Event Store (PostgreSQL)
                    |
                    v
             Triage Service
             /           \
       Rule engine    Optional LLM
             \           /
                    |
             Policy Gate
                    |
           Human Approval Queue
                    |
             Demo Connector
                    |
          Audit Log + Dashboard
```

See [architecture](docs/ARCHITECTURE.md), [connector contract](docs/CONNECTORS.md), [customer discovery brief](docs/CUSTOMER_DISCOVERY.md), [integration playbook](docs/INTEGRATION_PLAYBOOK.md), [success metrics](docs/SUCCESS_METRICS.md), [threat model](docs/THREAT_MODEL.md), and [runbook](docs/RUNBOOK.md).

## What works

- Multi-tenant API-key authentication with hashed key storage and tenant-scoped queries.
- HMAC-SHA256 webhook verification with timestamp freshness checks.
- Idempotent event ingestion using provider event IDs.
- Event triage for support tickets, overdue invoices, and unknown event types.
- Optional OpenAI-compatible JSON triage; deterministic rules remain the fallback.
- Explicit approval gate for high-impact actions; AI output cannot execute writes.
- Workflow state transitions and append-only audit records.
- Dashboard, health/readiness endpoints, request correlation IDs, basic process metrics, and readiness checks.
- Docker Compose, automated tests, linting, and CI.

## Quick start

Requirements: Python 3.11+ and Docker (optional for the database).

### 1. Configure

```bash
cp .env.example .env
```

Set a long random value for `FDE_BOOTSTRAP_API_KEY`. Keep the key private. The local demo uses SQLite by default; Docker Compose uses PostgreSQL.

### 2. Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
set -a && source .env && set +a
uvicorn app.main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000), enter the API key from `.env`, and create a demo event. API documentation is at `/docs`.

### 3. Run with Docker

```bash
docker compose up --build
```

The API is available on port 8000. Compose provisions PostgreSQL and configures the API using values from `.env`.

### 4. Verify

```bash
make check
# or
pytest -q
ruff check .
```

## Demo workflow

1. Create a tenant-scoped event using the dashboard or `POST /api/v1/demo/events`.
2. RelayOps stores the event and runs triage.
3. The triage result includes a category, confidence, rationale, recommended action, and approval requirement.
4. High-impact actions remain pending until a human approves them.
5. Every state transition is written to the audit log.

For external webhook senders, create an integration through POST /api/v1/integrations and save its one-time signing secret, then sign the exact request bytes using the documented timestamped HMAC format in [CONNECTORS.md](docs/CONNECTORS.md).

## API surface

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health/live` | Process liveness |
| GET | `/health/ready` | Database readiness |
| GET | `/api/v1/dashboard` | Tenant dashboard summary |
| GET | `/api/v1/events` | Tenant event history |
| POST | `/api/v1/demo/events` | Create and process a demo event |
| GET | `/api/v1/workflow-runs` | Workflow history |
| POST | `/api/v1/workflow-runs/{id}/approve` | Approve a gated recommendation |
| POST | `/api/v1/webhooks/{integration_id}` | Signed customer webhook |

All `/api/v1` management routes require `X-API-Key`. Webhook routes authenticate using the integration's HMAC secret. OpenAPI is available at `/docs`.

## AI safety and deployment boundaries

The model is an advisor, not an operator. Its response is schema-validated, confidence-bounded, and mapped to a small set of allowed action identifiers. The policy layer independently decides whether approval is required. The current demo connector records a simulated action; it does not call a real customer system.

Before a production rollout, add the customer's identity provider, secrets manager, network egress policy, connector-specific OAuth scopes, distributed rate limiting, centralized tracing/metrics, backup and restore testing, data retention controls, and a formal threat-model review. Do not expose the demo API key or webhook secret in a browser bundle or client-side application.

## Repository layout

```text
app/
  api/             Versioned API routes
  services/        Triage, workflow policy, connector boundary
  static/          Browser dashboard
  config.py        Environment configuration
  db.py            SQLAlchemy engine and session factory
  models.py        Tenant, integration, event, workflow, audit models
  security.py      API-key hashing and webhook signature verification
  worker.py        CLI for pending-event processing
tests/             API, security, isolation, and workflow tests
docs/              Architecture, connector contract, threat model, runbook
```

## Product extension path

The next customer-specific step is to implement a connector adapter against the target CRM/ticketing/ERP API, map its event contract, provision scoped credentials, and run a shadow-mode evaluation on sanitized customer events before enabling approvals or execution.

## License

MIT. See [LICENSE](LICENSE).
