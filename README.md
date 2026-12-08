# ZeroBucket

**Your database. Your images. Zero buckets.**

> **1.0 release candidate.** Try it with `pip install --pre zerobucket`, `npm install zerobucket@next` and
> `pip install --pre django-zerobucket`. The [public API](#public-api-and-stability) is frozen for 1.0.0 unless the candidate
> turns up a problem, so anything that surprises you is worth an [issue](https://github.com/KedarGhadyalji/ZeroBucket/issues).
> A plain `pip install` or `npm install` still gives the last stable release until 1.0.0 is out.

ZeroBucket is a database-native image storage library. It lets you store
and retrieve images using the PostgreSQL database you already have,
instead of standing up a separate object-storage service.

```python
from zerobucket import ZeroBucket

images = ZeroBucket(database_url=DATABASE_URL)

image_id = images.put("avatar.jpg")

image = images.get(image_id)
print(image.mime_type)   # "image/jpeg"
print(image.size)        # 1116478
print(image.data)        # raw bytes, ready to serve
```

## The problem

A typical small application ends up with two storage systems:

```
Application
 ├── PostgreSQL        (users, orders, everything else)
 └── S3 / Cloudinary    (just the images)
```

That second box brings its own credentials, its own SDK, its own
failure modes, its own bill, and a second thing to configure correctly
before your app works in a fresh environment.

For a prototype, an internal tool, a small SaaS app, or a portfolio
project, that's often more infrastructure than the images justify.

## What ZeroBucket does instead

```
Application
 └── PostgreSQL
      └── Images
```

Images are stored as raw bytes in a `BYTEA` column, right next to the
rest of your data. One database, one backup strategy, one thing to run.

**What ZeroBucket does _not_ do:** magically compress images into smaller
strings, eliminate the storage cost of the bytes themselves, or replace
S3 for large files or high-traffic media workloads. See
[Limitations](#limitations) below -- this is a deliberate scope decision,
not an oversight.

## Why not just use a `BYTEA` column directly?

You can -- ZeroBucket doesn't do anything a few lines of `psycopg`
couldn't. What it adds:

- **Content-based validation.** Every image is decoded and its format
  detected from actual bytes, not trusted from a filename or a
  client-supplied `Content-Type` header. Corrupted, truncated, and
  mismatched-extension files are rejected before they reach the database.
- **Decompression-bomb protection.** A tiny compressed file that decodes
  to an enormous pixel grid is rejected, not silently allocated.
- **A clean API that doesn't leak the storage detail.** You call `put()`
  and `get()`. You never construct SQL, handle a `bytea` type in your
  driver, or think about escaping.
- **A storage-backend abstraction underneath**, so a future non-Postgres
  or non-database backend doesn't mean rewriting application code.

## Installation

```bash
pip install zerobucket
```

Requires Python 3.11 or newer (3.11 to 3.15 are tested) and a PostgreSQL 13+ database (uses
`gen_random_uuid()`, built in since Postgres 13). Pillow is required at 13.0.0 or newer: every earlier release has published
security advisories, and Pillow is the library that parses the untrusted bytes you upload. Python 3.10 was dropped in 0.38.0
because it reached end of life in October 2026 and Pillow 13 does not support it.

Using Django? See [`django-zerobucket`](packages/django-zerobucket) --
a separate package, a Storage backend adapter that plugs ZeroBucket into
your existing `FileField`/`ImageField`, with async storage methods and an
async serving view for ASGI, opt-in cleanup of images when a model is deleted
or changed, and an admin action to move images to object storage
(`pip install django-zerobucket`).

## Usage

```python
from zerobucket import ZeroBucket, ImageNotFoundError, ImageValidationError

images = ZeroBucket(database_url="postgresql://user:pass@localhost/mydb")

# put() accepts a file path, raw bytes, or a file-like object
image_id = images.put("photo.jpg")
image_id = images.put(open("photo.jpg", "rb"))
image_id = images.put(request.files["avatar"])  # framework upload objects

# get() returns everything you need to serve the image
image = images.get(image_id)

# metadata() is the cheap version -- no bytes pulled over the wire
info = images.metadata(image_id)

# exists() / delete()
images.exists(image_id)
images.delete(image_id)

try:
    images.get("some-id-that-does-not-exist")
except ImageNotFoundError:
    ...

try:
    images.put("not-actually-an-image.txt")
except ImageValidationError:
    ...
```

### Batch operations

```python
results = images.put_many([open("a.jpg", "rb"), open("b.jpg", "rb"), "bad.txt"])
for r in results:
    if r.success:
        print(r.index, "->", r.image_id)
    else:
        print(r.index, "failed:", r.error)

fetched = images.get_many([id1, id2, "some-id-that-does-not-exist"])
deleted = images.delete_many([id1, id2])
```

Best-effort, not all-or-nothing: one bad image in a batch of 1000 doesn't
abort the other 999 -- check `.success`/`.error` per item. `put_many()`
still validates/optimizes each image individually in Python (that work
is inherently per-image), but batches the actual database writes into
one pipelined round trip via `executemany()` rather than one round trip
per image. `get_many()`/`delete_many()` are genuine single-query batch
operations (`WHERE id = ANY(...)`). All three accept the same
`connection=` parameter as their single-item counterparts.

### Async support

```python
from zerobucket import AsyncZeroBucket

images = AsyncZeroBucket(database_url="postgresql://user:pass@localhost/mydb")

image_id = await images.put("photo.jpg")
image = await images.get(image_id)

stream = await images.get_stream(image_id)  # note the await -- see below
async for chunk in stream:
    ...

await images.close()
# or: async with AsyncZeroBucket(database_url=...) as images: ...
```

Built on **psycopg3's own native async mode** (`AsyncConnection`,
`AsyncConnectionPool`) -- not the third-party `asyncpg` package, despite
that being the name that sat on this roadmap for a while. This library
is built on psycopg3, which already ships a real async driver using the
exact same SQL, schema, and connection string as the sync client; adding
`asyncpg` on top would mean maintaining two SQL layers against two
different drivers for the same feature, for no benefit to an async
FastAPI/Django-async caller. **Zero new dependencies** were needed --
`psycopg[binary]` and `psycopg_pool` were already required.

`AsyncZeroBucket` has every feature the sync `ZeroBucket` has. Since 0.33.0 that
includes `connection=` transaction participation (passing your own open async
connection so a `put()`/`get()`/`delete()` commits or rolls back with the rest
of your transaction); see [Transactions with `AsyncZeroBucket`](#transactions-with-asynczerobucket).

Since 0.32.0 the async client also has `before_get`/`before_put` access-control
hooks (with `context=`), `optimize=True` (with `max_width=`, `format=`,
`quality=`) and custom `validator=`, all behaving exactly as on the sync client
(they share one implementation of the per-image work). The one difference: a
hook may be a plain function **or** an `async def` one, so it can consult your
database or an auth service without blocking the event loop:

```python
async def before_get(image_id: str, context: dict | None) -> bool:
    return await user_owns_image(context["user_id"], image_id)

images = AsyncZeroBucket(database_url=DATABASE_URL, before_get=before_get)
image = await images.get(image_id, context={"user_id": 42})
```

Since 0.30.0 all three async adapters (PostgreSQL, SQLite, MySQL) also
support `dedup=True` (content-addressed storage) and `object_storage=` tiering
with `await tier_to_object_storage(image_id)`, the same as the sync adapters
and, as there, not both at once (`ValueError`). The tiering SDK (boto3) is
blocking, so every call to it runs in a worker thread and never stalls the event
loop. The async and sync adapters share their tables, so an image stored or
tiered by one is readable by the other. As in the sync adapters,
`tier_to_object_storage()` keeps the row (PostgreSQL, MySQL) or the whole
database file's write lock (SQLite) held for the duration of the upload.

Since 0.27.0 all three async adapters (PostgreSQL, SQLite, MySQL) support
the `on_operation` observability hook and automatic retry/backoff
(`max_retries`, `retry_base_delay`), with the same names and defaults as
the sync adapters. `AsyncZeroBucket(database_url=...)` accepts them
directly; with `backend=...`, pass them to that backend's constructor.

Two implementation details worth knowing:

- **Image validation, optimization and file reading run via `asyncio.to_thread()`.**
  Pillow has no async API, so decode/validate/optimize/checksum work is offloaded
  to a thread rather than blocking the event loop -- only the actual
  database round trips get a genuinely non-blocking driver underneath.
  A nice side effect: `put_many()`'s per-item validation runs
  _concurrently_ across a thread pool via `asyncio.gather`, not
  serially in a Python loop the way the sync client's does.
- **`get_stream()` must be `await`ed before you iterate it** -- it's a
  coroutine that _returns_ an async iterator, not an async generator
  itself:

  ```python
  stream = await images.get_stream(image_id)  # raises ImageNotFoundError here
  async for chunk in stream:
      ...
  ```

  This is deliberate, not an oversight: if `get_stream()` were itself an
  async generator function, Python wouldn't run any of its code --
  including the not-found check -- until the first `async for`
  iteration, which would be a confusing surprise (calling the method
  looks like it should fail immediately for a bad id, the way the sync
  version does). Awaiting first makes the not-found check happen exactly
  when you call it, same as everywhere else in this library.

**Windows:** psycopg3's async mode cannot run under Windows' default
`ProactorEventLoop` -- it needs a `SelectorEventLoop` instead. This is a
documented psycopg3 limitation, not something specific to this library.
`AsyncZeroBucket` detects the wrong loop up front and raises a clear,
immediate `StorageError` telling you how to fix it, rather than letting
the connection pool retry silently and time out ~10+ seconds later with
a generic, unhelpful error. Fix it once, before calling `asyncio.run()`:

```python
import asyncio

# Python 3.12+:
asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)

# Python 3.11:
asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
asyncio.run(main())
```

Linux and macOS are unaffected -- their default event loop is already
compatible.

### Object-storage tiering

Postgres storage has a real, honestly-stated ceiling (see
[Limitations](#limitations)): as a table of images grows into the tens
or hundreds of GB, backups get slower, replication lag grows, and
database storage costs more per GB than object storage does. Tiering is
the release valve for the minority of users who actually hit that
ceiling -- **it's opt-in, changes nothing for anyone who doesn't use
it**, and doesn't reverse ZeroBucket's core promise (small/medium
collections still just live in Postgres, forever, for free).

```python
from zerobucket import ZeroBucket, ObjectStorage

store = ObjectStorage(
    "my-bucket",                      # must already exist -- see below
    aws_access_key_id="...",          # or omit both to use boto3's own
    aws_secret_access_key="...",      # standard credential resolution
    region_name="us-east-1",
)
images = ZeroBucket(database_url=DATABASE_URL, object_storage=store)

image_id = images.put("large_scan.jpg")
images.tier_to_object_storage(image_id)   # moves bytes: Postgres -> S3

# Everything below behaves EXACTLY the same as before tiering:
image = images.get(image_id)              # fetched from S3, transparently
images.delete(image_id)                   # cleans up both the row and the S3 object
```

**Scope decisions made explicitly, not by default** (each was actually
asked and decided, not assumed):

- **S3-compatible only, via `boto3`** -- covers AWS S3 itself plus
  anything speaking the same API (Cloudflare R2, MinIO, Backblaze B2,
  DigitalOcean Spaces). `boto3` is an OPTIONAL dependency
  (`pip install zerobucket[s3]`) -- importing `zerobucket` itself never
  requires it; only constructing an `ObjectStorage` does.
- **Explicit migration, not automatic.** `put()` never silently tiers
  anything based on size -- new images always land in Postgres, exactly
  like before this feature existed. Something -- you, a script, or the
  `zerobucket tier` CLI command below -- calls
  `tier_to_object_storage(image_id)` deliberately. This mirrors
  `migrate_classic_to_dedup()`'s existing pattern: nothing happens
  automatically, you (or a scheduled job) run it when you decide to.
- **Fully transparent reads.** `get()`, `get_many()`, `get_stream()`,
  `stream_to()`, `metadata()`, `exists()` all work identically whether a
  given image's bytes live in Postgres or in object storage -- your
  application code never needs a separate code path. `delete()`
  additionally cleans up the object-storage copy when deleting a tiered
  image. That cleanup can never make the delete fail (see "Tiered images
  and `delete(connection=...)`" below).
- **Not available in dedup mode in this first pass.** Combining
  content-addressed storage (one blob shared by many ids) with tiering
  (a specific blob's bytes living in one place or the other) was judged
  a meaningfully bigger, riskier design problem than tiering classic-
  mode rows -- `ZeroBucket(dedup=True, object_storage=...)` raises
  `ValueError` immediately at construction, rather than failing
  confusingly later.

**Safety guarantee worth being explicit about:** `tier_to_object_storage()`
uploads to object storage _inside_ the same database transaction as the
row lock and the update that flips where the bytes live. If the upload
fails for any reason, the whole transaction rolls back and the row is
left completely untouched -- still fully in Postgres, exactly as if
tiering had never been attempted. There is no window where an image's
bytes exist in neither location, and no window where a row claims to be
tiered but the upload never actually completed. The tradeoff for that
guarantee: a Postgres row-level lock is held for the entire duration of
the upload (a real network call) -- a deliberate simplicity/safety
choice for what's meant to be an infrequent, explicitly-triggered
maintenance operation, not a hot request path. A concurrent
read/delete/tier call on that _same_ image blocks until it finishes;
every other row is completely unaffected.

`ObjectStorage` does **not** create the bucket for you, unlike
Postgres's `auto_migrate=True` schema creation -- bucket creation
involves choices (region, versioning, encryption, lifecycle policies,
public-access blocking) that are yours to make deliberately for
anything touching real object storage and real money. Create the bucket
yourself first.

`get_stream()` on a tiered image is actually a genuine capability
_upgrade_, not just parity: it delegates to real S3 byte-Range requests
under the hood, rather than the Postgres-backed path's substring()-based
approach (see [Streaming reads/writes](#streaming-readswrites-for-large-files)).

If a _different_ `ZeroBucket` instance -- pointed at the same database,
but constructed without `object_storage=` -- ever encounters a row that
some other instance already tiered, it raises a clear `StorageError`
rather than silently returning nothing or corrupted data. Make sure
every process that might read tiered images is configured with the same
bucket/credentials used to tier them.

### SQLite support

`SQLiteBackend`/`AsyncSQLiteBackend` store images in a local SQLite
file instead of Postgres, with the same features as the Postgres
adapters apart from the differences listed below. Use them via the existing
`backend=` override (there's no dedicated `sqlite://` connection-string
auto-detection in either constructor yet):

```python
from zerobucket import ZeroBucket, SQLiteBackend

images = ZeroBucket(backend=SQLiteBackend("images.db"))
image_id = images.put("photo.jpg")
image = images.get(image_id)
```

```python
from zerobucket import AsyncZeroBucket, AsyncSQLiteBackend

images = AsyncZeroBucket(backend=AsyncSQLiteBackend("images.db"))
image_id = await images.put("photo.jpg")
```

What works, sync: `put`/`put_many`/`get`/
`get_many`/`metadata`/`delete`/`delete_many`/`exists`, `get_stream()`/
`stream_to()`, `tier_to_object_storage()` (pass `object_storage=` to
`SQLiteBackend` the same way you would to `PostgresBackend`),
`dedup=True` (content-addressed storage with reference counting, same
schema shape and behavior as the Postgres adapter's dedup mode -- see
[Deduplication](#deduplication)), and the `before_get`/`before_put`
access-control hooks (which live entirely in the client layer and work
identically regardless of backend).

```python
images = ZeroBucket(backend=SQLiteBackend("images.db", dedup=True))
```

What works today, async (`AsyncSQLiteBackend`, `pip install
zerobucket[sqlite-async]`): core CRUD + `get_stream()`/`stream_to()`,
and, since 0.30.0, `dedup=True` and `object_storage=` tiering
(`tier_to_object_storage()`) -- the same scope `AsyncPostgresBackend` and
`AsyncMySQLBackend` have, deliberately kept consistent between the async
adapters.

**`on_operation` and retry (0.27.0), sync and async SQLite:** the same
`max_retries` / `retry_base_delay` / `on_operation` knobs as the other
adapters. Only lock contention (`SQLITE_BUSY`/`SQLITE_LOCKED`) is
retried, as a whole-operation re-run. SQLite already waits up to 10 s per
attempt inside the engine, so a lock that is truly stuck can take up to
`(max_retries + 1) x 10 s` to fail; pass `max_retries=0` for the old
single wait. Since Python 0.35.0 this covers `get_stream()` and
`tier_to_object_storage()` too, on both the sync and async backends; see the
last bullet below for how.
`dedup=True` combined with `object_storage=` raises `ValueError` at construction --
same restriction as the Postgres adapter; combining content-addressed
storage with tiering is out of scope for both.

Three real, verified differences worth knowing before you rely on
identical behavior across backends -- not theoretical ones:

- **`tier_to_object_storage()` locks the whole database file, not just
  one row, for the duration of the upload.** SQLite has no per-row
  locking at all (it's a single-writer database); this backend uses
  `BEGIN IMMEDIATE` to preserve the same "failed upload leaves the row
  completely untouched" safety guarantee Postgres's `SELECT ... FOR
UPDATE`-based version has, but `BEGIN IMMEDIATE` is a coarser lock --
  every other write to every other row blocks until the upload
  finishes (reads are unaffected; WAL mode allows concurrent readers
  alongside a writer). On Postgres, tiering one image never blocks
  writes to any other row.
- **Sync `get_stream()` survives a concurrent delete mid-stream,
  instead of raising.** On Postgres, each chunk is a separate round
  trip, so a row
  deleted by another connection mid-stream causes the next chunk fetch
  to see nothing and raise `StorageError`. On SQLite, this backend
  holds one connection open for the whole stream, and its read
  transaction (`blobopen()`'s) gives it a consistent WAL-mode snapshot of the row
  as it was when streaming began -- a concurrent delete doesn't
  interrupt an in-progress stream; it completes with the full, correct
  original bytes.
- **Async `get_stream()` does NOT share that survival guarantee --
  it raises, matching Postgres.** `aiosqlite` doesn't expose
  `blobopen()` at all, so `AsyncSQLiteBackend.get_stream()` is built on
  repeated `substr()` range queries instead (like the Postgres async
  adapter's `substring()`-based version), one query per chunk. A
  concurrent delete mid-stream is therefore observed and raises
  `StorageError` -- the sync and async SQLite backends genuinely behave
  differently from each other for this exact scenario, not just
  differently from Postgres. Confirmed directly with a dedicated test
  for each, not assumed consistent just because both are "SQLite."

Every SQLite operation reports to `on_operation` and retries lock contention,
sync and async alike (from 0.35.0; before that, sync `get_stream()` and both
`tier_to_object_storage()` versions did neither). Two details on streams and
tiering:

- `get_stream()` reports one `get_stream` event for the size lookup plus one per
  chunk read, as on Postgres and async SQLite. Only the lookup is retried: the
  stream holds one connection and one read snapshot, so replaying a chunk read
  cannot help. The time you spend between chunks is not counted in the events.
  Streaming a tiered image reports only the lookup (the bytes come from S3).
- `tier_to_object_storage()` reports one event per call. A retry replays the whole
  transaction, including the upload; that is safe because the object key is the
  image id, so the retry overwrites the same object with the same bytes. Upload
  failures are not retried, only SQLite lock errors.

### MySQL support

**`MySQLBackend` (sync) is now at full feature parity with
`PostgresBackend`**: core CRUD, streaming, tiering, dedup mode,
connection pooling, `on_operation` metrics, and automatic retry/backoff
(same knobs and defaults as Postgres throughout). `AsyncMySQLBackend`
covers core CRUD + streaming + pooling + `on_operation` metrics and
automatic retry/backoff (since 0.27.0), and `dedup=True` and
`object_storage=` tiering (since 0.30.0) -- matching
`AsyncPostgresBackend`/`AsyncSQLiteBackend`'s own scope.

```bash
pip install zerobucket[mysql]          # sync
pip install zerobucket[mysql-async]    # async (add zerobucket[mysql] too if you also use the sync backend)
```

**MySQL 8.0 and its default login.** A MySQL 8.0 user is created with `caching_sha2_password`, and on a connection without TLS
both drivers (PyMySQL for the sync backend, asyncmy for the async one) need the `cryptography` package for it. Without it,
connecting fails with `'cryptography' package is required for sha256_password or caching_sha2_password auth methods`. Fix it with
`pip install cryptography`, or create the user `WITH mysql_native_password`. MariaDB and `mysql_native_password` users never need it.

```python
from zerobucket import ZeroBucket, MySQLBackend

images = ZeroBucket(backend=MySQLBackend("mysql://user:pass@localhost:3306/mydb"))
image_id = images.put("photo.jpg")
image = images.get(image_id)
```

```python
from zerobucket import AsyncZeroBucket, AsyncMySQLBackend

images = AsyncZeroBucket(backend=AsyncMySQLBackend("mysql://user:pass@localhost:3306/mydb"))
image_id = await images.put("photo.jpg")
image = await images.get(image_id)
```

```python
from zerobucket import ObjectStorage

store = ObjectStorage("my-bucket", region_name="us-east-1")
images = ZeroBucket(backend=MySQLBackend("mysql://...", object_storage=store))
images.tier_to_object_storage(image_id)   # or via the CLI's `zerobucket tier`

# Dedup mode -- content-addressed storage, mutually exclusive with object_storage=
dedup_images = ZeroBucket(backend=MySQLBackend("mysql://...", dedup=True))
```

Seven genuine, verified MySQL/MariaDB-specific design divergences,
documented directly in `adapters/mysql.py`/`adapters/mysql_async.py`
rather than left to be discovered:

- **No `RETURNING`.** MariaDB 10.5+ supports it; real MySQL 8.0 does
  not, on any statement. `put()`/`put_many()` don't need it (the id is
  generated in Python before the insert, same as SQLite).
  `delete_many()`/`tier_to_object_storage()` use `SELECT ... FOR
UPDATE` immediately before the statement that follows, inside one
  transaction, instead -- the row lock closes the same race a
  `RETURNING`-based statement would close, just as two statements
  instead of one. Dedup mode's ref-count decrement hits the same wall
  a second way: `SELECT ref_count ... FOR UPDATE`, compute the new
  value in Python, then `UPDATE`, rather than one atomic
  RETURNING-based decrement.
- **Indexes are declared inline inside `CREATE TABLE IF NOT EXISTS`**,
  not via a separate `CREATE INDEX IF NOT EXISTS`. Real MySQL 8.0 does
  not support `IF NOT EXISTS` on `CREATE INDEX` at all (MariaDB does).
  Inline declarations sidestep the incompatibility since the whole
  table, columns and indexes together, is created idempotently as one
  `CREATE TABLE IF NOT EXISTS` unit on both engines. The tiering
  migration itself checks `information_schema` directly for the same
  reason, rather than relying on `ADD COLUMN IF NOT EXISTS`.
- **Pooling comes from different places on each side, and neither
  gives you `pool_timeout` for free.** PyMySQL ships no pool (unlike
  psycopg), so sync `MySQLBackend` uses DBUtils' `PooledDB`
  (installed with `zerobucket[mysql]`); asyncmy ships its own, so
  `AsyncMySQLBackend` needs nothing extra. Neither library has an
  acquire timeout: DBUtils blocks forever or fails instantly, with
  nothing between. `pool_timeout` is therefore this library's own
  bounded wait (a capped-backoff retry loop on the sync side,
  `asyncio.wait_for` on the async side). Two DBUtils traps found by
  running the tests, both handled: it **silently re-runs a failed
  statement on a fresh connection** (it treats MySQL's lock-wait
  timeout and deadlock errors as "connection broke"), which would
  half-apply a multi-statement transaction, so that failover is
  disabled; and `PooledDB.close()` leaves the pool usable, so
  `close()` also sets a flag that makes later calls fail cleanly.
- **Retry classification is simpler than Postgres's needs to be, for a
  genuine driver-design reason.** Postgres checks `OperationalError`
  for connection loss PLUS a SQLSTATE set for deadlock/serialization
  failure, because psycopg raises those as separate exception classes.
  PyMySQL bundles connection loss, lock-wait-timeout, AND deadlock all
  under the single `OperationalError` class -- confirmed empirically
  (a genuine two-transaction deadlock, a genuine held-lock timeout),
  not assumed -- so one `isinstance` check is correct and sufficient.
  Retry happens at the whole-operation boundary (a retried attempt
  re-runs a multi-statement `work()` closure from scratch on a fresh
  connection), which is what makes it safe for dedup `put()`/
  `tier_to_object_storage()` and is NOT the same thing as the DBUtils
  statement-replay hazard disabled above. `AsyncMySQLBackend` has the
  same whole-operation retry since 0.27.0.
- **`tier_to_object_storage()`'s row lock is a REAL improvement over
  SQLite's equivalent, not just a different implementation of the same
  guarantee.** MySQL/MariaDB's InnoDB storage engine has genuine
  per-row locking (`SELECT ... FOR UPDATE`), so tiering one image
  never blocks writes to any other row -- exactly matching Postgres.
  SQLite has no row-level locking at all and has to fall back to
  locking the WHOLE database file (`BEGIN IMMEDIATE`) for the same
  safety guarantee (see [SQLite support](#sqlite-support) above).
  Confirmed with a dedicated, deterministic test, not assumed just
  because InnoDB is documented to support row locks.
- **MySQL's UPSERT syntax is spelled differently but gives the same
  atomicity guarantee.** Dedup mode's blob upsert uses `INSERT ... ON
DUPLICATE KEY UPDATE ref_count = ref_count + 1` (not Postgres's/
  SQLite's `ON CONFLICT ... DO UPDATE`) -- verified with 20 concurrent
  threads upserting the same checksum producing `ref_count == 20`
  exactly, not assumed correct just because the syntax is InnoDB's
  documented UPSERT form.
- **`AsyncMySQLBackend` uses `asyncmy` (since 0.37.0; it used `aiomysql` before).** aiomysql has not kept pace with PyMySQL:
  aiomysql 0.3.2 (October 2025, still its latest release) imports internal PyMySQL names that PyMySQL 1.2.x removed or
  poisoned, so with PyMySQL 1.2.x every upload failed (re-checked against PyMySQL 1.2.4 in November 2026). That forced a
  `PyMySQL<1.2.0` pin on the async extra. asyncmy implements the protocol itself and depends on nothing, so the pin is gone, and
  `pip install zerobucket[mysql-async]` no longer needs PyMySQL at all. It is a compiled extension, which is why it was passed
  over originally, but it now ships prebuilt wheels for CPython 3.10 to 3.15 on Windows, macOS (Intel and Apple silicon) and
  Linux (glibc and musl, x86_64 and aarch64), so installing it needs no compiler. Since 0.30.0 `AsyncMySQLBackend` accepts
  `object_storage=`, so it can read tiered images; without it, reading one raises a clear `StorageError` that says what is
  missing.

### Serving from a web API

```python
from flask import Flask, Response

app = Flask(__name__)
images = ZeroBucket(database_url=DATABASE_URL)

@app.route("/images/<image_id>")
def serve_image(image_id):
    image = images.get(image_id)  # raises ImageNotFoundError -> 404, handle as usual
    return Response(image.data, mimetype=image.mime_type)
```

No manual decoding, no Base64, no internal transformation. `image.data`
is the same bytes you'd get from `open(path, "rb").read()`.

### Streaming reads/writes for large files

`get()` always returns the complete image as one `bytes` object -- fine
for typical avatar/photo-sized uploads, but it means the full image sits
in Python memory (and gets copied around) even if all you're doing is
piping it straight back out to an HTTP response. `get_stream()` avoids
that:

```python
for chunk in images.get_stream(image_id, chunk_size=1024 * 1024):
    response.write(chunk)

# or, equivalently, let ZeroBucket do the loop:
total_bytes = images.stream_to(image_id, response, chunk_size=1024 * 1024)
```

Implemented via repeated `substring(data FROM offset FOR length)` range
queries -- only one chunk is ever held in Python memory at a time, and it
works identically in classic and dedup mode. `stream_to()` writes
straight to anything with a `.write(bytes)` method (an open file, a
FastAPI/Flask response, a socket) and returns the total byte count.

Two honest limitations, worth knowing before you reach for this:

- **This is a Python-side memory optimization, not a Postgres-side one.**
  The server still handles the full stored value the way it always has
  for a BYTEA column (TOAST detoast, etc.) -- `get_stream()` doesn't
  change what Postgres does, only what your application process holds
  onto while consuming the result.
- **It's not HTTP range/partial-content support.** The full image is
  still transferred every time, just paced out in pieces instead of
  handed over all at once -- there's no way to ask for "just bytes
  200-400" of a stored image. Range-request support is a separate,
  not-yet-built roadmap item (it was blocked on this streaming work
  landing first; it's unblocked now, just not built).

On the write side, `put()` reads a file-like input (an open file, a
framework upload object) in bounded chunks and rejects an oversized
upload as soon as it's read one byte past `max_bytes`, instead of first
buffering the whole thing into memory. This bounds peak memory for a
_rejected_ oversized upload -- it does not turn `put()` into unbounded-
size streaming ingestion, since checksum computation and image
validation (Pillow decode) both require the complete bytes for anything
that's actually within the cap. `bytes`/path input is unaffected --
those are already fully in memory (or a single `read_bytes()` call)
before `put()` sees them.

Concurrency note: without `connection=` spanning the whole `get_stream()`
call, each chunk is its own round trip with no snapshot isolation across
chunks. If the row is deleted mid-stream by something else, the next
chunk fetch raises `StorageError` rather than silently handing back a
short/truncated stream -- pass your own open `connection=` (see
[Transactions](#transactions)) if you need a guaranteed-consistent read
across the whole stream despite concurrent writers.

### Access control

By default, anything with a `database_url` and an id can read or write
any image -- there's no notion of ownership or permissions built in.
`before_get`/`before_put` hooks let you plug in your own authorization
check without ZeroBucket needing to know anything about your users,
sessions, or auth system (on `AsyncZeroBucket`, since 0.32.0, the hooks work
the same way and may also be `async def` functions):

```python
def before_get(image_id: str, context: dict | None) -> bool:
    return context is not None and owns(context["user_id"], image_id)

def before_put(context: dict | None) -> bool:
    return context is not None and context.get("user_id") is not None

images = ZeroBucket(
    database_url=DATABASE_URL,
    before_get=before_get,
    before_put=before_put,
)

images.get(image_id, context={"user_id": current_user.id})  # -> AccessDeniedError if denied
images.put(file, context={"user_id": current_user.id})
```

`context` is whatever you pass at the call site -- ZeroBucket never
looks inside it, it's purely yours to define. Denied calls raise
`AccessDeniedError` and never reach the database (no wasted validation
work for `put()`, no wasted round trip for `get()`).

What's gated and what isn't:

- **`before_get`** gates `get()`, `get_many()` (evaluated once per id,
  independently -- different ids in one batch can belong to different
  owners), `get_stream()`/`stream_to()` (evaluated once per call, not
  once per chunk), and `metadata()`.
- **`before_put`** gates `put()` and `put_many()` (evaluated ONCE for
  the whole batch, not once per item -- `context` represents who's
  making the call, not per-item data, so a denial rejects the entire
  batch rather than partially processing it).
- **`exists()` is deliberately NOT gated.** A bare existence check
  returns no image data or metadata, which was judged low-sensitivity
  enough not to need authorization by default. Gate it yourself at the
  call site if your use case needs that.
- **A malformed id never reaches your hook.** Ids are always UUIDs, so a
  string that isn't one (for example `"garbage"` taken from a URL) can
  never exist: it is "not found" (`ImageNotFoundError`, or
  `error="not found"` for that item in `get_many()`) and `before_get` is
  never called with it. Your hook therefore only ever sees well-formed
  UUIDs (or a `uuid.UUID` object, if that is what you passed) and can use
  the id in SQL without validating it first. _(Before 0.26.0 the hook
  received the raw string, and the PostgreSQL backends raised
  `StorageError` for a malformed id on every operation, including
  `exists()` and `delete()`; they now answer "not found" / `False`, like
  SQLite and MySQL always did.)_

The one behavior worth calling out explicitly: **if your hook raises an
exception instead of returning `True`/`False`, that exception propagates
(or is captured per-item for `get_many()`/reported for the whole batch
for `put_many()`) -- it is never caught and treated as an implicit
allow.** A hook that's broken or can't reach your auth backend fails
_closed_, not open. This is different from the `on_operation` hook (see
[Tuning and observability](#tuning-and-observability)), which is
fire-and-forget metrics where swallowing exceptions is the right, safe
default -- `before_get`/`before_put` are security decisions, where doing
that would be a real hole.

### Optimizing images (compression)

`optimize=True` unlocks metadata stripping, resizing, and quality-based
re-encoding -- off by default, so `put()` stores your exact input bytes
unless you opt in:

```python
image_id = images.put(
    "photo.jpg",
    optimize=True,
    max_width=1600,      # downscale if wider, aspect ratio preserved
    format="webp",       # optional re-encode target: "jpeg", "png", "webp"
    quality=90,           # 1-100, JPEG/WebP only; omit for data-backed defaults
)
```

Defaults (`quality=90` JPEG, `quality=88` WebP) aren't guessed -- they're
backed by real SSIM measurements across multiple content types. Typical
photos see 70-95% size reduction with no visible quality loss; dense
fine-texture content (foliage, fabric) sees smaller but still real gains.
**One thing this data caught: don't convert flat/graphic content (UI
screenshots, logos) to JPEG** -- it can make them _larger_, not smaller.
See [`benchmarks/COMPRESSION_RESULTS.md`](benchmarks/COMPRESSION_RESULTS.md)
for the full methodology and numbers.

## Supported formats

JPEG, PNG, WebP built in. Format is detected from file content, not from
filename extension or client-supplied MIME type.

**HEIC/HEIF** (the default format for iPhone photos) is supported via an
optional dependency, since it requires a native library and we don't want
to force that on everyone who doesn't need it:

```bash
pip install zerobucket[heic]
```

Once installed, HEIC works exactly like any other format -- `put()`
accepts it, content-sniffing detects it correctly, and `optimize=True,
format="jpeg"` converts it if you plan to serve images directly to
browsers (most browsers still can't display HEIC natively, unlike JPEG/
WebP/PNG). Without `zerobucket[heic]` installed, uploading a HEIC file
raises a clear error telling you to install the extra, rather than a
confusing "corrupted image" message.

## Transactions

By default, every `put()`/`get()`/`delete()`/`exists()`/`metadata()` call
uses its own separate, independently-committing database connection --
**not** whatever transaction your application might currently be in, even
if you're using the exact same database. This was verified directly
during development, not assumed: an image `put()` was shown to survive
even when a concurrent application transaction (on a different
connection) rolled back. If you're relying on "my image write rolls back
with the rest of my transaction" without doing anything extra, it
currently does not.

To make ZeroBucket participate in your own transaction -- so a `put()`
rolls back if the rest of your write fails, avoiding an orphaned image
row with no corresponding application record -- pass your own open
`psycopg` connection via `connection=`:

```python
import psycopg

conn = psycopg.connect(DATABASE_URL)
conn.autocommit = False

try:
    with conn.cursor() as cur:
        cur.execute("INSERT INTO users (email) VALUES (%s) RETURNING id", (email,))
        user_id = cur.fetchone()[0]

    # Same transaction as the INSERT above -- if anything below raises,
    # neither the user row nor the image row will be committed.
    image_id = images.put(avatar_file, connection=conn)

    with conn.cursor() as cur:
        cur.execute("UPDATE users SET avatar_id = %s WHERE id = %s", (image_id, user_id))

    conn.commit()
except Exception:
    conn.rollback()
    raise
finally:
    conn.close()
```

**Tiered images and `delete(connection=...)`:** when you pass `connection=`
to `delete()` or `delete_many()`, the object-storage copy of a tiered image is
**not** removed, because only you know whether your transaction will commit
(deleting the object first would leave a rolled-back row pointing at nothing).
After you commit, remove it yourself with `ObjectStorage.delete(key)`. Without
`connection=`, the object is removed automatically after the row delete commits.

**A failed cleanup never fails the delete (0.29.0).** The row is deleted first, so
once `delete()` or `delete_many()` returns the image is gone: `exists()` is
`False` and `get()` raises `ImageNotFoundError`. If removing the object from the
bucket then fails (the service is down, the credentials expired, the bucket was
removed), nothing is raised, because that would tell you the image still exists
when it does not. The only consequence is an orphaned object left in the bucket,
which costs a few cents and is not a data-integrity problem. The failure is
reported to your `on_operation` callback as an event named
`"object_storage_delete"` with `success=False` and the error text, so you can
alert on it and clean the orphan up later. A successful cleanup is reported the
same way with `success=True`. Before 0.29.0 the same failure raised
`StorageError` after the row was already gone.

Without `connection=`, this is exactly the "orphaned upload, DB row never
got created" class of bug that a separate object-storage service is also
prone to -- the _possibility_ of avoiding it is one of the real
advantages of storing images in your primary database, but only when you
actually use `connection=` to get it. It isn't automatic.

### Transactions with `AsyncZeroBucket`

Since 0.33.0 every `AsyncZeroBucket` method (`put`, `put_many`, `get`, `get_many`,
`get_stream`, `stream_to`, `metadata`, `exists`, `delete`, `delete_many`,
`tier_to_object_storage`) takes the same `connection=` as the sync client, with
the same rules: the call runs once on **your** connection, never commits, is
never retried, still reports an `on_operation` event, and leaves the connection
open. Without it, nothing changes. Pass the async connection type of the
database you use, opened for the **same database** the client points at:

```python
import psycopg

async with await psycopg.AsyncConnection.connect(DATABASE_URL) as conn:
    cur = await conn.execute("INSERT INTO users (email) VALUES (%s) RETURNING id", (email,))
    user_id = (await cur.fetchone())[0]
    image_id = await images.put(avatar_file, connection=conn)  # same transaction
    await conn.execute("UPDATE users SET avatar_id = %s WHERE id = %s", (image_id, user_id))
# leaving the block commits both; an exception inside it rolls both back
```

Per database:

- **PostgreSQL**: a `psycopg.AsyncConnection` (autocommit off, the default).
- **MySQL/MariaDB**: an `asyncmy.Connection` opened with `autocommit=False`
  (asyncmy's default); with autocommit on, every statement commits at once and
  there is no transaction to take part in.
- **SQLite**: an `aiosqlite.Connection`. SQLite allows one writer at a time, so
  while your connection holds an open write transaction, every other writer
  (including a plain `put()` without `connection=`) waits and then fails with
  "database is locked" once their busy timeout runs out. Keep the transaction
  short, and give your own connection a sensible `timeout=` in
  `aiosqlite.connect()` (the library's own connections wait 10 seconds).
- **`tier_to_object_storage(connection=...)`** is the one call that does not
  simply join your transaction on every database. On PostgreSQL and MySQL it
  does (the row lock and the update roll back with you; an object already
  uploaded stays in the bucket). On SQLite it runs its own `BEGIN IMMEDIATE ...
COMMIT` on your connection, exactly as the sync adapter does, so open that
  connection with `isolation_level=None`; it commits (or rolls back) its own
  transaction and does not close your connection.
- **Tiered images and `delete(connection=...)`**: as on the sync client, the
  object-storage copy is not removed while you hold the transaction; remove it
  yourself after you commit.

A custom backend written before 0.33.0 (one whose methods have no
`connection=`) keeps working: `AsyncZeroBucket` only passes `connection=` when
you give one, and passing one to such a backend raises `TypeError`.

## Retry behavior

Transient database errors (connection drops, deadlocks, serialization
failures) are automatically retried with exponential backoff -- up to 3
times by default, configurable:

```python
images = ZeroBucket(
    database_url=DATABASE_URL,
    max_retries=5,          # default: 3. Set to 0 to disable entirely.
    retry_base_delay=0.2,   # default: 0.1 seconds, doubles each retry, capped at 2s, plus jitter
)
```

**Important interaction with `connection=`:** automatic retry only
applies when ZeroBucket is using its own internal connection pool (the
default). If you pass your own `connection=` to participate in your own
transaction, that call is retried **zero** times, regardless of
`max_retries` -- retrying a statement on a connection you're managing
yourself could silently corrupt your transaction's semantics (a
serialization failure normally means restarting the _whole_ transaction
from your application's perspective, not replaying one statement inside
it). That decision has to stay yours when you hold the connection.

Not every database error is retried -- only ones verified to represent a
genuinely transient condition (SQLSTATE-classified: serialization
failures, deadlocks, connection-level failures, admin shutdown). A
constraint violation or bad query is never retried, since it would fail
identically every time.

## Custom content types (PDFs and beyond)

ZeroBucket validates everything as an image by default -- unchanged, and
that stays true for every existing caller. For content ZeroBucket
doesn't natively understand, pass your own validator to `put()`:

```python
from zerobucket import ZeroBucket
from zerobucket.validators.pdf import PDFValidator

images = ZeroBucket(database_url=DATABASE_URL)
pdf_validator = PDFValidator()

doc_id = images.put(pdf_bytes, validator=pdf_validator)
doc = images.get(doc_id)  # get() needs zero special-casing -- always has
print(doc.mime_type)  # "application/pdf"
```

Everything else works identically regardless of which validator produced
a row: `connection=` (transactional atomicity), automatic retry,
`put_many()`/`get_many()`/`delete_many()`, `exists()`, `delete()`. This
isn't incidental -- `width`/`height` were already nullable in the schema
and the `Image` type before this feature existed (only images have
natural dimensions), so the entire read path needed zero changes to
support non-image content; only `put()`/`put_many()` needed the hook.

**Why this instead of native PDF support?** A PDF is a categorically
richer, more dangerous format to fully secure than a raster image
(embeddable JavaScript, forms, launch actions) -- absorbing that
directly into ZeroBucket's core would mean either quietly under-securing
it or meaningfully expanding what "database-native image storage"
promises to guarantee. The pluggable hook lets you opt into that
tradeoff explicitly, for the content type you actually need, without
ZeroBucket claiming to have solved PDF security for you.

**Write your own validator** by implementing `ContentValidator`:

```python
from zerobucket import ContentValidator, ValidatedContent

class MyValidator(ContentValidator):
    def validate(self, data: bytes, *, max_bytes: int) -> ValidatedContent:
        if len(data) > max_bytes:
            raise MyValidationError("too big")
        # ... your own content-sniffed checks here ...
        return ValidatedContent(mime_type="application/x-my-format", size_bytes=len(data))
```

`optimize=True` is incompatible with `validator=` and raises immediately
if both are given -- the resize/re-encode pipeline is Pillow-based and
image-specific.

See [`zerobucket/validators/pdf.py`](https://github.com/KedarGhadyalji/ZeroBucket/blob/main/packages/python/src/zerobucket/validators/pdf.py)
for a complete reference implementation, including an explicit note on
what it does and doesn't protect against.

## Deduplication

Opt-in content-addressed storage: byte-identical uploads share one
underlying stored copy, reference-counted, with the bytes actually
deleted only when the last referencing id is deleted.

```python
images = ZeroBucket(database_url=DATABASE_URL, dedup=True)

id1 = images.put("photo.jpg")
id2 = images.put("photo.jpg")  # identical content

# Two distinct, independently-usable ids, as always --
assert id1 != id2
# -- but the bytes are stored exactly once, referenced twice.

images.delete(id1)  # the stored bytes survive -- id2 still references them
images.get(id2)     # still works fine

images.delete(id2)  # NOW the bytes are actually deleted (last reference gone)
```

**Why this defaults to `False`:** enabling it requires an actual schema
change -- content lives in a separate `zerobucket_blobs` table (keyed by
checksum, with a `ref_count`), referenced by `zerobucket_image_refs`.
These are deliberately **different tables** from classic mode's
`zerobucket_images` -- flipping `dedup=True` does not retroactively
touch, migrate, or dedupe any existing classic-mode data, and the two
modes can safely coexist against the same database (proven by a
dedicated test, not just claimed).

**Verified before being built, not assumed:** the underlying
`INSERT ... ON CONFLICT DO UPDATE` upsert pattern was tested under real
concurrent load (20 threads incrementing the same counter) before any
application code was written on top of it -- confirmed race-safe, zero
lost updates. A further test exercises this through the real
`ZeroBucket` client with 15 concurrent `put()` calls for identical
content and confirms the final reference count is exact.

### Migrating existing classic-mode data

```python
from zerobucket import ZeroBucket, migrate_classic_to_dedup

dedup_images = ZeroBucket(database_url=DATABASE_URL, dedup=True)
summary = migrate_classic_to_dedup(dedup_images._backend)
# SQLite: ZeroBucket(backend=SQLiteBackend("app.db", dedup=True))
# MySQL/MariaDB: ZeroBucket(backend=MySQLBackend(MYSQL_URL, dedup=True))
print(summary)
# {'images_migrated': N, 'distinct_blobs_created': M, 'duplicate_references_found': N-M,
#  'already_migrated_skipped': K, 'tiered_rows_skipped': T}
```

**Non-destructive** -- copies every row from the classic
`zerobucket_images` table into the dedup tables, preserving every
existing id exactly (so anything already referencing those ids keeps
working), and does not modify or delete the original table. Verify the
result, then clean up the old table yourself once you're confident.
Safe to re-run: ids already present in the dedup tables are skipped (and
not counted twice in any blob's `ref_count`), so a second run only picks up
classic rows added since the first. Tiered rows (bytes in object storage,
NULL `data`) are skipped and reported as `tiered_rows_skipped`, since dedup
mode has no tiering; they stay untouched in the classic table. Rows stream
from the server in batches (`batch_size=200`), so memory use does not grow
with table size. The migration is still one transaction: all rows, or none.

Since 0.31.0 `migrate_classic_to_dedup()` works on PostgreSQL, SQLite and
MySQL/MariaDB (before that, only on PostgreSQL), with the same arguments and
the same result on each. What differs:

- **SQLite** runs the copy in one `BEGIN IMMEDIATE` transaction, so it holds
  SQLite's single write lock until it finishes: other writers to that file wait
  (up to the busy timeout), readers do not. Two migrations started at once
  cannot race; the second waits and then finds every id already migrated.
- **MySQL/MariaDB** takes a named lock (`GET_LOCK`) before the transaction
  begins and releases it only after the commit, so two migrations started at
  once cannot race there either. It is the same lock name the npm package
  uses, so a Python and a Node migration of one database also exclude each
  other.
- **PostgreSQL** takes a transaction-level advisory lock, released at commit or
  rollback, so two migrations started at once cannot race either: the second
  waits and then finds every id already migrated. It is the same lock the npm
  package takes, so a Python and a Node migration of one database exclude each
  other here too. (Before 0.34.0 there was no lock, and the second of two
  simultaneous runs failed with a unique-key error and rolled back; nothing was
  double-counted.)
- On SQLite and MySQL/MariaDB the image bytes are copied inside the database
  and never pass through Python; PostgreSQL streams the rows through Python in
  batches of `batch_size`.
- **All three databases keep both `created_at` and `updated_at`** of every
  migrated row, and report one `migrate_to_dedup` event to `on_operation`
  (success or failure). Before 0.34.0 the PostgreSQL migration kept only
  `created_at` (the migrated rows' `updated_at` became the time of the
  migration) and reported no event.
- `batch_size` must be at least 1 (a `ValueError` otherwise), and the backend
  must have been created with `dedup=True` (a `StorageError` otherwise).

**Migrated on PostgreSQL before 0.34.0?** The classic table is never modified,
so it still holds the original `updated_at` of every image. This one statement
copies it over; it is safe to run more than once:

```sql
UPDATE zerobucket_image_refs r
SET updated_at = c.updated_at
FROM zerobucket_images c
WHERE c.id = r.id;
```

It changes nothing except `updated_at`, and only restores values that the
migration overwrote.

## Tuning and observability

Two things worth knowing before you try to optimize anything: how to
tune the connection pool, and how to actually measure what's happening.

**Pool sizing** was previously hardcoded; now configurable:

```python
images = ZeroBucket(
    database_url=DATABASE_URL,
    pool_min_size=2,    # default: 1
    pool_max_size=10,   # default: 5 -- raise this under real concurrent load
    pool_timeout=15,    # default: 10 -- seconds to wait for a pooled connection
)
```

**`on_operation`** is a callback fired after every storage operation
completes (success or failure), with timing, retry count, and error
info -- wire it to whatever metrics backend you actually use (Prometheus,
StatsD, plain logging). ZeroBucket doesn't ship a specific integration,
deliberately, to keep the core dependency footprint small:

```python
from zerobucket import ZeroBucket, OperationEvent

def on_operation(event: OperationEvent) -> None:
    print(f"{event.operation}: {event.duration_seconds:.3f}s "
          f"success={event.success} retries={event.retry_count}")
    # or: my_metrics_client.histogram(f"zerobucket.{event.operation}.duration", event.duration_seconds)

images = ZeroBucket(database_url=DATABASE_URL, on_operation=on_operation)
```

`operation` is one of `"put"`, `"put_many"`, `"get"`, `"get_stream"`,
`"get_many"`, `"get_metadata"`, `"delete"`, `"delete_many"`, `"exists"`,
`"migrate"`, `"tier_to_object_storage"`, `"info"`, `"list_images"` and
`"object_storage_delete"` (a tiered image's object being removed after its
row was deleted; `success=False` there means an orphaned object was left in
the bucket, and the delete itself still succeeded) -- dedup-mode operations report the same names as their
classic-mode counterparts, since from a metrics perspective it's still
logically the same operation regardless of storage mode underneath. Note
that a single `get_stream()` call emits one `get_metadata` event (the
initial size/not-found lookup) followed by one `get_stream` event _per
chunk fetched_, not one event for the whole call -- each is a genuinely
separate round trip, consistent with every other operation being
measured per round trip rather than per logical method call.

A subtle but important point, worth being explicit about: `get()` on a
missing id reports `success=True` in the event (the _database query_
succeeded -- it correctly found no matching row) even though `get()`
itself then raises `ImageNotFoundError` to the caller. The event
measures the storage operation, not your application-level outcome.

**Safety guarantee, tested directly:** an exception raised inside your
`on_operation` callback is caught and silently ignored -- a bug in your
metrics code can never break a real image operation. This also means
such bugs won't be visible to you unless you test the callback itself
separately.

## Size limits

Default maximum: **8 MiB per image**, configurable via `max_bytes=`.

This isn't an arbitrary number -- see
[`benchmarks/RESULTS.md`](benchmarks/RESULTS.md) for measured latency and
memory cost across image sizes. In short:

| Range      | Behavior                                                                                              |
| ---------- | ----------------------------------------------------------------------------------------------------- |
| up to ~1MB | Sub-50ms writes, sub-10ms reads, no measurable memory pressure. Feels like any other database write.  |
| 1-5MB      | Fine for occasional uploads (avatars, scans, product photos). Noticeable latency under load.          |
| 5-8 MiB      | Real latency and memory cost per request. Usable, but don't put it in a tight request loop.           |
| above 8 MiB  | Rejected by default. Raise `max_bytes` if you understand the tradeoff, or use object storage instead. |

The table above is measured on the Python package. The npm package is measured separately: see
[`benchmarks/node/RESULTS.md`](benchmarks/node/RESULTS.md) (latency, memory, event-loop impact) and
[`benchmarks/node/COMPRESSION_RESULTS.md`](benchmarks/node/COMPRESSION_RESULTS.md). Since npm 0.10.0 its `put()` is on par
with Python's for images of 1MB and up on the same machine.

## Limitations

Be honest with yourself about whether ZeroBucket fits your workload:

- **Not for large files or high-volume media, unless you tier them.**
  `get_stream()`/`stream_to()` avoid holding a full image in _Python_
  memory during a read, but Postgres itself still handles the full
  stored value the same way it always has for a BYTEA column -- there is
  no true reduction in server-side memory/IO cost for anything still
  living in Postgres, and no CDN. [Object-storage tiering](#object-storage-tiering)
  is the escape hatch for images that outgrow this -- opt-in, explicit,
  and doesn't change anything for images you don't tier. If you're
  serving millions of images a day or storing video, use S3 (or
  similar) directly instead of routing through Postgres at all.
- **Deduplication exists but is opt-in, not automatic.** By default
  (`dedup=False`), uploading the same image twice still stores it twice
  -- pass `dedup=True` for content-addressed, reference-counted storage.
  See the [Deduplication](#deduplication) section above.
- **Image optimization is opt-in.** By default ZeroBucket stores what
  you give it: it validates and rejects bad input and doesn't transform
  good input. Pass `optimize=True` to strip metadata, resize and
  re-encode on `put()` (see
  [Optimizing images (compression)](#optimizing-images-compression)).
- **Three databases, nothing else.** ZeroBucket works with PostgreSQL,
  SQLite and MySQL/MariaDB (see [SQLite support](#sqlite-support) and
  [MySQL support](#mysql-support)). The storage layer is abstracted so
  other databases could be added without touching application code, but
  no other adapter exists.
- **Storing bytes in BYTEA does not compress them further than they
  already are.** JPEG/WebP files are already near-maximum entropy;
  Postgres's TOAST compression does essentially nothing to them (see
  benchmark results). ZeroBucket saves you _infrastructure_, not
  storage bytes.

## Public API and stability

This is the surface 1.0.0 freezes. After 1.0.0, changing anything listed here needs a major version; anything else may change in
any release.

**Covered:**

- Everything in `zerobucket.__all__`: the clients `ZeroBucket` and `AsyncZeroBucket`, the six backends, `ObjectStorage`,
  `ContentValidator`, the exceptions, the result types, and `migrate_classic_to_dedup()`.
- The CLI: its commands, options and exit codes.
- The custom-backend contract, below.

**Rules the test suite enforces** (`tests/test_public_api.py`), so they cannot drift by accident:

- Only the first argument of a constructor can be positional (`SQLiteBackend(path, ...)`, `ZeroBucket(database_url, ...)`);
  every option after it is keyword-only, so options can be added without breaking anyone's call.
- `ZeroBucket` and `AsyncZeroBucket` have the same methods with the same parameters, and the async ones are coroutines.
- Every name in `__all__` exists.

**Not covered:** names that start with an underscore, the wording of error messages, and anything that is neither in
`zerobucket.__all__` nor documented in this README.

### Writing a custom backend

Subclass `StorageBackend` (or `AsyncStorageBackend`, whose methods are `async def`) and implement its ten abstract methods:
`put`, `put_many`, `get`, `get_many`, `get_metadata`, `get_stream`, `exists`, `delete`, `delete_many` and `close`. Both base
classes and the two record types the methods use, `StoredRecord` and `StoredRecordMetadata`, are imported from `zerobucket`.
Every method takes an optional `connection=` (a backend with no transactions ignores it).

```python
import uuid
from zerobucket import StorageBackend, StoredRecord, ZeroBucket


class MemoryBackend(StorageBackend):
    def __init__(self):
        self.rows = {}

    def put(self, *, data, mime_type, original_filename, size_bytes, width, height,
            checksum_sha256, connection=None):
        image_id = str(uuid.uuid4())
        self.rows[image_id] = StoredRecord(image_id, data, mime_type, original_filename,
                                           size_bytes, width, height, checksum_sha256)
        return image_id

    def get(self, image_id, *, connection=None):
        return self.rows.get(image_id)

    # ...and the other eight methods. A complete, working version (about 50 lines) is
    # `_MemoryBackend` in tests/test_public_api.py.


images = ZeroBucket(backend=MemoryBackend())
```

What a custom backend does **not** get:

- The built-in backends have methods beyond these ten (`info()`, `list_images()`, `tier_to_object_storage()`, and the dedup and
  migration machinery). They are not part of the contract. Calling `tier_to_object_storage()` on a client whose backend lacks
  it raises `AttributeError`.
- The constructor options that configure a backend (`dedup`, `max_retries`, `retry_base_delay`, the `pool_*` options,
  `auto_migrate`, `on_operation`, `object_storage`) only apply when ZeroBucket builds the backend from `database_url`. With
  `backend=`, passing any of them raises `ValueError` (as does passing `database_url` as well): configure the backend itself,
  for example `SQLiteBackend(path, dedup=True)`. An option left at its default is fine. `max_bytes`, `max_pixels`,
  `allowed_formats`, `before_get` and `before_put` belong to the client and work with any backend.

## Project structure

```
zerobucket/
├── packages/
│   ├── python/          # the core zerobucket package
│   │   ├── src/zerobucket/
│   │   │   ├── client.py       # the public ZeroBucket class
│   │   │   ├── async_client.py # AsyncZeroBucket
│   │   │   ├── validation.py   # content-based format/size/corruption checks
│   │   │   ├── object_storage.py # S3-compatible tiering
│   │   │   ├── exceptions.py
│   │   │   ├── types.py        # Image, ImageMetadata
│   │   │   ├── cli.py          # zerobucket init/migrate/info/verify/tier
│   │   │   └── adapters/
│   │   │       ├── base.py           # StorageBackend interface (sync)
│   │   │       ├── postgres.py       # sync Postgres implementation
│   │   │       ├── sqlite.py         # sync SQLite implementation
│   │   │       ├── mysql.py          # sync MySQL/MariaDB implementation
│   │   │       ├── base_async.py     # AsyncStorageBackend interface
│   │   │       ├── postgres_async.py # async Postgres implementation
│   │   │       ├── sqlite_async.py   # async SQLite implementation
│   │   │       └── mysql_async.py    # async MySQL/MariaDB implementation
│   │   └── tests/
│   ├── typescript/      # the npm zerobucket package (same API, same databases)
│   └── django-zerobucket/  # separate package: Django Storage backend adapter
│       ├── src/django_zerobucket/
│       │   ├── storage.py      # ZeroBucketStorage(Storage)
│       │   ├── views.py        # ServeImageView, AsyncServeImageView
│       │   ├── urls.py / urls_async.py  # the sync / async serving route
│       │   ├── signals.py      # connect_cleanup(): opt-in image cleanup
│       │   ├── admin.py        # tier_selected_images admin action
│       │   └── management/commands/  # zerobucket_info/verify/tier
│       └── tests/
├── benchmarks/
│   ├── run_benchmark.py
│   ├── RESULTS.md
│   └── node/                 # npm package benchmarks: runner, compression/SSIM sweep, results
├── docs/
└── examples/
    ├── zerobucket_integration/   # Python full-stack example (Flask)
    └── node-integration/         # npm full-stack example (node:http); `npm run verify` checks it end to end
```

## Development

```bash
cd packages/python
pip install -e ".[dev]"
pytest                 # unit tests run standalone; integration tests need
                        # ZEROBUCKET_TEST_DATABASE_URL pointed at a real Postgres
ruff check src/ tests/
```

## CLI

```bash
zerobucket init      # create the zerobucket_images table and indexes if missing
zerobucket migrate   # currently the same as init -- no versioned migrations yet
zerobucket migrate --to-dedup   # copy classic images into the dedup tables
zerobucket info      # image count, total size, on-disk size, breakdown by format
zerobucket verify    # re-checksum every stored image to detect corruption
zerobucket verify --sample 100   # check a random sample instead of everything
zerobucket verify --bucket my-bucket   # also verify images tiered to object storage
zerobucket tier IMAGE_ID --bucket my-bucket             # tier a single image
zerobucket tier --all --bucket my-bucket                # tier every untiered image
zerobucket tier --min-size 2000000 --bucket my-bucket    # tier images >= 2MB
zerobucket tier --older-than 90 --bucket my-bucket       # tier images older than 90 days
zerobucket tier --all --bucket my-bucket --dry-run       # preview without doing it
```

Since 0.28.0 the CLI works on **PostgreSQL, SQLite and MySQL/MariaDB**, in
classic **and** dedup mode, the same as the npm package's CLI. Choose the
database with one of:

```bash
zerobucket info --database-url postgresql://user:pass@localhost/mydb
zerobucket info --database-url mysql://user:pass@localhost/mydb     # mariadb:// also works
zerobucket info --sqlite ./images.db
zerobucket info --sqlite ./images.db --dedup                        # the dedup-mode tables
```

or set `ZEROBUCKET_DATABASE_URL` / `ZEROBUCKET_SQLITE_PATH` in the environment
(a flag beats the environment; setting both variables is an error until you
pass a flag to choose). A `mysql://` or `mariadb://` URL selects MySQL/MariaDB
(`pip install zerobucket[mysql]`); anything else is treated as PostgreSQL.
Exit codes: 0 success, 1 problems found or an operation failed, 2 usage or
connection error.

`info` also understands the two modes: in dedup mode it reports the distinct
blobs and the physical bytes saved, and in classic mode it reports how many
images are tiered to object storage. `tier` is not available with `--dedup`
(a deduplicated blob can be shared by many images).

`verify` skips images tiered to object storage and says how many it skipped;
pass `--bucket` (plus `--endpoint-url`/`--region`/credentials, the same
options as `tier`) to check those too -- their bytes are read back from the
bucket and checksummed like any other.

`migrate --to-dedup` works on all three databases since 0.31.0 (before that the
Python CLI accepted only PostgreSQL). On SQLite it refuses a database file that
does not exist, instead of creating an empty one. It also refuses when classic
images are tiered to object storage
(their bytes are not in the database to copy); pass `--skip-tiered` to skip
them and migrate the rest. It never modifies the classic table.

`verify` exits with status 1 if any mismatches are found (and prints
which image IDs), so it's usable as a cron job or CI check, not just an
interactive command. It streams one image's bytes at a time rather than
loading the whole table into memory -- safe to run against a large table.

`tier` requires `pip install zerobucket[s3]` (boto3) -- every other
command still needs nothing beyond the base install. It's the single-id
form of `tier_to_object_storage()` when given an id, or the reference
"backfill script" implementation (see
[Object-storage tiering](#object-storage-tiering)) when given `--all`/
`--min-size`/`--older-than` instead -- combine those to narrow a bulk
run, add `--limit N` to cap how many it processes in one go, and
`--dry-run` to see what would be tiered without touching anything.
`--min-size`/`--older-than`/`--all` only ever select rows not already
tiered; re-running the same bulk command is safe and just reports
everything already handled as skipped, not an error. `--endpoint-url`,
`--region`, `--aws-access-key-id`, and `--aws-secret-access-key` mirror
`ObjectStorage`'s own constructor arguments (see that section) --
credentials fall back to boto3's standard resolution if omitted.
Exits with status 1 if anything failed to tier, same convention as
`verify`.

## Operations

Running this with real, growing data? See
[`docs/OPERATIONS.md`](docs/OPERATIONS.md) for backup strategy (your
nightly `pg_dump` will include every image byte unless you split it out)
and autovacuum tuning notes specific to a BYTEA-heavy table.

## Roadmap

Checked items are built; unchecked ones are open. Tracked honestly rather than implied:

- [x] `migrate_classic_to_dedup()` and `zerobucket migrate --to-dedup` on SQLite and MySQL/MariaDB in the Python package (0.31.0; the npm package has them since 0.11.0)
- [x] `AsyncZeroBucket` `connection=` transaction participation (0.33.0; with it the async client has everything the sync client has)
- [x] `AsyncZeroBucket` `before_get`/`before_put` hooks, `optimize=True` and custom `validator=` (0.32.0)
- [x] TypeScript/npm package with an equivalent API: `zerobucket@0.11.0` ships PostgreSQL, SQLite and MySQL/MariaDB (each in classic + dedup mode), streaming/ranges, hooks, HTTP helpers, S3 tiering, HEIC, a CLI and `migrateClassicToDedup()` on all three databases (see `packages/typescript/`)
- [x] Optional resize/format-conversion pipeline (`optimize=True, max_width=...`)
- [x] Optional HEIC/HEIF support (`pip install zerobucket[heic]`)
- [x] Transaction participation via `connection=` (put/get/delete/exists/metadata)
- [x] Deduplication with reference counting (opt-in, `dedup=True`)
- [x] SQLite and MySQL adapters -- `SQLiteBackend`/`AsyncSQLiteBackend` at feature parity with `PostgresBackend`/`AsyncPostgresBackend` as of 0.19.0 (see [SQLite support](#sqlite-support)); `MySQLBackend` at full feature parity with `PostgresBackend` (including pooling and retry/metrics) as of 0.25.0, `AsyncMySQLBackend` matching `AsyncPostgresBackend`'s scope (see [MySQL support](#mysql-support)). SQLite has no pool by design (local file).
- [x] CLI (`zerobucket init`, `zerobucket migrate`, `zerobucket info`, `zerobucket verify`, `zerobucket tier`) on PostgreSQL, SQLite and MySQL/MariaDB, classic and dedup
- [x] Optional object-storage backend for files that outgrow the database tier (`tier_to_object_storage()`, S3-compatible via `boto3` -- see [Object-storage tiering](#object-storage-tiering))
- [x] Async client support (`AsyncZeroBucket`, via psycopg3's native async mode -- see [Async support](#async-support) for why this isn't literally the `asyncpg` package despite the name here historically)
- [x] Batch operations (`put_many`/`get_many`/`delete_many`)
- [x] Retry/backoff policy for transient database errors
- [x] `before_get(image_id, context) -> bool` / `before_put(context) -> bool` authorization hooks
- [x] Pluggable content validators (`put(validator=...)`) -- includes a PDF reference implementation
- [x] Streaming reads/writes for large files (`get_stream()`/`stream_to()`; bounded-read writes)
- [x] Django integration package (`django-zerobucket` -- Storage backend for `FileField`/`ImageField`, see [`packages/django-zerobucket`](packages/django-zerobucket))
- [x] Configurable connection pool sizing (`pool_min_size`/`pool_max_size`/`pool_timeout`)
- [x] `on_operation` observability hook (per-operation timing, retry count, success/failure)
- [ ] Byte-range reads in the Python package (`get_stream(range=...)`) and in the Django serving view, which answers a `Range` request with the whole image. The npm package already has them: `getStream(id, { range })` and `206`/`416` from `createImageHandler()`.
- [ ] After 1.0: tiering-aware URLs, meaning presigned object-storage URLs and a way to ask where an image is stored.

## License

MIT
