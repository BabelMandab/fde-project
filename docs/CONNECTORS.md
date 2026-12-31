# Connector contract

## Inbound webhook

Provision an integration using POST /api/v1/integrations with JSON containing name and provider. The response includes an integration ID and one-time signing secret. Store it in the sender's secret manager. Do not put it in frontend code or commit it.

Send exact JSON body bytes to POST /api/v1/webhooks/{integration_id}.

Required headers:
- X-Webhook-Timestamp: Unix timestamp in seconds.
- X-Webhook-Signature: sha256={hex_digest}.
- X-Event-ID: stable provider event ID used for deduplication.
- X-Event-Type: namespaced event name such as ticket.created.

Signature calculation:
    message = timestamp.encode("ascii") + b"." + raw_body
    signature = "sha256=" + hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()

Repeated event IDs for one integration return duplicate: true.

## Event envelope

    {"event_type":"ticket.created","payload":{"subject":"Checkout unavailable"}}

Configured playbooks recognize ticket.created and invoice.overdue. Unknown types are retained and sent to manual review.

## Outbound connector interface

The DemoConnector is the only enabled implementation. It validates action identifiers and returns a simulated result. To integrate a real target system:

1. Implement an adapter with typed input/output contracts.
2. Use customer-approved OAuth/service identity with minimum scopes.
3. Store tenant credentials through a secrets manager.
4. Restrict outbound network destinations; never accept arbitrary URLs from event payloads.
5. Add retry, idempotency, timeout, circuit breaker, and dead-letter behavior.
6. Add contract tests against a sandbox tenant and redacted fixtures.
7. Run in shadow mode, then enable approval-gated execution.

No arbitrary-URL action is provided, avoiding an SSRF-prone execution primitive.
