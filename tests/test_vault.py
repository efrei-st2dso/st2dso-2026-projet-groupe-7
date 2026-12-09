import hashlib
import io

import pytest

from portelune.app import RETENTION, create_app
from portelune.purge import purge
from portelune.storage import Conflict, load_case, save_case
from tests.conftest import auth, new_case, upload


def test_complete_candidate_agent_flow(vault):
    client, store, now = vault
    case_id, token = new_case(client)
    case, _ = load_case(store, case_id)
    assert case["token_hash"] == hashlib.sha256(token.encode()).hexdigest()
    assert token.encode() not in store.get(f"metadata/{case_id}.json")[0]
    response = upload(client, case_id, token)
    assert response.status_code == 201
    file_id = response.json["id"]
    path = f"/api/cases/{case_id}/documents/{file_id}"
    assert client.get(path).status_code == 401
    assert client.get(path, headers=auth("bob")).status_code == 404
    response = client.get(path, headers=auth())
    assert response.status_code == 200 and response.data.startswith(b"%PDF-")
    assert "attachment" in response.headers["Content-Disposition"]
    assert client.get("/api/cases", headers=auth("bob")).json == []
    response = client.post(
        f"/api/cases/{case_id}/decision", headers=auth(), json={"decision": "retained"}
    )
    assert response.json["delete_at"] == now[0] + RETENTION
    assert upload(client, case_id, token).status_code == 410
    now[0] += RETENTION - 1
    assert purge(store, now[0]) == 0
    assert client.get(path, headers=auth()).status_code == 200
    now[0] += 1
    assert client.get(path, headers=auth()).status_code == 404
    assert purge(store, now[0]) == 1
    assert store.keys("documents/") == [] and store.keys("metadata/") == []


@pytest.mark.parametrize("method,path", [("post", "/api/cases"), ("get", "/api/cases")])
def test_missing_or_invalid_auth(vault, method, path):
    client, _, _ = vault
    assert getattr(client, method)(path).status_code == 401
    assert getattr(client, method)(path, headers=auth("forged")).status_code == 401
    # EasyAuth headers are not trusted as authentication.
    assert (
        getattr(client, method)(path, headers={"X-MS-CLIENT-PRINCIPAL-ID": "alice"}).status_code
        == 401
    )


def test_wrong_owner_cannot_decide(vault):
    client, _, _ = vault
    case_id, _ = new_case(client)
    assert (
        client.post(
            f"/api/cases/{case_id}/decision", headers=auth("bob"), json={"decision": "rejected"}
        ).status_code
        == 404
    )


def test_invalid_or_expired_link(vault):
    client, _, now = vault
    case_id, token = new_case(client)
    assert upload(client, case_id, "wrong").status_code == 403
    now[0] += 7 * 86400
    assert upload(client, case_id, token).status_code == 410


@pytest.mark.parametrize("body", [b"<script>alert(1)</script>", b"", b"MZexecutable"])
def test_file_signature_validation(vault, body):
    client, _, _ = vault
    case_id, token = new_case(client)
    assert upload(client, case_id, token, body).status_code == 415


def test_size_and_count_limit(vault):
    client, _, _ = vault
    case_id, token = new_case(client)
    assert upload(client, case_id, token, b"%PDF-" + b"x" * (5 * 1024 * 1024)).status_code == 413
    for _ in range(10):
        assert upload(client, case_id, token).status_code == 201
    assert upload(client, case_id, token).status_code == 409


def test_no_token_or_filename_in_logs(vault, caplog):
    client, _, _ = vault
    case_id, token = new_case(client)
    upload(client, case_id, token)
    assert token not in caplog.text and "test.pdf" not in caplog.text
    assert "upload_accepted" in caplog.text


def test_optimistic_locking(vault):
    client, store, _ = vault
    case_id, _ = new_case(client)
    first, version = load_case(store, case_id)
    stale, _ = load_case(store, case_id)
    first["decision"] = "retained"
    save_case(store, first, version)
    with pytest.raises(Conflict):
        save_case(store, stale, version)


def test_repeat_decision_does_not_extend_retention(vault):
    client, _, now = vault
    case_id, _ = new_case(client)
    path = f"/api/cases/{case_id}/decision"
    assert client.post(path, headers=auth(), json={"decision": "other"}).status_code == 400
    assert client.post(path, headers=auth(), json={"decision": "rejected"}).status_code == 200
    now[0] += 86400
    assert client.post(path, headers=auth(), json={"decision": "retained"}).status_code == 409


def test_abandoned_case_purged_after_90_days(vault):
    client, store, now = vault
    new_case(client)
    assert purge(store, now[0] + 90 * 86400 - 1) == 0
    assert purge(store, now[0] + 90 * 86400) == 1


def test_headers_and_pages(vault):
    client, _, _ = vault
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
    assert client.get("/healthz").json == {"status": "ok"}
    assert client.get("/version").json["commit"] == "unbuilt"


def test_production_fails_closed(monkeypatch):
    monkeypatch.delenv("STORAGE_ACCOUNT_URL", raising=False)
    with pytest.raises(RuntimeError, match="incomplete"):
        create_app({"PRODUCTION": True})
    with pytest.raises(RuntimeError, match="forbidden"):
        create_app({"PRODUCTION": True, "TESTING": True})
    with pytest.raises(RuntimeError, match="no development auth bypass"):
        create_app({"PRODUCTION": False})


def test_concurrent_upload_rolls_back_binary(vault, monkeypatch):
    client, store, _ = vault
    case_id, token = new_case(client)
    real_put = store.put

    def conflict_metadata(key, body, version=None):
        if key.startswith("metadata/"):
            raise Conflict
        return real_put(key, body, version)

    monkeypatch.setattr(store, "put", conflict_metadata)
    assert upload(client, case_id, token).status_code == 409
    assert store.keys("documents/") == []


def test_invalid_identifiers_and_missing_file(vault):
    client, _, _ = vault
    assert client.get("/api/cases/../../secret/documents/x", headers=auth()).status_code == 404
    case_id, token = new_case(client)
    assert (
        client.post(
            f"/api/deposits/{case_id}", headers={"X-Deposit-Token": token}, data={}
        ).status_code
        == 400
    )
    assert client.get(f"/api/cases/{case_id}/documents/nope", headers=auth()).status_code == 404
    assert (
        client.post(
            "/api/deposits/not-a-uuid", data={"document": (io.BytesIO(b"x"), "x")}
        ).status_code
        == 404
    )
