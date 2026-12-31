def test_health_endpoints(client):
    assert client.get("/health/live").json() == {"status": "ok"}
    assert client.get("/health/ready").status_code == 200


def test_api_requires_key(client):
    assert client.get("/api/v1/dashboard").status_code == 401
    assert client.get("/api/v1/dashboard", headers={"X-API-Key": "wrong"}).status_code == 401


def test_demo_event_creates_workflow_and_audit(client, headers):
    response = client.post("/api/v1/demo/events", headers=headers, json={
        "event_type": "ticket.created",
        "payload": {"subject": "Production checkout is down", "description": "All users blocked"},
    })
    assert response.status_code == 201
    result = response.json()
    assert result["event"]["status"] == "processed"
    assert result["workflow"]["status"] == "pending_approval"
    assert result["workflow"]["decision"]["recommended_action"] == "create_support_task"
    assert client.get("/api/v1/audit", headers=headers).json()["items"]


def test_workflow_approval_is_audited(client, headers):
    created = client.post("/api/v1/demo/events", headers=headers, json={
        "event_type": "invoice.overdue", "payload": {"amount": 4500, "description": "Invoice due 20 days"},
    }).json()
    run_id = created["workflow"]["id"]
    approved = client.post(
        f"/api/v1/workflow-runs/{run_id}/approve", headers=headers,
        json={"note": "Reviewed by operations"},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "completed"
    assert approved.json()["execution_result"]["outcome"] == "simulated"
    assert client.post(
        f"/api/v1/workflow-runs/{run_id}/approve", headers=headers, json={}
    ).status_code == 409


def test_unknown_event_is_queued_for_manual_review(client, headers):
    response = client.post("/api/v1/demo/events", headers=headers, json={
        "event_type": "account.changed", "payload": {"customer_id": "cust-001"},
    })
    assert response.status_code == 201
    assert response.json()["workflow"]["status"] == "completed"
    assert response.json()["workflow"]["execution_result"]["action"] == "queue_for_manual_review"


def test_tenant_isolation(app):
    application, client = app
    from app.models import Tenant
    from app.security import hash_api_key
    session = application.state.session_factory()
    session.add(Tenant(name="Tenant Beta", api_key_hash=hash_api_key("test-key-beta")))
    session.commit()
    session.close()
    alpha = client.post("/api/v1/demo/events", headers={"X-API-Key": "test-key-alpha"}, json={
        "event_type": "account.changed", "payload": {"id": "alpha"},
    }).json()
    beta_headers = {"X-API-Key": "test-key-beta"}
    assert client.get("/api/v1/events", headers=beta_headers).json()["items"] == []
    assert client.get("/api/v1/workflow-runs", headers=beta_headers).json()["items"] == []
    assert client.get("/api/v1/dashboard", headers=beta_headers).json()["tenant"] == "Tenant Beta"
    assert client.post(
        f"/api/v1/workflow-runs/{alpha['workflow']['id']}/approve",
        headers=beta_headers, json={},
    ).status_code == 404
