"""Wait for the exact ready revision and its public version; never accept an older image."""

import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

from scripts.check_plan import IMAGE, RG

ORIGIN = "https://projet-g7-portelune.wonderfulcliff-67725120.francecentral.azurecontainerapps.io"


class NotReady(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def az_json(arguments):
    executable = shutil.which("az")
    if executable is None:
        raise NotReady("azure-cli-unavailable")
    try:
        result = subprocess.run(  # noqa: S603
            [executable, *arguments, "-o", "json"],
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise NotReady("azure-read-unavailable") from error
    if result.returncode:
        raise NotReady("azure-read-failed")
    try:
        value = json.loads(result.stdout)
        if not isinstance(value, dict):
            raise NotReady("azure-response-unavailable")
        return value
    except ValueError as error:
        raise NotReady("azure-response-unavailable") from error


def public_json(path):
    if path not in {"/healthz", "/version"}:
        raise NotReady("unexpected-public-endpoint")
    try:
        # Fixed HTTPS origin and paths, with redirects refused.
        request = urllib.request.Request(  # noqa: S310
            ORIGIN + path, headers={"Accept": "application/json"}
        )
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=10) as response:
            raw = response.read(65537)
            if len(raw) > 65536:
                raise NotReady("public-response-too-large")
            value = json.loads(raw)
            if not isinstance(value, dict):
                raise NotReady("public-response-unavailable")
            return response.status, value
    except (urllib.error.URLError, ValueError, TimeoutError) as error:
        raise NotReady("public-version-unavailable") from error


def read_candidate():
    app = az_json(
        [
            "containerapp",
            "show",
            "-g",
            RG,
            "-n",
            "projet-g7-portelune",
            "--query",
            "{latest:properties.latestRevisionName,ready:properties.latestReadyRevisionName}",
        ]
    )
    ready = app.get("ready")
    if not ready or not re.fullmatch(r"projet-g7-portelune--[a-z0-9-]+", ready):
        raise NotReady("ready-revision-unavailable")
    app["revision"] = az_json(
        [
            "containerapp",
            "revision",
            "show",
            "-g",
            RG,
            "-n",
            "projet-g7-portelune",
            "--revision",
            ready,
            "--query",
            "{name:name,active:properties.active,image:properties.template.containers[0].image}",
        ]
    )
    app["health_status"], _ = public_json("/healthz")
    _, app["version"] = public_json("/version")
    return app


def matches(candidate, image, commit, pipeline):
    revision = candidate.get("revision") or {}
    version = candidate.get("version") or {}
    return (
        bool(candidate.get("latest"))
        and candidate.get("latest") == candidate.get("ready") == revision.get("name")
        and revision.get("active") is True
        and revision.get("image") == image
        and candidate.get("health_status") == 200
        and version.get("commit") == commit
        and version.get("pipeline") == pipeline
    )


def wait_verified(
    image,
    commit,
    pipeline,
    read=read_candidate,
    clock=time.monotonic,
    sleep=time.sleep,
    timeout=300,
    interval=5,
):
    start = clock()
    attempts = 0
    while True:
        attempts += 1
        try:
            candidate = read()
            if matches(candidate, image, commit, pipeline):
                return candidate, {
                    "verified": True,
                    "attempts": attempts,
                    "elapsed_seconds": round(clock() - start, 2),
                }
        except NotReady:
            pass
        remaining = timeout - (clock() - start)
        if remaining <= 0:
            raise NotReady("Expected revision, digest and public version not ready within timeout")
        sleep(min(interval, remaining))


def main():
    image, commit = os.environ["EXPECTED_IMAGE"], os.environ["GITHUB_SHA"]
    pipeline = (
        f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}"
        f"/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    )
    if not IMAGE.fullmatch(image) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise SystemExit("Expected immutable image and commit required")
    evidence = Path("evidence")
    evidence.mkdir(exist_ok=True)
    try:
        candidate, timing = wait_verified(image, commit, pipeline)
    except NotReady as error:
        (evidence / "revision-readiness.json").write_text(
            json.dumps(
                {
                    "verified": False,
                    "reason": str(error),
                    "timeout_seconds": 300,
                },
                indent=2,
            )
            + "\n"
        )
        raise SystemExit(str(error)) from error
    (evidence / "running-revision.json").write_text(
        json.dumps(candidate["revision"], indent=2) + "\n"
    )
    (evidence / "running-version.json").write_text(
        json.dumps(candidate["version"], indent=2) + "\n"
    )
    (evidence / "running-image.txt").write_text(image + "\n")
    (evidence / "revision-readiness.json").write_text(json.dumps(timing, indent=2) + "\n")
    print("Verified: exact ready revision, digest, HTTPS health, public commit and build run.")


if __name__ == "__main__":
    main()
