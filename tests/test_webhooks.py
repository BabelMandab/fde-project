import json
import time

from app.models import Integration, Tenant
from app.security import sign_webhook


def make_integration(application):
    session = application.state.session_factory()
    tenant = session.query(Tenant).first()
    integration = Integration(
        tenant_id=tenant.id, name="Test CRM", provider="generic",
        signing_secret="test-webhook-secret",
    )
    session.add(integration)
    session.commit()
    integration_id = integration.id
    session.close()
    return integration_id


def test_webhook_ingestion_is_signed_and_idempotent(client, app):
    integration_id = make_integration(app[0])
    body = json.dumps({"subject": "A customer request"}).encode()
    timestamp = str(int(time.time()))
    headers = {
        "X-Webhook-Timestamp": timestamp,
        "X-Webhook-Signature": sign_webhook("test-webhook-secret", timestamp, body),
        "X-Event-ID": "evt-unique-1", "X-Event-Type": "ticket.created",
        "Content-Type": "application/json",
    }
    first = client.post(f"/api/v1/webhooks/{integration_id}", content=body, headers=headers)
    second = client.post(f"/api/v1/webhooks/{integration_id}", content=body, headers=headers)
    assert first.status_code == 202
    assert second.status_code == 202
    assert second.json()["duplicate"] is True


def test_webhook_rejects_invalid_signature(client, app):
    integration_id = make_integration(app[0])
    response = client.post(
        f"/api/v1/webhooks/{integration_id}", content=b'{"ok":true}',
        headers={
            "X-Webhook-Timestamp": str(int(time.time())),
            "X-Webhook-Signature": "sha256=invalid",
            "X-Event-ID": "evt-invalid", "X-Event-Type": "ticket.created",
        },
    )
    assert response.status_code == 401


def test_webhook_rejects_reused_event_id_with_different_payload(client, app):
    integration_id = make_integration(app[0])
    timestamp = str(int(time.time()))
    first_body = json.dumps({"subject": "Original ticket"}).encode()
    first_headers = {
        "X-Webhook-Timestamp": timestamp,
        "X-Webhook-Signature": sign_webhook("test-webhook-secret", timestamp, first_body),
        "X-Event-ID": "evt-payload-conflict", "X-Event-Type": "ticket.created",
        "Content-Type": "application/json",
    }
    first = client.post(
        f"/api/v1/webhooks/{integration_id}", content=first_body, headers=first_headers
    )
    assert first.status_code == 202

    changed_body = json.dumps({"subject": "Changed ticket"}).encode()
    changed_headers = {
        **first_headers,
        "X-Webhook-Signature": sign_webhook("test-webhook-secret", timestamp, changed_body),
    }
    changed = client.post(
        f"/api/v1/webhooks/{integration_id}", content=changed_body, headers=changed_headers
    )
    assert changed.status_code == 409
    assert "different event type or payload" in changed.json()["detail"]
