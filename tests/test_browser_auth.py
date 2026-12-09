import pytest

from portelune.app import create_app

CLIENT = "synthetic-client-id"
ORIGIN = "https://projet-g7-portelune.wonderfulcliff-67725120.francecentral.azurecontainerapps.io"


def production_client(monkeypatch):
    config = {
        "STORAGE_ACCOUNT_URL": "https://synthetic.invalid",
        "MANAGED_IDENTITY_CLIENT_ID": "33333333-3333-4333-8333-333333333333",
        "GITHUB_OAUTH_CLIENT_ID": CLIENT,
        "GITHUB_AGENT_IDS": "[104194626,124362575]",
        "PUBLIC_ORIGIN": ORIGIN,
    }
    for key, value in config.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr("portelune.app.BlobStore", lambda *_: object())
    return create_app({"PRODUCTION": True}).test_client()


def test_production_uses_github_login_without_manual_token(monkeypatch):
    client = production_client(monkeypatch)
    page = client.get("/").text
    assert "Se connecter avec GitHub" in page
    assert 'id="access"' not in page
    assert "msal" not in page
    assert client.get("/auth/config").json == {"mode": "github-oauth", "session_seconds": 3600}
    assert "104194626" not in str(client.get("/auth/config").json)
    assert "frame-src 'none'" in client.get("/").headers["Content-Security-Policy"]


def test_local_synthetic_mode_is_distinct(vault):
    client, _, _ = vault
    assert client.get("/auth/config").json == {"mode": "synthetic-local"}
    assert 'id="access"' in client.get("/").text
    assert 'id="signin"' not in client.get("/").text
    assert client.post("/auth/device", json={}).status_code == 503


def test_missing_or_unexpected_browser_configuration_fails_closed(monkeypatch):
    production_client(monkeypatch)
    monkeypatch.delenv("GITHUB_OAUTH_CLIENT_ID")
    with pytest.raises(RuntimeError, match="incomplete"):
        create_app({"PRODUCTION": True})
    monkeypatch.setenv("GITHUB_OAUTH_CLIENT_ID", CLIENT)
    monkeypatch.setenv("PUBLIC_ORIGIN", "https://evil.example")
    with pytest.raises(RuntimeError, match="Unexpected production origin"):
        create_app({"PRODUCTION": True})


def test_api_contract_is_public_and_callback_cannot_authenticate(vault):
    client, _, _ = vault
    schema = client.get("/openapi.json")
    assert schema.status_code == 200 and schema.json["openapi"] == "3.0.3"
    assert "/api/cases" in schema.json["paths"]
    response = client.get("/auth/callback?code=private-unused-code&state=unused-state")
    assert response.status_code == 303 and response.headers["Location"] == "/"
    assert "private-unused-code" not in response.text
    assert client.get("/api/cases").status_code == 401
