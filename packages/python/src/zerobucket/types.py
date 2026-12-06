"""Public data types returned by the ZeroBucket SDK.

These are the only shapes callers should depend on. Internal storage
representation (BYTEA, column layout, etc.) is never exposed here.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Image:
    """A retrieved image, ready to be served or written to disk.

    `data` is raw bytes -- never Base64. Serving it from a web framework
    is just: Response(image.data, mimetype=image.mime_type)
    """

    data: bytes
    mime_type: str
    filename: str | None
    size_bytes: int
    width: int | None
    height: int | None
    checksum_sha256: str


@dataclass(frozen=True, slots=True)
class ImageMetadata:
    """Metadata about a stored image, without the pixel data itself.

    Useful for existence/info checks that shouldn't pull potentially
    multi-megabyte blobs over the wire.
    """

    image_id: str
    mime_type: str
    filename: str | None
    size_bytes: int
    width: int | None
    height: int | None
    checksum_sha256: str


@dataclass(frozen=True, slots=True)
class BatchPutResult:
    """Outcome of one image in a put_many() call.

    Batch operations are best-effort, not all-or-nothing: one bad image
    in a batch of 1000 doesn't abort the other 999. Check `.success` (or
    `.error`) per item rather than assuming the whole batch succeeded.
    """

    index: int  # position in the input list, for correlating back to it
    image_id: str | None
    error: str | None

    @property
    def success(self) -> bool:
        return self.error is None


@dataclass(frozen=True, slots=True)
class BatchGetResult:
    """Outcome of one image_id in a get_many() call.

    A missing image_id is NOT an error here (unlike get(), which raises
    ImageNotFoundError) -- it's an expected, normal outcome of asking for
    a batch of ids where some may not exist. Check `.success`.
    """

    image_id: str
    image: Image | None
    error: str | None

    @property
    def success(self) -> bool:
        return self.error is None and self.image is not None


@dataclass(frozen=True, slots=True)
class BatchDeleteResult:
    """Outcome of one image_id in a delete_many() call.

    `deleted=False` with no error means the id simply didn't exist --
    same as delete()'s return value for a single id, not a failure.
    """

    image_id: str
    deleted: bool
    error: str | None

    @property
    def success(self) -> bool:
        return self.error is None


# 1 MiB. Default chunk size for get_stream() -- small enough to keep
# Python-side peak memory low, large enough to keep the per-chunk
# round-trip count reasonable for typical (few-MB) stored images.
DEFAULT_STREAM_CHUNK_SIZE = 1024 * 1024


@dataclass(frozen=True, slots=True)
class OperationEvent:
    """Emitted to an on_operation callback after every storage operation
    completes (success or failure) -- the "measure" half of "you can't
    optimize what you can't measure."

    operation: one of "put", "put_many", "get", "get_stream",
        "get_many", "get_metadata", "delete", "delete_many", "exists",
        "migrate", "tier_to_object_storage", "info", "list_images",
        "object_storage_delete". "object_storage_delete" is reported
        separately, right after the "delete" / "delete_many" event, once
        per tiered image whose object was removed; success=False there means
        an orphaned object was left behind in the bucket (the delete itself
        still succeeded -- see StorageBackend._delete_tiered_object()).
        A single get_stream() call reports one event per
        chunk fetched (plus one for the initial metadata lookup used to
        learn the total size), not one event for the whole stream --
        each is a genuinely separate round trip, so this is consistent
        with every other operation being measured per round trip, not
        per logical call. Dedup-mode operations report the SAME operation name as their
        classic-mode counterpart (e.g. a dedup put() reports "put", not
        some dedup-specific name) -- from a metrics/tuning perspective,
        it's still logically the same operation regardless of storage
        mode underneath.
    duration_seconds: wall-clock time for the WHOLE call, including any
        retries and their backoff delays -- this is what actually
        matters for understanding real-world latency your application
        experiences, not just the final successful attempt in isolation.
    success: whether the operation ultimately succeeded.
    error: str(exception) if it failed, else None.
    retry_count: how many retries were attempted (0 if none, or if this
        call used connection= -- automatic retry never applies there,
        see PostgresBackend's docstring).
    """

    operation: str
    duration_seconds: float
    success: bool
    error: str | None
    retry_count: int
