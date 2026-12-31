def test_integration_secret_is_only_returned_at_creation(client, headers):
    created = client.post(
        "/api/v1/integrations",
        headers=headers,
        json={"name": "Customer CRM", "provider": "generic"},
    )
    assert created.status_code == 201
    result = created.json()
    assert result["signing_secret"]
    assert result["webhook_path"].startswith("/api/v1/webhooks/")

    listed = client.get("/api/v1/integrations", headers=headers)
    assert listed.status_code == 200
    integration = listed.json()["items"][0]
    assert integration["id"] == result["id"]
    assert "signing_secret" not in integration
