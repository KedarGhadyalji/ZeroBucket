"""0.38.0: the public API surface that 1.0.0 freezes.

None of these need a database. They fail the moment someone changes a public shape by accident:
a name dropped from `__all__`, a backend option that becomes positional, the sync and async clients
drifting apart, or the custom-backend contract changing under the people who implemented it.
"""

from __future__ import annotations

import inspect
import io
import uuid

import pytest
from PIL import Image as PILImage

import zerobucket
from zerobucket import (
    AsyncStorageBackend,
    AsyncZeroBucket,
    StorageBackend,
    StoredRecord,
    StoredRecordMetadata,
    ZeroBucket,
)
from zerobucket._backend_options import BACKEND_OPTION_DEFAULTS

CONSTRUCTORS = [
    zerobucket.PostgresBackend,
    zerobucket.SQLiteBackend,
    zerobucket.MySQLBackend,
    zerobucket.AsyncPostgresBackend,
    zerobucket.AsyncSQLiteBackend,
    zerobucket.AsyncMySQLBackend,
    zerobucket.ZeroBucket,
    zerobucket.AsyncZeroBucket,
    zerobucket.ObjectStorage,
]


def test_every_name_in_all_exists_once():
    assert len(zerobucket.__all__) == len(set(zerobucket.__all__))
    assert [n for n in zerobucket.__all__ if not hasattr(zerobucket, n)] == []


@pytest.mark.parametrize("cls", CONSTRUCTORS, ids=lambda c: c.__name__)
def test_only_the_first_constructor_argument_can_be_positional(cls):
    """`SQLiteBackend(path, True, ...)` must stay impossible: after 1.0, adding or reordering an
    option would silently change what a positional call means."""
    params = [p for n, p in inspect.signature(cls.__init__).parameters.items() if n != "self"]
    assert [p.name for p in params if p.kind is not inspect.Parameter.KEYWORD_ONLY] == [
        params[0].name
    ]


def _public_methods(cls):
    return {n: m for n, m in inspect.getmembers(cls, inspect.isfunction) if not n.startswith("_")}


def test_sync_and_async_clients_have_the_same_methods_and_parameters():
    sync, aio = _public_methods(ZeroBucket), _public_methods(AsyncZeroBucket)
    assert set(sync) == set(aio)
    for name in sync:
        a = {k: (v.kind, v.default) for k, v in inspect.signature(sync[name]).parameters.items()}
        b = {k: (v.kind, v.default) for k, v in inspect.signature(aio[name]).parameters.items()}
        assert a == b, name
        assert inspect.iscoroutinefunction(aio[name]), name


def test_both_clients_take_auto_migrate():
    for cls in (ZeroBucket, AsyncZeroBucket):
        p = inspect.signature(cls.__init__).parameters["auto_migrate"]
        assert p.default is True and p.kind is inspect.Parameter.KEYWORD_ONLY


def test_zerobucket_passes_auto_migrate_on_to_its_backend(monkeypatch):
    seen = {}

    class Stub:
        def __init__(self, url, **kwargs):
            seen.update(kwargs)

    monkeypatch.setattr("zerobucket.client.PostgresBackend", Stub)
    ZeroBucket("postgresql://nowhere/none", auto_migrate=False)
    assert seen["auto_migrate"] is False


def test_operation_event_and_chunk_size_are_defined_in_types_and_still_importable_from_postgres():
    from zerobucket.adapters.postgres import DEFAULT_STREAM_CHUNK_SIZE, OperationEvent

    assert zerobucket.OperationEvent is OperationEvent
    assert zerobucket.OperationEvent.__module__ == "zerobucket.types"
    assert zerobucket.DEFAULT_STREAM_CHUNK_SIZE == DEFAULT_STREAM_CHUNK_SIZE == 1024 * 1024


def test_the_custom_backend_names_are_the_same_objects_as_in_adapters():
    import zerobucket.adapters as adapters

    for name in ("StorageBackend", "AsyncStorageBackend", "StoredRecord", "StoredRecordMetadata"):
        assert getattr(zerobucket, name) is getattr(adapters, name)
        assert name in zerobucket.__all__


def test_the_custom_backend_contract_is_these_ten_methods():
    ten = {"close", "delete", "delete_many", "exists", "get", "get_many", "get_metadata",
           "get_stream", "put", "put_many"}  # fmt: skip
    assert StorageBackend.__abstractmethods__ == ten
    assert AsyncStorageBackend.__abstractmethods__ == ten


