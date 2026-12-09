"""JSON metadata and binary objects; optimistic locking prevents lost updates."""

import json
import sqlite3


class Conflict(Exception):
    pass


class LocalStore:
    def __init__(self, path):
        self.path = path
        with self.connect() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS objects "
                "(key TEXT PRIMARY KEY, body BLOB NOT NULL, version INTEGER NOT NULL)"
            )

    def connect(self):
        return sqlite3.connect(self.path, timeout=15)

    def get(self, key):
        with self.connect() as db:
            row = db.execute("SELECT body,version FROM objects WHERE key=?", (key,)).fetchone()
        if not row:
            raise KeyError(key)
        return row[0], row[1]

    def put(self, key, body, version=None):
        with self.connect() as db:
            if version is None:
                try:
                    db.execute("INSERT INTO objects VALUES (?,?,1)", (key, body))
                except sqlite3.IntegrityError as exc:
                    raise Conflict from exc
            else:
                cursor = db.execute(
                    "UPDATE objects SET body=?,version=version+1 WHERE key=? AND version=?",
                    (body, key, version),
                )
                if cursor.rowcount != 1:
                    raise Conflict

    def keys(self, prefix):
        with self.connect() as db:
            return [
                r[0]
                for r in db.execute("SELECT key FROM objects ORDER BY key")
                if r[0].startswith(prefix)
            ]

    def delete(self, key):
        with self.connect() as db:
            db.execute("DELETE FROM objects WHERE key=?", (key,))


class BlobStore:
    def __init__(self, account_url, identity_client_id):
        from azure.identity import ManagedIdentityCredential
        from azure.storage.blob import BlobServiceClient

        self.service = BlobServiceClient(
            account_url,
            credential=ManagedIdentityCredential(client_id=identity_client_id),
            logging_enable=False,
        )

    def blob(self, key):
        container, name = key.split("/", 1)
        return self.service.get_blob_client(container, name)

    def get(self, key):
        from azure.core.exceptions import ResourceNotFoundError

        try:
            response = self.blob(key).download_blob()
            return response.readall(), response.properties.etag
        except ResourceNotFoundError as exc:
            raise KeyError(key) from exc

    def put(self, key, body, version=None):
        from azure.core import MatchConditions
        from azure.core.exceptions import ResourceExistsError, ResourceModifiedError

        kwargs = (
            {}
            if version is None
            else {
                "overwrite": True,
                "etag": version,
                "match_condition": MatchConditions.IfNotModified,
            }
        )
        try:
            self.blob(key).upload_blob(body, **kwargs)
        except (ResourceExistsError, ResourceModifiedError) as exc:
            raise Conflict from exc

    def keys(self, prefix):
        container, name = prefix.split("/", 1)
        return [
            f"{container}/{b.name}"
            for b in self.service.get_container_client(container).list_blobs(name_starts_with=name)
        ]

    def delete(self, key):
        from azure.core.exceptions import ResourceNotFoundError

        try:
            self.blob(key).delete_blob()
        except ResourceNotFoundError:
            pass


def load_case(store, case_id):
    body, version = store.get(f"metadata/{case_id}.json")
    return json.loads(body), version


def save_case(store, case, version=None):
    store.put(f"metadata/{case['id']}.json", json.dumps(case).encode(), version)
