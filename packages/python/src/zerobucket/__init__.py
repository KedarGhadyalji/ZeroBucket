"""ZeroBucket: database-native image storage.

from zerobucket import ZeroBucket
images = ZeroBucket(database_url="postgresql://...")
image_id = images.put("avatar.jpg")
image = images.get(image_id)
"""

from .adapters.base import StorageBackend, StoredRecord, StoredRecordMetadata
from .adapters.base_async import AsyncStorageBackend
from .adapters.migrate import migrate_classic_to_dedup
from .adapters.mysql import MySQLBackend
from .adapters.mysql_async import AsyncMySQLBackend
from .adapters.postgres import PostgresBackend
from .adapters.postgres_async import AsyncPostgresBackend
from .adapters.sqlite import SQLiteBackend
from .adapters.sqlite_async import AsyncSQLiteBackend
from .async_client import AsyncZeroBucket
from .client import ZeroBucket
from .content_types import ContentValidator, ValidatedContent
from .exceptions import (
    AccessDeniedError,
    ContentValidationError,
    CorruptedImageError,
    ImageNotFoundError,
    ImageTooLargeError,
    ImageValidationError,
    StorageError,
    UnsupportedFormatError,
    ZeroBucketError,
)
from .object_storage import ObjectStorage
from .optimization import OptimizationResult
from .types import (
    DEFAULT_STREAM_CHUNK_SIZE,
    BatchDeleteResult,
    BatchGetResult,
    BatchPutResult,
    Image,
    ImageMetadata,
    OperationEvent,
)

__version__ = "1.0.0rc1"

__all__ = [
    "ZeroBucket",
    "AsyncZeroBucket",
    "PostgresBackend",
    "AsyncPostgresBackend",
    "SQLiteBackend",
    "AsyncSQLiteBackend",
    "MySQLBackend",
    "AsyncMySQLBackend",
    "ObjectStorage",
    "Image",
    "ImageMetadata",
    "OptimizationResult",
    "BatchPutResult",
    "BatchGetResult",
    "BatchDeleteResult",
    "ContentValidator",
    "ValidatedContent",
    "OperationEvent",
    # The custom-backend contract (frozen at 1.0): the two base classes and the two record types
    # their ten abstract methods use. See "Writing a custom backend" in the README.
    "StorageBackend",
    "AsyncStorageBackend",
    "StoredRecord",
    "StoredRecordMetadata",
    "DEFAULT_STREAM_CHUNK_SIZE",
    "migrate_classic_to_dedup",
    "ZeroBucketError",
    "ContentValidationError",
    "ImageValidationError",
    "ImageTooLargeError",
    "UnsupportedFormatError",
    "CorruptedImageError",
    "ImageNotFoundError",
    "StorageError",
    "AccessDeniedError",
]
