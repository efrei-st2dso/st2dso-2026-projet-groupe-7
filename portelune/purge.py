"""Run hourly as a scheduled Container Apps Job using the application identity."""

import json
import time

from portelune.app import audit, create_app
from portelune.storage import load_case


def purge(store, now=None):
    now = time.time() if now is None else now
    count = 0
    for key in store.keys("metadata/"):
        try:
            case, _ = load_case(store, key.removeprefix("metadata/").removesuffix(".json"))
        except KeyError:
            continue
        # Undecided abandoned cases expire after 90 days (documented policy).
        deadline = case["delete_at"] or case["created_at"] + 90 * 86400
        if now < deadline:
            continue
        # Metadata is removed last so failed deletions will be retried on the next run.
        for document in store.keys(f"documents/{case['id']}/"):
            store.delete(document)
        store.delete(key)
        count += 1
    for key in store.keys("auth/"):
        try:
            raw, _ = store.get(key)
        except KeyError:
            continue
        if json.loads(raw)["expires_at"] <= now:
            store.delete(key)
    audit("purge_completed")
    return count


if __name__ == "__main__":
    purge(create_app().extensions["store"])
