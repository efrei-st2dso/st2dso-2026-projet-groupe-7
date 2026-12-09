"""Summarize known Terraform error categories without exporting raw provider logs."""

import json
import re
import sys
from pathlib import Path


def summarize(log):
    lowered = log.lower()
    return {
        "status": "terraform-read-error",
        "authorization_denied": any(
            value in lowered for value in ("403", "forbidden", "authorizationfailed")
        ),
        "operations": [
            label
            for label, marker in {
                "queue-properties": "queue properties",
                "static-website-properties": "static website properties",
                "blob-properties": "blob properties",
                "storage-container": "azurerm_storage_container",
                "storage-account": "azurerm_storage_account",
                "role-assignment": "azurerm_role_assignment",
                "container-app": "azurerm_container_app",
                "state-lock": "state lock",
            }.items()
            if marker in lowered
        ],
        "raw_log_exported": False,
        "azure_actions": sorted(
            set(re.findall(r"Microsoft\.[A-Za-z0-9._/-]+/(?:action|read|write|delete)\b", log))
        ),
    }


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1]).read_text(errors="replace")), indent=2))
