import json

from scripts.terraform_error import summarize


def test_provider_diagnostic_exports_only_known_categories():
    report = summarize(
        "Error retrieving queue properties for azurerm_storage_account.vault: 403 Forbidden\n"
        "Authorization: Bearer planted-access-token\n"
        "client_secret=planted-secret AccountKey=planted-key user@example.invalid"
    )
    assert report["authorization_denied"] is True
    assert report["operations"] == ["queue-properties", "storage-account"]
    assert report["raw_log_exported"] is False
    assert "planted" not in json.dumps(report)
    assert "example.invalid" not in json.dumps(report)
