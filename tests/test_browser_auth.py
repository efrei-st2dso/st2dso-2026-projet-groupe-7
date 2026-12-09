import pytest

from portelune.app import create_app

TENANT = "11111111-1111-4111-8111-111111111111"
CLIENT = "33333333-3333-4333-8333-333333333333"
AGENT = "22222222-2222-4222-8222-222222222222"


def production_client(monkeypatch):
    config = {
        "STORAGE_ACCOUNT_URL": "https://synthetic.invalid",
        "MANAGED_IDENTITY_CLIENT_ID": CLIENT,
        "ENTRA_TENANT_ID": TENANT,
        "ENTRA_AUDIENCE": CLIENT,
        "ENTRA_CLIENT_ID": CLIENT,
        "AGENT_OBJECT_IDS": AGENT,
    }
    for key, value in config.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr("portelune.app.BlobStore", lambda *_: object())
    return create_app({"PRODUCTION": True}).test_client()


def test_production_uses_microsoft_login_without_manual_token(monkeypatch):
    client = production_client(monkeypatch)
    page = client.get("/").text
    assert 'id="signin"' in page
    assert 'id="access"' not in page
    config = client.get("/auth/config").json
    assert config == {
        "mode": "entra",
        "clientId": CLIENT,
        "authority": f"https://login.microsoftonline.com/{TENANT}",
        "scope": f"api://{CLIENT}/access_as_agent",
    }
    assert AGENT not in str(config)
    assert "STORAGE_ACCOUNT_URL" not in str(config)


def test_local_synthetic_mode_is_distinct(vault):
    client, _, _ = vault
    assert client.get("/auth/config").json == {"mode": "synthetic-local"}
    assert 'id="access"' in client.get("/").text
    assert 'id="signin"' not in client.get("/").text


def test_callback_bridge_is_same_origin_and_never_renders_query_tokens(vault):
    client, _, _ = vault
    response = client.get("/auth/callback?code=private-auth-code&state=private-state")
    assert response.status_code == 200
    assert "private-auth-code" not in response.text
    assert "private-state" not in response.text
    assert response.headers["X-Frame-Options"] == "SAMEORIGIN"
    assert "frame-ancestors 'self'" in response.headers["Content-Security-Policy"]
    assert "frame-ancestors 'none'" in client.get("/").headers["Content-Security-Policy"]
    assert response.headers["Cache-Control"] == "no-store"


def test_missing_browser_client_fails_closed(monkeypatch):
    production_client(monkeypatch)
    monkeypatch.delenv("ENTRA_CLIENT_ID")
    with pytest.raises(RuntimeError, match="incomplete"):
        create_app({"PRODUCTION": True})
