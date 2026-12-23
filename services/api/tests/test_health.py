from fastapi.testclient import TestClient

from salsabil_api.main import app

client = TestClient(app)


def test_health_endpoint_is_available() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_integrations_are_explicitly_disconnected_by_default() -> None:
    response = client.get("/v1/status")
    assert response.status_code == 200
    body = response.json()
    assert body["integrations"]["gmail"] == "disconnected"
    assert body["integrations"]["phone"] == "disabled"
    assert body["capabilities"]["external_actions"] is False
    assert body["approval_required_for_external_actions"] is True
