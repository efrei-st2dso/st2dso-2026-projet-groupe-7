import time
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from portelune.auth import EntraVerifier

TENANT = "11111111-1111-4111-8111-111111111111"
AGENT = "22222222-2222-4222-8222-222222222222"


@pytest.fixture
def identity(monkeypatch):
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    verifier = EntraVerifier(TENANT, "api://portelune", [AGENT])
    monkeypatch.setattr(
        verifier.keys,
        "get_signing_key_from_jwt",
        lambda _token: SimpleNamespace(key=private.public_key()),
    )
    now = int(time.time())
    claims = {
        "oid": AGENT,
        "tid": TENANT,
        "aud": "api://portelune",
        "iss": f"https://login.microsoftonline.com/{TENANT}/v2.0",
        "exp": now + 300,
        "iat": now,
        "nbf": now,
        "scp": "access_as_agent",
    }
    return verifier, private, claims


def test_real_signature_accepted(identity):
    verifier, private, claims = identity
    assert verifier(jwt.encode(claims, private, algorithm="RS256")) == AGENT


@pytest.mark.parametrize(
    "field,value",
    [
        ("aud", "wrong"),
        ("iss", "https://evil.example"),
        ("tid", "wrong"),
        ("oid", "unapproved-agent"),
        ("exp", 1),
        ("scp", ""),
    ],
)
def test_invalid_identity_rejected(identity, field, value):
    verifier, private, claims = identity
    claims[field] = value
    with pytest.raises(jwt.PyJWTError):
        verifier(jwt.encode(claims, private, algorithm="RS256"))


def test_unsigned_and_foreign_key_rejected(identity):
    verifier, _, claims = identity
    with pytest.raises(jwt.PyJWTError):
        verifier(jwt.encode(claims, key="", algorithm="none"))
    foreign = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with pytest.raises(jwt.PyJWTError):
        verifier(jwt.encode(claims, foreign, algorithm="RS256"))
