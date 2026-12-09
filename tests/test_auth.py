import json
from types import SimpleNamespace
from unittest.mock import Mock
from urllib.error import URLError

import jwt
import pytest

from portelune.app import create_app
from portelune.auth import AuthFailure, GitHubProvider, GitHubSessions
from portelune.purge import purge
from portelune.storage import LocalStore

A, B, ESN = 104194626, 124362575, 125288108
ORIGIN = "https://projet-g7-portelune.wonderfulcliff-67725120.francecentral.azurecontainerapps.io"
HEADERS = {"Origin": ORIGIN, "X-Portelune-Request": "1"}


class Provider:
    def __init__(self):
        self.result = {"error": "authorization_pending"}
        self.identity = {"id": A, "type": "User"}
        self.calls = 0

    def start(self):
        return {
            "device_code": "private-device-code",
            "user_code": "ABCD-EFGH",
            "verification_uri": "https://github.com/login/device",
            "expires_in": 900,
            "interval": 5,
        }

    def poll(self, _code):
        self.calls += 1
        return self.result

    def user(self, _token):
        return self.identity

    def approve(self):
        self.result = {
            "access_token": "private-github-token",
            "refresh_token": "private-refresh-token",
            "scope": "",
            "token_type": "bearer",
        }


@pytest.fixture
def flow(tmp_path):
    now = [1_800_000_000.0]
    store = LocalStore(str(tmp_path / "flow.sqlite"))
    provider = Provider()
    service = GitHubSessions(store, provider, [A, B], lambda: now[0])
    app = create_app(
        {"TESTING": True, "PRODUCTION": False, "PUBLIC_ORIGIN": ORIGIN},
        store=store,
        verifier=service,
        oauth=service,
        clock=lambda: now[0],
    )
    return SimpleNamespace(
        now=now, store=store, provider=provider, service=service, client=app.test_client()
    )


def start(flow):
    response = flow.client.post("/auth/device", json={}, headers=HEADERS)
    assert response.status_code == 201
    assert "device_code" not in response.json
    return response.json["challenge"]


def poll(flow, challenge):
    return flow.client.post("/auth/device/poll", json={"challenge": challenge}, headers=HEADERS)


def login(flow):
    challenge = start(flow)
    flow.provider.approve()
    flow.now[0] += 5
    response = poll(flow, challenge)
    assert response.status_code == 200
    return response.json["session"]


def test_full_oauth_to_api_with_hashed_session_and_no_github_credential(flow, caplog):
    token = login(flow)
    header = {"Authorization": f"Bearer {token}"}
    response = flow.client.post("/api/cases", headers=header)
    assert response.status_code == 201
    metadata = json.loads(flow.store.get(f"metadata/{response.json['id']}.json")[0])
    assert metadata["owner"] == f"github:{A}"
    assert flow.client.get("/api/cases", headers=header).status_code == 200
    assert (
        flow.client.get(
            "/api/cases", headers={"Authorization": "Bearer private-github-token"}
        ).status_code
        == 401
    )
    for key in flow.store.keys("auth/"):
        raw = flow.store.get(key)[0]
        assert token.encode() not in raw and token not in key
        assert b"private-github-token" not in raw and b"private-refresh-token" not in raw
        assert b"private-device-code" not in raw
    for private in [token, "private-github-token", "private-refresh-token", "private-device-code"]:
        assert private not in caplog.text


@pytest.mark.parametrize(
    "identity", [{"id": ESN, "type": "User"}, {"id": 12, "type": "User"}, {"id": A, "type": "Bot"}]
)
def test_esn_unknown_and_machine_accounts_refused(flow, identity):
    challenge = start(flow)
    flow.provider.approve()
    flow.provider.identity = identity
    flow.now[0] += 5
    assert poll(flow, challenge).status_code == 403
    assert flow.store.keys("auth/sessions/") == []
    assert flow.store.keys("auth/challenges/") == []


def test_provider_pending_slowdown_and_local_poll_limit(flow):
    challenge = start(flow)
    assert poll(flow, challenge).status_code == 429
    assert flow.provider.calls == 0
    flow.now[0] += 5
    assert poll(flow, challenge).json == {"status": "pending", "interval": 5}
    flow.provider.result = {"error": "slow_down"}
    flow.now[0] += 5
    response = poll(flow, challenge)
    assert response.json["interval"] == 10
    assert poll(flow, challenge).headers["Retry-After"] == "10"


def test_expired_challenge_denial_and_replay(flow):
    challenge = start(flow)
    flow.now[0] += 900
    assert poll(flow, challenge).status_code == 401
    challenge = start(flow)
    flow.now[0] += 5
    flow.provider.result = {"error": "access_denied"}
    assert poll(flow, challenge).status_code == 401
    assert poll(flow, challenge).status_code == 401


