"""Execute real local checks and record their exit codes, timestamps and source hashes."""

import datetime
import hashlib
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
output = root / "evidence" / "local"
output.mkdir(parents=True, exist_ok=True)
checks = {
    "tests": [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "--junitxml=evidence/local/junit.xml",
        "--cov=portelune",
        "--cov-report=term-missing",
    ],
    "lint": [sys.executable, "-m", "ruff", "check", "."],
    "terraform-format": ["terraform", "-chdir=terraform", "fmt", "-check", "-recursive"],
    "terraform-validate": ["terraform", "-chdir=terraform", "validate", "-no-color"],
    "terraform-tests": ["terraform", "-chdir=terraform", "test", "-no-color"],
}
results = []
for name, command in checks.items():
    result = subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)  # noqa: S603
    (output / f"{name}.txt").write_text(result.stdout + result.stderr)
    results.append({"check": name, "exit_code": result.returncode})
    print(name, result.returncode)
files = {}
for folder in ["portelune", "tests", "scripts", "terraform", ".github"]:
    for path in (root / folder).rglob("*"):
        if path.is_file() and not any(p in path.parts for p in [".terraform", "__pycache__"]):
            files[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
manifest = {
    "recorded_at": datetime.datetime.now(datetime.UTC).isoformat(),
    "scope": "local checks only; no CI run or Azure deployment claimed",
    "python": sys.version.split()[0],
    "checks": results,
    "source_sha256": files,
}
(output / "manifest.json").write_text(json.dumps(manifest, indent=2))
sys.exit(any(r["exit_code"] for r in results))
