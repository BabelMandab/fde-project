# Threat model

## Assets

Tenant event payloads, integration signing secrets, API keys, workflow decisions, customer metadata, and audit history.

| Threat | Current control | Production follow-up |
|---|---|---|
| Cross-tenant access | Tenant resolved from hashed API key; tenant filters | SSO, RBAC, row-level security, negative tests |
| Forged webhook | HMAC over timestamp + exact raw body | Secret rotation and network policy |
| Replay / duplicates | Timestamp window and provider event ID uniqueness | Durable idempotency and retry contract |
| Prompt injection | Payload treated as untrusted data | Adversarial evaluation and data minimization |
| Model invents action | Validated schema and allow-listed actions | Model gateway and policy-as-code |
| Autonomous write | Approval gate; demo connector only | Per-action approval matrix |
| Secret exposure | API key hashed; integration secret returned once | KMS/Vault, rotation, secret scanning |
| Denial of service | Webhook body size limit | Gateway limits and distributed rate limiting |
| Sensitive logs | Request bodies are not logged | Central redaction and retention policy |
| SSRF | No arbitrary URL execution | Egress allow-list for reviewed connectors |

## Known limitations

API keys are a workspace credential, not a full enterprise identity model. Metrics are process-local. The worker example is not a distributed queue. The demo connector performs no real external writes. Attachment scanning and customer-specific data retention are not implemented. Application tenant filtering needs further validation before real customer data is used.

This is a starting threat model, not a certification or substitute for customer security review.
