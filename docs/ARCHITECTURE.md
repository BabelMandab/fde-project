# Architecture and delivery model

RelayOps separates the untrusted customer event boundary, tenant-aware persistence, decision logic, policy gate, and connector adapter.

1. **Ingress:** FastAPI validates payload size and shape. Signed webhooks use HMAC-SHA256 and a bounded timestamp window.
2. **Identity:** API keys are hashed before storage. Each management request resolves to one tenant; queries are tenant-filtered.
3. **Event store:** Provider event IDs are unique per integration. Duplicate delivery returns the original event.
4. **Decision service:** Rules are the default; an OpenAI-compatible endpoint is optional. Model output is schema-validated.
5. **Policy gate:** Sensitive actions require human approval regardless of model confidence. The model cannot call a connector.
6. **Execution boundary:** The included demo connector produces a simulated result and makes no outbound call.
7. **Audit and operations:** State transitions append audit entries; health endpoints and basic process metrics support deployment checks.

## Data flow

The provider signs exact raw request bytes with a timestamp. RelayOps verifies the signature before parsing and persists the event. The workflow service classifies the normalized event, applies policy, and creates a workflow run. Approval changes run state and sends the action to the demo connector. Transitions are tenant-scoped and auditable.

## State model

- Event: pending → processed.
- Workflow: pending_approval → completed.
- Unknown event types are retained and routed to queue_for_manual_review.

## Deployment topology

Local mode uses SQLite and one API process. Docker Compose uses PostgreSQL. The worker command processes pending events in a single-worker setup. For horizontal scaling, replace polling with a durable queue and atomic event claiming (SQS, Pub/Sub, or Redis Streams), and use shared rate limits/locks.

A single service and relational database are sufficient to validate the customer workflow. Production rollout still requires customer-specific identity, secret management, network controls, backups, alerting, and load/security validation.
