# Customer implementation plan

| Delivery slice | Work | Evidence |
|---|---|---|
| Ingestion and identity | Tenant model, API-key resolution, signed webhooks, idempotency | Security and webhook tests |
| Decision and control | Rules, optional LLM triage, allow-list, approval state machine | Classifier and workflow tests |
| Operator experience | Dashboard, audit history, metrics, API docs | Browser demo and API tests |
| Deployment quality | Docker, PostgreSQL Compose, lint, CI, runbook | GitHub Actions |

## Customer deployment sequence

1. **Discovery:** identify operators, source systems, event contracts, write boundaries, SLAs, and measurable outcomes.
2. **Contract mapping:** define event schemas and build sanitized fixtures.
3. **Sandbox integration:** provision scoped credentials and verify signatures, retries, and duplicate delivery.
4. **Shadow mode:** compare recommendations with operator decisions and measure precision/false positives.
5. **Controlled rollout:** enable approval-gated actions for one team or event type.
6. **Operational handoff:** dashboards, runbooks, alert thresholds, incident ownership, and adoption review.
