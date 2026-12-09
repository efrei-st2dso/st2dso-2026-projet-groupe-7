from unittest.mock import MagicMock

import pytest
from azure.core import MatchConditions
from azure.core.exceptions import (
    ResourceExistsError,
    ResourceModifiedError,
    ResourceNotFoundError,
)

from portelune.storage import BlobStore, Conflict


@pytest.fixture
def blob_store():
    store = object.__new__(BlobStore)
    store.service = MagicMock()
    blob = store.service.get_blob_client.return_value
    return store, blob


def test_read_and_conditional_write_contract(blob_store):
    store, blob = blob_store
    blob.download_blob.return_value.readall.return_value = b"document"
    blob.download_blob.return_value.properties.etag = "etag-1"
    assert store.get("documents/case/file") == (b"document", "etag-1")
    store.put("metadata/case.json", b"{}", version="etag-1")
    blob.upload_blob.assert_called_once_with(
        b"{}", overwrite=True, etag="etag-1", match_condition=MatchConditions.IfNotModified
    )


@pytest.mark.parametrize("error", [ResourceModifiedError, ResourceExistsError])
def test_conflicting_blob_write_is_rejected(blob_store, error):
    store, blob = blob_store
    blob.upload_blob.side_effect = error("conflict")
    with pytest.raises(Conflict):
        store.put("metadata/case.json", b"{}")


def test_missing_blob_and_idempotent_delete(blob_store):
    store, blob = blob_store
    blob.download_blob.side_effect = ResourceNotFoundError("missing")
    with pytest.raises(KeyError):
        store.get("documents/case/file")
    blob.delete_blob.side_effect = ResourceNotFoundError("missing")
    store.delete("documents/case/file")


def test_list_prefix_is_scoped_to_container(blob_store):
    store, _ = blob_store
    item = MagicMock()
    item.name = "case/file"
    store.service.get_container_client.return_value.list_blobs.return_value = [item]
    assert store.keys("documents/case/") == ["documents/case/file"]
    store.service.get_container_client.assert_called_with("documents")
    store.service.get_container_client.return_value.list_blobs.assert_called_with(
        name_starts_with="case/"
    )
