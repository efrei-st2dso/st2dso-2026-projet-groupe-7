import copy

import pytest

from scripts.verify_deployment import NotReady, matches, wait_verified

IMAGE = "ghcr.io/test@sha256:" + "a" * 64
COMMIT = "b" * 40
PIPELINE = "https://github.com/example/project/actions/runs/123"


def candidate():
    return {
        "latest": "new",
        "ready": "new",
        "revision": {"name": "new", "active": True, "image": IMAGE},
        "health_status": 200,
        "version": {"commit": COMMIT, "pipeline": PIPELINE},
    }


class Clock:
    now = 0

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def test_waits_for_new_ready_revision_and_public_route():
    clock = Clock()
    old_revision = candidate()
    old_revision.update(ready="old", revision={"name": "old", "active": True, "image": "old"})
    old_public_route = candidate()
    old_public_route["version"]["commit"] = "old"
    responses = iter([old_revision, old_public_route, candidate()])
    result, timing = wait_verified(
        IMAGE,
        COMMIT,
        PIPELINE,
        read=lambda: next(responses),
        clock=clock.time,
        sleep=clock.sleep,
        timeout=20,
    )
    assert result == candidate()
    assert timing == {"verified": True, "attempts": 3, "elapsed_seconds": 10}


@pytest.mark.parametrize("field", ["image", "commit", "pipeline", "active", "health", "ready"])
def test_never_accepts_incorrect_provenance_or_unready_service(field):
    value = copy.deepcopy(candidate())
    if field in {"image", "active"}:
        value["revision"][field] = False if field == "active" else "old"
    elif field in {"commit", "pipeline"}:
        value["version"][field] = "old"
    else:
        value["health_status" if field == "health" else "ready"] = (
            503 if field == "health" else "old"
        )
    assert not matches(value, IMAGE, COMMIT, PIPELINE)
    clock = Clock()
    with pytest.raises(NotReady, match="within timeout"):
        wait_verified(
            IMAGE,
            COMMIT,
            PIPELINE,
            read=lambda: value,
            clock=clock.time,
            sleep=clock.sleep,
            timeout=6,
            interval=5,
        )
    assert clock.now == 6


def test_transient_read_failure_is_retried_with_a_deadline():
    clock = Clock()
    attempts = []

    def read():
        attempts.append(1)
        if len(attempts) == 1:
            raise NotReady("temporary-read-error")
        return candidate()

    _, timing = wait_verified(
        IMAGE, COMMIT, PIPELINE, read=read, clock=clock.time, sleep=clock.sleep, timeout=20
    )
    assert timing["attempts"] == 2
