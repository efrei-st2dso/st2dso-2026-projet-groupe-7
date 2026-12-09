"""Synthetic end-to-end check of the actual Linux container, run only in CI."""

import io
import tempfile
from pathlib import Path

import jwt
from azure.identity import ManagedIdentityCredential
from azure.storage.blob import BlobServiceClient

from portelune.app import RETENTION, create_app
from portelune.purge import purge
from portelune.storage import LocalStore


def verify(token):
    if token not in {"synthetic-a", "synthetic-b"}:
        raise jwt.InvalidTokenError()
    return token


# Construct and close the production SDK clients without making any network request.
with ManagedIdentityCredential(client_id="11111111-1111-4111-8111-111111111111") as credential:
    with BlobServiceClient("https://synthetic.invalid", credential=credential):
        pass

with tempfile.TemporaryDirectory() as folder:
    store = LocalStore(str(Path(folder) / "vault.sqlite"))
    now = [1_800_000_000.0]
    app = create_app(
        {"TESTING": True, "PRODUCTION": False},
        store=store,
        verifier=verify,
        clock=lambda: now[0],
    )
    client = app.test_client()
    owner = {"Authorization": "Bearer synthetic-a"}
    other = {"Authorization": "Bearer synthetic-b"}
    assert client.get("/healthz").status_code == 200
    created = client.post("/api/cases", headers=owner)
    assert created.status_code == 201
    case_id = created.json["id"]
    token = created.json["deposit_path"].split("#")[1]
    uploaded = client.post(
        f"/api/deposits/{case_id}",
        headers={"X-Deposit-Token": token},
        data={"document": (io.BytesIO(b"%PDF-1.7 synthetic"), "test.pdf")},
    )
    assert uploaded.status_code == 201
    path = f"/api/cases/{case_id}/documents/{uploaded.json['id']}"
    assert client.get(path, headers=owner).status_code == 200
    assert client.get(path, headers=other).status_code == 404
    assert (
        client.post(
            f"/api/cases/{case_id}/decision",
            headers=owner,
            json={"decision": "retained"},
        ).status_code
        == 200
    )
    now[0] += RETENTION
    assert client.get(path, headers=owner).status_code == 404
    assert purge(store, now[0]) == 1
    assert store.keys("documents/") == []
print("Container smoke: PASS (synthetic identities, upload, owner isolation, decision, purge)")
