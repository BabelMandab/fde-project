# Operations runbook

## Local startup

1. Copy .env.example to .env.
2. Set FDE_BOOTSTRAP_API_KEY to a high-entropy secret.
3. Install dependencies and run uvicorn app.main:app --reload.
4. Check /health/live, then /health/ready.
5. Open the dashboard and authenticate with the workspace API key.

## Docker deployment

Run docker compose up --build -d. Inspect docker compose ps and docker compose logs -f api. PostgreSQL data is stored in relayops_data.

## Common incidents

### Readiness fails
- Check PostgreSQL health and DATABASE_URL.
- Confirm the DB user has schema creation privileges during initial bootstrap.
- Inspect logs and the request ID in X-Request-ID.

### Webhook returns 401
- Confirm timestamp is Unix seconds and within configured skew.
- Sign exact raw bytes, not re-serialized JSON.
- Check secret rotation and newline/whitespace differences.

### Duplicate event response
- Expected for provider retries with the same integration and event ID.
- Inspect the existing event and workflow; do not create new provider IDs to bypass idempotency.

### Model triage falls back to rules
- Check LLM_PROVIDER, LLM_BASE_URL, LLM_API_KEY, and LLM_MODEL.
- Inspect provider availability and JSON response shape.
- Fallback is safer than blocking intake.

## Production checklist

- [ ] SSO/OIDC and role-based access control
- [ ] Managed secrets and credential rotation
- [ ] Durable queue with atomic claiming and dead-letter handling
- [ ] Distributed rate limits and centralized observability
- [ ] TLS termination, WAF/API gateway, and network egress controls
- [ ] Backups, restore drills, retention, and deletion policies
- [ ] Load, chaos, security, and connector contract tests
- [ ] Customer privacy, compliance, and incident response review
