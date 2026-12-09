import io

import jwt
import pytest

from portelune.app import create_app
from portelune.storage import LocalStore


@pytest.fixture
def vault(tmp_path):
    now = [1_800_000_000.0]
    store = LocalStore(str(tmp_path / "vault.sqlite"))

    def verifier(token):
        if token not in {"alice", "bob"}:
            raise jwt.InvalidTokenError()
        return token

    app = create_app({"TESTING": True}, store=store, verifier=verifier, clock=lambda: now[0])
    return app.test_client(), store, now


def auth(agent="alice"):
    return {"Authorization": f"Bearer {agent}"}


def new_case(client):
    response = client.post("/api/cases", headers=auth())
    assert response.status_code == 201
    case = response.json
    return case["id"], case["deposit_path"].split("#")[1]


def upload(client, case_id, token, body=b"%PDF-1.7\nSynthetic test document"):
    return client.post(
        f"/api/deposits/{case_id}",
        headers={"X-Deposit-Token": token},
        data={"document": (io.BytesIO(body), "test.pdf")},
    )
