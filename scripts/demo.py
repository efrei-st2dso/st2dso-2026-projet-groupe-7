"""Local synthetic demo only. Never copied into the production image."""

import os
import sys
import tempfile
from pathlib import Path

import jwt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from portelune.app import create_app  # noqa: E402
from portelune.storage import LocalStore  # noqa: E402

if os.getenv("PORTELUNE_ENV") == "production":
    raise RuntimeError("Local demonstration forbidden in production")


def synthetic_identity(token):
    if token not in {"demo-alice", "demo-bob"}:
        raise jwt.InvalidTokenError()
    return token


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="portelune-synthetic-") as folder:
        app = create_app(
            {"TESTING": True},
            store=LocalStore(str(Path(folder) / "vault.sqlite")),
            verifier=synthetic_identity,
        )
        print("SYNTHETIC LOCAL DEMO at http://127.0.0.1:8000 — demo-alice / demo-bob")
        app.run(host="127.0.0.1", port=8000, debug=False, use_reloader=False)
