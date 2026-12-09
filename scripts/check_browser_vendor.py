"""Verify the reviewed Microsoft browser bundle against its locked source."""

import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
vendor = root / "portelune/static/vendor"
manifest = json.loads((vendor / "manifest.json").read_text())
lock = json.loads((root / "package-lock.json").read_text())
package = lock["packages"]["node_modules/@azure/msal-browser"]
if (
    package["version"] != manifest["version"]
    or package["integrity"] != manifest["archive_integrity"]
):
    raise SystemExit("Browser dependency source differs from the lock file")
for name, expected in manifest["files"].items():
    if hashlib.sha256((vendor / name).read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Browser bundle changed: {name}")
print("Microsoft browser dependency integrity: PASS")
