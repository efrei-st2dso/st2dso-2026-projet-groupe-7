import argparse

import pytest

from scripts.entra_setup import SCOPE_ID, callback, desired_api


def test_registration_only_exposes_own_delegated_scope():
    api = desired_api("33333333-3333-4333-8333-333333333333")
    assert api["requestedAccessTokenVersion"] == 2
    assert len(api["oauth2PermissionScopes"]) == 1
    assert api["oauth2PermissionScopes"][0]["value"] == "access_as_agent"
    assert api["preAuthorizedApplications"][0]["delegatedPermissionIds"] == [SCOPE_ID]


@pytest.mark.parametrize(
    "uri",
    [
        "https://evil.example/auth/callback",
        "https://projet-g7-portelune.evil.example/auth/callback",
        "https://projet-g7-portelune.example.azurecontainerapps.io.evil.example/auth/callback",
        "http://projet-g7-portelune.example.azurecontainerapps.io/auth/callback",
        "https://projet-g7-portelune.example.azurecontainerapps.io/auth/callback?token=secret",
        "https://projet-g7-portelune.example.azurecontainerapps.io@evil.example/auth/callback",
    ],
)
def test_unauthorized_redirect_is_rejected(uri):
    with pytest.raises(argparse.ArgumentTypeError):
        callback(uri)


def test_only_project_https_or_local_callback_allowed():
    for uri in [
        "https://projet-g7-portelune.synthetic.francecentral.azurecontainerapps.io/auth/callback",
        "http://localhost:8000/auth/callback",
    ]:
        assert callback(uri) == uri
