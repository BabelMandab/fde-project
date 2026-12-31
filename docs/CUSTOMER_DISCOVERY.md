# Customer discovery brief

Use this brief before selecting the first production workflow. The goal is to understand the operator's actual work, source-system constraints, and the cost of an incorrect action before choosing an integration pattern.

## Stakeholders

- **Business owner:** owns the outcome, workflow policy, and escalation path.
- **Front-line operator:** knows the current process, exceptions, and manual workarounds.
- **System owner:** controls CRM, ticketing, ERP, or billing APIs and sandbox access.
- **Security / IT:** approves identity, secrets, network paths, retention, and deployment.
- **Support / on-call:** owns production incidents, alerts, and operational handoff.

## Discovery questions

### Workflow and value
1. What event starts the process, and which system is authoritative?
2. Who acts on it today? Which steps are repetitive, delayed, or error-prone?
3. What is the measurable baseline: handling time, backlog age, missed SLA rate, or rework?
4. Which event types and customer segments are in scope for the first release?
5. What must never happen automatically?

### Integration and data
1. Which API/webhook version is available? Is a sandbox tenant available?
2. How are event IDs, retries, ordering, pagination, and rate limits defined?
3. Which fields are sensitive, and can the customer provide sanitized fixtures?
4. How are OAuth scopes, service identities, signing keys, and rotations managed?
5. What are the expected traffic volume, burst profile, payload size, and delivery SLA?

### Operations and governance
1. Who approves a high-impact recommendation, and what is the escalation SLA?
2. What audit trail is required to reconstruct a decision?
3. What are the availability, recovery, and data-retention requirements?
4. Who receives alerts and owns the first response?
5. What evidence is required before enabling live actions?

## First-workflow definition

Complete this before implementation:

| Field | Decision |
|---|---|
| Business owner | Named role / team |
| Source system | System and API owner |
| Trigger event | Versioned event type |
| Target system | System and API owner |
| Read/write scope | Exact endpoints and OAuth scopes |
| Data classification | Approved fields and redactions |
| Human approval | Required roles and escalation |
| Success metric | Baseline, target and observation window |
| Failure behavior | Retry, manual queue, escalation |
| Rollback | Disable switch and owner |

## Discovery exit criteria

Do not start the production connector until the event contract, source of truth, data classification, owner for approvals, non-goals, and success metric are agreed. A sandbox credential and representative sanitized fixtures are required for integration validation.
