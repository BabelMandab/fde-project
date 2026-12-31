# Customer integration playbook

This playbook describes how to take a customer integration from discovery to a controlled production rollout.

## Stage 1 — Contract and sandbox

- Record the source and target system owners.
- Obtain API documentation, sandbox credentials, and a data-processing approval.
- Agree event type names, payload schema, stable event ID, retry semantics, and rate limits.
- Store sanitized fixtures under tests/fixtures; never commit customer secrets or raw production data.
- Verify signature generation against the sender's implementation.

**Exit:** contract tests cover valid, malformed, duplicate, expired-signature, and unauthorized events.

## Stage 2 — Shadow mode

- Ingest events but keep external writes disabled.
- Compare classifications with operator decisions.
- Track precision by event class, false-positive rate, abstention/manual-review rate, and p95 processing latency.
- Review low-confidence and disagreement samples with the customer.
- Update mappings and playbooks through code review.

**Exit:** business owner accepts the measured quality and known failure modes for the scoped workflow.

## Stage 3 — Controlled execution

- Enable one event type and one target action at a time.
- Require human approval for irreversible or customer-impacting writes.
- Use provider idempotency keys and explicit timeouts.
- Restrict outbound egress to approved provider hosts.
- Add alerting for queue age, failed connector calls, approval backlog, and retry exhaustion.
- Test the disable/rollback switch with the operator.

**Exit:** production owner signs off on monitoring, support ownership, rollback, and runbook.

## Stage 4 — Handoff and expansion

- Train operators using real exception scenarios and the audit trail.
- Share system context, data flows, connector scopes, known limitations, and incident procedures.
- Review the agreed outcome metric after the observation window.
- Expand to the next workflow only after the first one is stable.

## Connector implementation checklist

- [ ] Typed request and response models
- [ ] Customer-specific auth implementation and least-privilege scopes
- [ ] Secret storage and rotation plan
- [ ] Idempotency key and duplicate behavior
- [ ] Bounded retries with backoff and dead-letter handling
- [ ] Timeout and circuit-breaker policy
- [ ] Outbound host allow-list
- [ ] Redaction and data minimization
- [ ] Sandbox contract tests and sanitized fixtures
- [ ] Shadow-mode evaluation and rollback switch