class _MemoryBackend(StorageBackend):
    """A whole backend written from the top-level imports alone: this is what the README tells
    people they can do."""

    def __init__(self) -> None:
        self.rows: dict[str, StoredRecord] = {}

    def put(self, *, data, mime_type, original_filename, size_bytes, width, height,
            checksum_sha256, connection=None):  # fmt: skip
        image_id = str(uuid.uuid4())
        self.rows[image_id] = StoredRecord(image_id, data, mime_type, original_filename,
                                           size_bytes, width, height, checksum_sha256)  # fmt: skip
        return image_id

    def put_many(self, rows, *, connection=None):
        return [self.put(**row) for row in rows]

    def get(self, image_id, *, connection=None):
        return self.rows.get(image_id)

    def get_many(self, image_ids, *, connection=None):
        return [self.rows[i] for i in image_ids if i in self.rows]

    def get_metadata(self, image_id, *, connection=None):
        r = self.rows.get(image_id)
        if r is None:
            return None
        return StoredRecordMetadata(r.id, r.mime_type, r.original_filename, r.size_bytes,
                                    r.width, r.height, r.checksum_sha256)  # fmt: skip

    def get_stream(self, image_id, *, chunk_size, connection=None):
        r = self.rows.get(image_id)
        if r is None:
            return None
        return iter([r.data[i : i + chunk_size] for i in range(0, len(r.data), chunk_size)])

    def exists(self, image_id, *, connection=None):
        return image_id in self.rows

    def delete(self, image_id, *, connection=None):
        return self.rows.pop(image_id, None) is not None

    def delete_many(self, image_ids, *, connection=None):
        return [i for i in image_ids if self.delete(i)]

    def close(self):
        pass


def test_a_custom_backend_written_from_top_level_imports_works():
    buf = io.BytesIO()
    PILImage.new("RGB", (40, 30), (10, 120, 200)).save(buf, "JPEG")
    jpeg = buf.getvalue()

    images = ZeroBucket(backend=_MemoryBackend())
    image_id = images.put(jpeg)
    assert images.exists(image_id)
    assert images.get(image_id).data == jpeg
    assert images.metadata(image_id).width == 40
    assert b"".join(images.get_stream(image_id, chunk_size=64)) == jpeg
    images.delete(image_id)
    assert not images.exists(image_id)


# ---- 0.39.0: options that only configure a built backend are rejected with backend= ----

CLIENTS = [ZeroBucket, AsyncZeroBucket]
NOT_DEFAULT = {
    "max_retries": 5,
    "retry_base_delay": 0.5,
    "dedup": True,
    "pool_min_size": 2,
    "pool_max_size": 9,
    "pool_timeout": 30,
    "auto_migrate": False,
    "on_operation": lambda event: None,
    "object_storage": object(),
}


def test_the_defaults_table_matches_both_constructors():
    assert set(BACKEND_OPTION_DEFAULTS) == set(NOT_DEFAULT)
    for cls in CLIENTS:
        params = inspect.signature(cls.__init__).parameters
        for name, default in BACKEND_OPTION_DEFAULTS.items():
            assert params[name].default == default, (cls.__name__, name)


@pytest.mark.parametrize("cls", CLIENTS, ids=lambda c: c.__name__)
@pytest.mark.parametrize("option", sorted(NOT_DEFAULT))
def test_an_option_that_configures_a_built_backend_is_rejected_with_backend(cls, option):
    with pytest.raises(ValueError, match=option) as caught:
        cls(backend=object(), **{option: NOT_DEFAULT[option]})
    assert "backend's own constructor" in str(caught.value)


@pytest.mark.parametrize("cls", CLIENTS, ids=lambda c: c.__name__)
def test_every_rejected_option_is_named_at_once(cls):
    with pytest.raises(ValueError) as caught:
        cls(backend=object(), dedup=True, max_retries=9)
    assert "dedup, max_retries" in str(caught.value)


@pytest.mark.parametrize("cls", CLIENTS, ids=lambda c: c.__name__)
def test_database_url_together_with_backend_is_rejected(cls):
    with pytest.raises(ValueError, match="both database_url and backend="):
        cls("postgresql://nowhere/none", backend=object())


@pytest.mark.parametrize("cls", CLIENTS, ids=lambda c: c.__name__)
def test_backend_alone_still_works_with_the_options_the_client_applies_itself(cls):
    """`max_bytes`, `max_pixels`, `allowed_formats` and the two hooks belong to the client, so
    they are fine with any backend; and an option set to its own default asks for nothing."""
    cls(
        backend=object(),
        max_bytes=1024,
        max_pixels=1_000,
        allowed_formats=frozenset({"PNG"}),
        before_get=lambda image_id, context: True,
        before_put=lambda context: True,
        dedup=False,
        max_retries=3,
        auto_migrate=True,
    )