def test_session_expiration_logout_and_agent_removal(flow):
    token = login(flow)
    assert flow.service(token) == f"github:{A}"
    flow.service.agents.remove(A)
    with pytest.raises(jwt.InvalidTokenError):
        flow.service(token)
    flow.service.agents.add(A)
    response = flow.client.post(
        "/auth/logout", headers={**HEADERS, "Authorization": f"Bearer {token}"}, json={}
    )
    assert response.status_code == 204
    with pytest.raises(jwt.InvalidTokenError):
        flow.service(token)
    token = login(flow)
    flow.now[0] += 3600
    with pytest.raises(jwt.InvalidTokenError):
        flow.service(token)


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Origin": ORIGIN},
        {**HEADERS, "Origin": "https://evil.example"},
        {**HEADERS, "Sec-Fetch-Site": "cross-site"},
    ],
)
def test_cross_origin_and_form_posts_rejected(flow, headers):
    assert flow.client.post("/auth/device", headers=headers, json={}).status_code == 403
    assert flow.client.post("/auth/device", headers=HEADERS, data={}).status_code == 403
    assert flow.provider.calls == 0


def test_overprivileged_github_token_and_forged_session_rejected(flow):
    challenge = start(flow)
    flow.provider.approve()
    flow.provider.result["scope"] = "repo"
    flow.now[0] += 5
    assert poll(flow, challenge).status_code == 403
    assert flow.store.keys("auth/sessions/") == []
    assert (
        flow.client.get("/api/cases", headers={"Authorization": "Bearer forged"}).status_code == 401
    )
    assert poll(flow, "../../documents").status_code == 401


def test_abandoned_auth_records_are_purged(flow):
    login(flow)
    start(flow)
    assert flow.store.keys("auth/")
    flow.now[0] += 3600
    assert purge(flow.store, flow.now[0]) == 0
    assert flow.store.keys("auth/") == []


def test_global_start_rate_limit(flow):
    for _ in range(30):
        start(flow)
    assert flow.client.post("/auth/device", headers=HEADERS, json={}).status_code == 429
    flow.now[0] += 600
    assert flow.client.post("/auth/device", headers=HEADERS, json={}).status_code == 201


def test_github_transport_fixed_endpoints_no_scopes_or_redirects():
    provider = GitHubProvider("synthetic-client-id")
    provider.request = Mock(return_value={})
    provider.start()
    provider.poll("private-device")
    provider.user("private-token")
    assert provider.request.call_args_list[0].args == (
        "https://github.com/login/device/code",
        {"client_id": "synthetic-client-id", "scope": ""},
    )
    assert (
        provider.request.call_args_list[1].args[1]["grant_type"]
        == "urn:ietf:params:oauth:grant-type:device_code"
    )
    assert provider.request.call_args_list[2].args == ("https://api.github.com/user",)
    provider = GitHubProvider("synthetic-client-id")
    provider.http.open = Mock(side_effect=URLError("private diagnostic"))
    with pytest.raises(AuthFailure) as error:
        provider.start()
    assert error.value.code == "github_unavailable"
    with pytest.raises(ValueError):
        GitHubProvider("https://evil.example/")
    with pytest.raises(ValueError):
        GitHubSessions(None, None, [A, ESN])


def test_failed_provider_request_releases_lease_without_creating_session(flow):
    challenge = start(flow)
    flow.now[0] += 5
    flow.provider.poll = Mock(side_effect=AuthFailure(503, "github_unavailable", 10))
    assert poll(flow, challenge).status_code == 503
    assert flow.store.keys("auth/sessions/") == []
    flow.now[0] += 5
    flow.provider.poll = Mock(return_value={"error": "authorization_pending"})
    assert poll(flow, challenge).status_code == 200


def test_conflicting_poll_never_calls_github(flow, monkeypatch):
    from portelune.storage import Conflict

    challenge = start(flow)
    flow.now[0] += 5
    real_put = flow.store.put

    def lose_lease(key, body, version=None):
        if key.startswith("auth/challenges/"):
            raise Conflict
        return real_put(key, body, version)

    monkeypatch.setattr(flow.store, "put", lose_lease)
    assert poll(flow, challenge).status_code == 409
    assert flow.provider.calls == 0


def test_provider_transport_parses_response_without_following_redirects():
    import io

    from portelune.auth import NoRedirect

    provider = GitHubProvider("synthetic-client-id")
    provider.http.open = Mock(return_value=io.BytesIO(b'{"id":104194626,"type":"User"}'))
    assert provider.user("private-token")["id"] == A
    request = provider.http.open.call_args.args[0]
    assert request.full_url == "https://api.github.com/user"
    assert request.get_header("Authorization") == "Bearer private-token"
    assert NoRedirect().redirect_request(None, None, 302, "", {}, "https://evil.example") is None
    with pytest.raises(ValueError):
        provider.request("https://evil.example")


def test_invalid_provider_url_never_reaches_browser(flow):
    data = flow.provider.start()
    data["verification_uri"] = "https://evil.example"
    flow.provider.start = Mock(return_value=data)
    response = flow.client.post("/auth/device", json={}, headers=HEADERS)
    assert response.status_code == 503
    assert "evil.example" not in response.text
    assert flow.store.keys("auth/challenges/") == []
