# Changelog

All notable changes to this project are documented here. This project
now ships two independently-versioned packages -- entries are labeled
with which one they apply to. The core `zerobucket` package's version
history continues below unbroken; `django-zerobucket` starts its own
version sequence from 0.1.0.

## django-zerobucket [1.0.0rc1] - 2026-12-08

**The release candidate for 1.0.0.** No code changed since 0.5.0. Install it with `pip install --pre django-zerobucket`: a plain
`pip install` still gives 0.5.0 until 1.0.0 is out.

### Changed

- **Depends on `zerobucket>=1.0.0rc1,<2`** (and `zerobucket[s3]` likewise), so it needs the core package's release candidate, and
  stays inside the 1.x line.
- The classifier is now "Development Status :: 4 - Beta". At 1.0.0 it becomes "5 - Production/Stable".
- What 1.0.0 freezes is the README's "Public API" table: the storage class, the two serving views and their `cache_control` option,
  the URL modules, the admin action, the signal hooks, `aclose_async_clients`, the two settings and the three management commands.

### Verified

- 129 tests pass on Python 3.11 with Django 5.2.20, 3.12 with 6.0.11, and 3.14 with 6.1.4, against PostgreSQL 16, with both packages
  installed at their 1.0.0rc1 versions (so the new `zerobucket>=1.0.0rc1,<2` requirement resolves). Both distributions build and pass
  `twine check`; the wheel says Requires-Python >=3.11.

## npm `zerobucket` [1.0.0-rc.1] - 2026-12-08

**The release candidate for 1.0.0.** Install it with `npm install zerobucket@next`. It is published under the `next` dist-tag, so
`npm install zerobucket` keeps giving 0.13.0 until 1.0.0 is out. No library code changed since 0.13.0.

### Breaking

- **The `@aws-sdk/client-s3` peer range is now `>=3.980.0`** (it was `>=3.500.0`), and `libheif-js` is `>=1.17.1` (1.17.0 was never
  published). A weekly check of the oldest versions the peer ranges allow, with everything they pull in, found that every
  `@aws-sdk/client-s3` older than 3.980.0 depends on `@smithy` packages that carry a published advisory with no fix in their own
  release line (GHSA-6475-r3vj-m8vf; `npm audit` on 3.501.0 reports 14 findings, 3.975.0 and 3.978.0 still report 6). It was found
  by testing the 468 published versions from 3.501.0 to 3.1186.0: 3.980.0 is the first whose whole tree is clean, and every later one
  is. The other five peers (`pg`, `better-sqlite3`, `mysql2`, `sharp`, `libheif-js`) are clean at their floors, transitive
  dependencies included. Anyone who runs `npm install @aws-sdk/client-s3` already gets a fixed version; only a pinned older one
  gets a peer-dependency warning. The README says so.

### Changed

- The README's status line says release candidate, its "Differences from the Python package" table gains the HTTP serving and byte
  range rows, and the CLI's top-level `migrate` help line says what `--to-dedup` does (both from the Python 0.39.0 audit).

### Repo and CI (no effect on the package)

- **The publish workflow now chooses the dist-tag.** A prerelease version goes to `next` and a stable one to `latest`. Before, it ran a
  bare `npm publish`: npm 11 (which the workflow uses) refuses a prerelease without `--tag`, and npm 10 would have made it `latest`
  without a word (both checked). It also prints the dist-tags afterwards.
- **The publish workflow no longer configures an npm token.** The first real use of the trusted-publishing route, for this release,
  failed with `E404 Not found` on the publish request: `actions/setup-node`'s `registry-url` writes an `.npmrc` line
  `_authToken=${NODE_AUTH_TOKEN}` and sets `NODE_AUTH_TOKEN` to the placeholder `XXXXX-XXXXX-XXXXX-XXXXX`, so npm sent that fake token
  instead of doing the OIDC exchange, and the registry reports "not authorised" as "not found". Every earlier version had been published
  by hand, so this route had never been exercised. `registry-url` is gone, and a new first step fails the run with a plain message if
  any npm token is configured (an `.npmrc` `_authToken` or `NODE_AUTH_TOKEN`), instead of failing late and confusingly.
- A weekly **dependency audit** workflow (see the Python 1.0.0rc1 entry).

### Verified

- Typecheck and build pass; `zerobucket --version` prints `1.0.0-rc.1`; the lockfile is in sync (`npm install --package-lock-only`
  changes nothing); `npm pack` is 20 files, 310.3 kB. The 0.13.0 suite results stand, since no library code changed.

## Python `zerobucket` [1.0.0rc1] - 2026-12-08

**The release candidate for 1.0.0.** Install it with `pip install --pre zerobucket`: a plain `pip install` still gives 0.39.0 until
1.0.0 is out. No code changed since 0.39.0. What 1.0.0 freezes is listed in the README's "Public API and stability" section; it is
frozen unless a release candidate turns up a problem, so anything that surprises you is worth an issue.

### Changed

- The classifier is now "Development Status :: 4 - Beta". At 1.0.0 it becomes "5 - Production/Stable".
- The READMEs say how to install the release candidate.

### Repo and CI (no effect on the packages)

- **A weekly dependency audit** (`.github/workflows/audit.yml`, with `scripts/audit_dependencies.py`). A dependency range sets the OLDEST
  version a user can install, so that is the version that has to be free of published advisories, and no tool that looks at what is
  installed (`npm audit` on a lockfile, Dependabot) ever checks it. This one audits, for the Python packages and the npm peer
  dependencies, the oldest versions the ranges allow *with the dependencies they pull in*, and the newest; plus the npm development tree
  at moderate and above. It runs weekly, when a range changes on main, and on demand, and is deliberately not part of the pull-request
  checks, so a new advisory never turns an unrelated PR red. Django's floor is the one it skips on purpose: Django's security patch levels
  are for the application to keep up with. CONTRIBUTING.md describes it.
- No `dependabot.yml`, deliberately: these packages declare ranges with no Python lockfile, and Dependabot's pip handling rewrites a
  range's lower bound to the latest release, which would undo the floors set in 0.38.0; the only lockfile is for development tools, which
  the audit covers.

### Verified

- The audit, run for real: the oldest allowed Python versions with their dependencies (16 packages) and the newest a fresh install
  resolves (20 packages) have no known vulnerabilities, on Python 3.14; as a control, the old `Pillow==10.0.0` floor makes it fail. The
  npm peers are clean at their oldest and newest versions after the `@aws-sdk/client-s3` floor change above.
- The whole suite passes on Python 3.14 at the release-candidate version: 1005 passed, 2 skipped, against PostgreSQL 16, MySQL 8.0.46 and an
  S3 server (3.11 to 3.14 passed at 0.38.0, and no code changed since). Both distributions build, pass `twine check`, and say
  `Version: 1.0.0rc1`, `Requires-Python: >=3.11` and Beta.

## django-zerobucket [0.5.0] - 2026-12-05

**The serving views now do HTTP caching**, like the npm package's HTTP handler: they were a full download on every request.

### Added

- **A strong `ETag`** on both `ServeImageView` and `AsyncServeImageView`: the image's SHA-256, which never changes for a given id.
- **`304 Not Modified`** for a matching `If-None-Match` (also `*`, a weak tag, or a list), answered after the metadata lookup and
  **before any image bytes are read**, so a browser that already has the image costs one small query. A failed `If-Match` is a `412`.
- **`Cache-Control: private, no-cache`** by default (always revalidate, never stored by a shared cache: safe for images behind
  `login_required`), and **`X-Content-Type-Options: nosniff`**. Change the header with the `cache_control` class attribute or
  `as_view(cache_control="public, max-age=31536000, immutable")`; an empty string sends none. It survives the async view's WSGI fallback.
- A "Caching" section in the README, and `cache_control` in its Public API table.
- `tests/test_http_caching.py` (13 tests), including that a 304 never reaches `get_stream()`.

### Changed

- **Every `200` from the views now carries three more headers** (`ETag`, `Cache-Control`, `X-Content-Type-Options`). Browsers that used to
  refetch an image now revalidate it. If a shared cache or CDN sits in front and the images are public, set `cache_control` to a
  `public` value: the default has `private`, which such caches will not store.

### Not changed

- **Byte ranges are still not supported**: a `Range` request gets the whole image with a `200`, which HTTP allows. The npm package's HTTP
  handler does support them. This is now stated in the README.

### Verified

- 129 tests pass on Python 3.11 with Django 5.2.20, 3.12 with 6.0.11, and 3.13 and 3.14 with 6.1.4, against PostgreSQL 16.

## Python `zerobucket` [0.39.0] - 2026-12-05

**`backend=` plus an option that would be ignored is now an error.** Before, `ZeroBucket(backend=b, dedup=True)` was accepted and did
nothing: the options that configure a backend only act when ZeroBucket builds the backend itself from `database_url`.

### Breaking

- **`ZeroBucket` and `AsyncZeroBucket` raise `ValueError` when `backend=` is given together with `database_url`, or with any of
  `dedup`, `max_retries`, `retry_base_delay`, `pool_min_size`, `pool_max_size`, `pool_timeout`, `auto_migrate`, `on_operation` or
  `object_storage` set to a non-default value.** The message names every offending option and says to pass them to the backend's own
  constructor (`SQLiteBackend(path, dedup=True)`). An option left at its default is fine, and `max_bytes`, `max_pixels`,
  `allowed_formats`, `before_get` and `before_put` still work with any backend, since the client applies those itself. Nothing in
  this repository, its tests, examples or docs combined them; code that did was running without the option.

### Added

- 25 tests in `tests/test_public_api.py`: every option is rejected on both clients, all offenders are named at once, `database_url` plus
  `backend=` is rejected, defaults and the client's own options are accepted, and the defaults table cannot drift from the constructors.

### Documentation

- The README's "Public API and stability" section now says `backend=` rejects these options (it said they were ignored).
- The npm README: the "Differences from the Python package" table gains **HTTP serving** and **Byte ranges** rows (the npm handler
  has `ETag`/`304`, `Range`/`206`/`416`, `HEAD`; the Python side has no ranges, and the Django view has `ETag`/`304` from
  django-zerobucket 0.5.0), and "Status: early (0.8.x)" now says pre-1.0.
- The Python README no longer calls SQLite "experimental, in progress". The root README's Roadmap is no longer headed "Not yet built"
  over a list of finished items: it now lists the two open ones (byte ranges in Python and Django, tiering-aware URLs after 1.0), and
  "8MB" is "8 MiB", which is what the limit is.

### Verified

- The whole suite: 1005 passed, 2 skipped on Python 3.12 against PostgreSQL 16, MySQL 8.0.46 and an S3 server. The new tests also pass on
  3.11 and 3.14. No existing test combined `backend=` with such an option.
- The README audit behind the documentation fixes: every link and anchor resolves, all 44 Python and 13 TypeScript README examples
  match the real APIs (the TypeScript ones compiled with `tsc` against the built types), and the documented defaults match the code.

## django-zerobucket [0.4.0] - 2026-12-05

Follows the core package's new Python floor, adds Django 6.1, and writes down which import paths are public.

### Changed

- **Breaking: requires Python 3.11 or newer** (it was 3.10) and **`zerobucket>=0.38.0`** (it was 0.33.0). The core package no longer
  supports Python 3.10; see its 0.38.0 entry.
- **Django 6.1 is now tested**, next to 5.2 and 6.0 (Django 6.1 was released on 5 August 2026). `Django>=5.2` is unchanged: security
  patch levels of Django are for your project to keep up with.
- **The public import paths are documented** (a new "Public API" section in the README), and each of those modules now declares
  `__all__`: `storage`, `views`, `admin`, `signals` and `apps`. Nothing was renamed or moved.

### Added

- `tests/test_public_api.py` (9 tests): the documented names exist and are exactly what each module declares public, and both URL
  modules expose the `django_zerobucket` namespace the storage reverses.

### Verified

- 116 tests pass on Python 3.11 with Django 5.2.20, Python 3.12 with 6.0.11, and Python 3.13 and 3.14 with 6.1.4, against
  PostgreSQL 16 (the CI matrix, which now has these four jobs).

## Python `zerobucket` [0.38.0] - 2026-12-05

The release before the 1.0.0 release candidates: it raises the dependency floors to versions with no published security advisories,
which also ends Python 3.10, and finishes the public API.

### Breaking

- **Requires Python 3.11 or newer.** Python 3.10 reached end of life in October 2026, and the only Pillow release with no published
  security advisories (13.0.0) does not support it.
- **Dependency floors raised to versions with no published advisories** (checked against PyPI's vulnerability data): `Pillow>=13.0.0`
  (it was `>=10.0`; Pillow 10.0.0 has 81 advisory records, some of them the same issue under two IDs), `pillow-heif>=1.3.0` in the
  `heic` extra (it was `>=0.13`, which has 1), and `PyMySQL>=1.1.1` in the `mysql` extra (it was `>=1.1`, which has 2). Pillow parses
  the untrusted bytes you upload, so this is the dependency that matters most. If your project pins an older Pillow, upgrade it.

### Added

- **`ZeroBucket(auto_migrate=...)`.** `AsyncZeroBucket` and all six backends had it; the sync client did not, so
  `ZeroBucket(database_url=...)` could not turn off migrate-on-first-use. The default (`True`) is unchanged.
- **`PostgresBackend` is exported from `zerobucket`**, like the other five backends (it was only importable from
  `zerobucket.adapters`).
- **The custom-backend contract is public and frozen for 1.0.** `StorageBackend`, `AsyncStorageBackend`, `StoredRecord` and
  `StoredRecordMetadata` are exported from `zerobucket` (`AsyncStorageBackend` is now also in `zerobucket.adapters`). The README has
  a new "Public API and stability" section, with how to write a custom backend and what one does not get.
- `tests/test_public_api.py` (17 tests), so the public surface cannot drift by accident: every name in `__all__` exists; only the
  first constructor argument can be positional on every backend and client (this was already true, and is now enforced); the sync
  and async clients have the same methods and parameters; and a complete custom backend, written from the top-level imports alone,
  stores, reads, streams and deletes an image.

### Changed

- **CI tests Python 3.11, 3.12, 3.13, 3.14 and 3.15** (it was 3.10 to 3.12, although `requires-python` allowed anything newer), the
  classifiers say the same, and the Django job covers Django 5.2, 6.0 and 6.1. The lint target is Python 3.11. Two lint rules that
  only suggest newer spellings (`datetime.UTC`, the builtin `TimeoutError`) are switched off for now rather than changing eight files.
- `OperationEvent` and `DEFAULT_STREAM_CHUNK_SIZE` are now defined in `zerobucket.types` (they were in `adapters/postgres.py`, although
  they are top-level public). They are still importable from `zerobucket` and from `zerobucket.adapters.postgres`; the only
  difference is `OperationEvent.__module__`.
- The CLI's `migrate` help no longer says "currently: same as init" without mentioning `--to-dedup`. (The npm CLI's help gets the
  same fix in its next release.)
- The dev extra installs `scikit-image` only below Python 3.15, which it has no wheels for yet; `tests/test_optimization.py`, the one
  module that uses it, skips itself when it is missing.
- Comments and docstrings in the SQLite adapter no longer say 3.10 is supported. The `substr()` fallback for a Python without
  `blobopen()` stays, now only exercised by `tests/test_sqlite_stream_fallback.py`.

### Verified

- The whole suite passes on Python 3.11, 3.12, 3.13 and 3.14: 980 passed, 2 skipped on each, against PostgreSQL 16, MySQL 8.0.46
  and an S3 server.
- Python 3.15 is not settled by this: the newest 3.15 available here is 3.15.0b4, and `cryptography` 51.0.1 does not load on it
  (every one of the 230 failure messages is that, in PyMySQL, asyncmy or moto). The other 611 tests pass there. CI, which runs the
  final 3.15, will tell.
- Not run here: Windows, which CI covers.

### Not changed, on purpose

- With `backend=`, the constructor options that configure a backend (`dedup`, `max_retries`, the `pool_*` options, `on_operation`,
  `object_storage`, `auto_migrate`) are ignored, not rejected. This is now documented. Rejecting them would be a behaviour change.

## Python `zerobucket` [0.37.0] - 2026-12-04

**`AsyncMySQLBackend` now uses `asyncmy` instead of `aiomysql`, and the `PyMySQL<1.2.0` pin is gone.** aiomysql 0.3.2 (still its latest
release) imports internal PyMySQL names that PyMySQL 1.2 removed or poisoned, so with PyMySQL 1.2.x every upload failed. That forced a
pin on the async extra that could never be lifted, because aiomysql has not moved. asyncmy implements the MySQL protocol itself and
depends on nothing, so no PyMySQL release can break it. The public API of `AsyncMySQLBackend` and `AsyncZeroBucket` is unchanged.

### Changed

- **Breaking: `zerobucket[mysql-async]` installs `asyncmy`, not `aiomysql`.** Run `pip install -U "zerobucket[mysql-async]"`. If you
  installed aiomysql by hand, install asyncmy instead (`pip install asyncmy`): the backend tells you so the first time it is used.
- **Breaking: a connection you pass as `connection=` must be an `asyncmy.Connection`** opened with `autocommit=False` (asyncmy's
  default), not an `aiomysql.Connection`. Nothing else about `connection=` changed.
- **Breaking, if you catch driver errors from the backend itself:** asyncmy raises its own exception classes (`asyncmy.errors`), not
  PyMySQL's (`pymysql.err`), which aiomysql re-exported. Errors that come back through `AsyncZeroBucket` as `StorageError` are the
  same as before. The retry rules are unchanged: connection loss, lock-wait timeout (1205) and deadlock (1213) are retried;
  integrity, programming and data errors are not.
- **`pip install zerobucket[mysql-async]` is now enough for the async backend.** It no longer needs `zerobucket[mysql]` (PyMySQL and
  DBUtils); add that extra only if you also use the sync `MySQLBackend`. Checked in a clean environment with neither installed.
- asyncmy is a compiled extension, which is why it was passed over originally. It now ships prebuilt wheels for CPython 3.10 to 3.15 on
  Windows, macOS (Intel and Apple silicon) and Linux (glibc and musl, x86_64 and aarch64), so installing it needs no compiler. The
  extra asks for `asyncmy>=0.2.18,<0.3`.
- The async pool now replaces a connection that has been idle for more than an hour (asyncmy's `pool_recycle`, 3600 s). aiomysql never did.
- **README: MySQL 8.0's default login needs `cryptography`.** `caching_sha2_password` on a connection without TLS needs the
  `cryptography` package, with asyncmy exactly as with PyMySQL and aiomysql before it (checked against MySQL 8.0.46: the error is
  `'cryptography' package is required for sha256_password or caching_sha2_password auth methods`; installing it, or using a
  `mysql_native_password` user, fixes it). Nothing new, but it was not documented, and MySQL 8.0 users will hit it.
- The development extra no longer caps PyMySQL (`PyMySQL>=1.1`): the cap only existed for aiomysql. The sync `MySQLBackend` was checked
  against PyMySQL 1.2.4.
- Removed the start-up check for an incompatible aiomysql and PyMySQL pair (`_pymysql_breaks_aiomysql()`) and its four tests: there is
  nothing left to check.

### Added

- A test that uploads and reads back an image through `AsyncMySQLBackend` while `pymysql.converters` is replaced by the same poison-pill
  strings that broke aiomysql, so the original failure is covered directly. A test that asyncmy does not import PyMySQL (in a fresh
  interpreter), and one for the start-up message when asyncmy is missing.

### Verified

- Against MariaDB 10.11, with PyMySQL 1.2.4 installed and aiomysql not installed: every MySQL test passes (272 passed with an S3 server
  for the tiering tests), and the rest of the suite passes.
- With real failures, not only injected ones: killing the connection on the server while a query is running raises
  `asyncmy.errors.OperationalError` (2013), which is retried and succeeds, with `retry_count` 1 in the metrics event; an idle pooled
  connection killed on the server is replaced silently; a syntax error is not retried.
- Against MySQL 8.0.46 with its default `caching_sha2_password` login: every MySQL test passes (246 passed), including the real
  lock-wait retry test.
- Not run here: Windows, which CI covers.

## npm `zerobucket` [0.13.0] - 2026-12-04

**Node 20 is no longer supported: the package now requires Node 22 or newer.** Node 20 reached end of life on 30 April 2026, and the
test runner this package uses, vitest 5, needs Node 22.12 or newer, so CI can no longer test on it. The library code is unchanged:
the fix to make was to say plainly what is supported and test only that. If you must stay on Node 20, stay on 0.12.1.

### Breaking

- **`engines.node` is `>=22`** (it was `>=20`). npm warns on install under Node 20 (and refuses, if `engine-strict` is set).
  Nothing else in the public API changed.

### Changed

- **The published `dist/` is built for Node 22** (`target: "node22"` instead of `"node20"`). Same library code; only the compile
  target changed.
- **Development tooling: vitest 2 to 5.** vitest 5 no longer bundles Vite, so `vite` 8 is now an explicit dev dependency. The test
  results are identical on Node 22, Bun 1.4.4 and Deno 2.9.6 (240 passed, 167 skipped without the PostgreSQL and S3 services,
  on both the old and new vitest). `npm audit` on the development tree went from 6 findings to 1 low-severity one (`esbuild`'s
  development server on Windows, which this package does not run; `tsup` still pins that `esbuild` line).
- **CI tests Node 22 and 24** (Node 20 removed from the matrix). The test setup no longer needs its Node 20 special cases:
  the SQLite tests always run, and the config that excluded them on older Node is gone.
- README, the node-integration example and the Node benchmark now say Node 22+.
- **README: how to install `better-sqlite3` from a lockfile.** `npm ci` runs `node-gyp rebuild` on it even though it ships
  prebuilt binaries (npm ignores the package's "no build needed" flag when it installs from a lockfile), which fails on a machine
  without a C++ toolchain, such as Windows without Visual Studio or a slim Docker image. The README now says to use
  `npm ci --ignore-scripts`. A plain `npm install` was never affected.

## Python `zerobucket` [0.36.0] - 2026-11-22

Faster PostgreSQL reads, sync and async: about 3x for large images. No API change and the same bytes and values come back.

### Changed

- **`get()`, `get_many()` and the chunk reads behind `get_stream()` now ask PostgreSQL for binary-format results** (`binary=True` on the
  three queries that return image bytes), in classic and dedup mode, in `PostgresBackend` and `AsyncPostgresBackend`. A `bytea` then
  arrives as the raw bytes instead of a hex string that psycopg has to decode. Measured on PostgreSQL 16 with psycopg 3.3.9 (C
  implementation), interleaved in one process: `get()` of a ~10 MB image 80.6 ms -> 23.4 ms (sync) and 79.6 ms -> 26.2 ms (async);
  ~1 MB 5.1 ms -> 1.8 ms; ~100 KB 0.46 ms -> 0.31 ms; `get_stream()` of ~10 MB 49 ms -> 19.5 ms. Peak memory reading a 25 MB row
  falls from 182 MB to 111 MB. In binary a bytea is `n` bytes on the wire instead of `2n + 2`, so a real network should favour it
  further (arithmetic, not measured). Queries that return no image bytes (metadata, exists, the stream size lookup) stay in text format,
  and so do the read in `tier_to_object_storage()` and the migration reads.

### Not done

- **The base64 idea (item #9 as first written) was measured and rejected: it is slower in Python, 1.19x to 1.41x the time of the
  existing text format at every size.** It helped the npm package because node-postgres decodes hex in JavaScript; psycopg's C
  implementation decodes hex quickly already. Binary results were not on the original list; they are what the measurement found.

### Added

- `benchmarks/bytea_read_formats.py` (modes `latency`, `library`, `memory`) and a "Reading bytea: text, base64 or binary" section in
  `benchmarks/RESULTS.md` with the full tables and caveats, plus a note by the old `Get` column that it was measured before this release.
- `tests/test_postgres_binary_reads.py` (16 tests): a spy on psycopg's cursors proves `binary=True` is sent on exactly the read queries
  (sync, async, classic, dedup, caller-supplied connection) and not on the others; and that values are unchanged for a filename with a
  quote and non-ASCII characters, a long filename, no filename, a PDF with NULL width and height, a tiered image whose `data` is NULL,
  and stream chunk sizes of 1000, 4096, n/3+1, n-1, n, n+1 and 10n.

### Verified

- A before/after snapshot of 108 results from every read path (sync classic, dedup and tiered; async classic and dedup; `get`,
  `get_many` with a missing id, `get_stream` at four chunk sizes) is identical.
- The full Python suite against real PostgreSQL 16, MariaDB 10.11 and an S3 server: 964 passed, 2 skipped (MySQL-only tests that do not
  apply on the PostgreSQL leg). The PostgreSQL tests also pass on Python 3.10 and with psycopg 3.1.0, the minimum the package declares.
  Removing `binary=True` from each of the six call sites in turn made tests fail every time.

## django-zerobucket [0.3.1] - 2026-12-02

A small fix to the sync serving view. No API change.

### Fixed

- **`ServeImageView` now answers 404, not 500, when an image is deleted between its two lookups.** The view reads the metadata first and
  then calls `get_stream()`, which checks existence eagerly. Only the first call was inside the `try`, so a delete landing between them
  raised an uncaught `ImageNotFoundError`. `AsyncServeImageView` already handled this; the two views now behave the same. A new test makes
  `get_stream()` raise after `metadata()` succeeds and expects a 404.

### Repo and CI (no effect on the packages)

- The PyPI publish workflow now passes `skip-existing: true`, so re-running it after a partial upload skips files PyPI already has
  instead of failing on them. (The npm workflow already handled this.)
- Added `.gitattributes` (`* text=auto eol=lf`) so files keep LF line endings. The published Python 0.35.0 wheel had Windows (CRLF) line
  endings because it was built from a Windows checkout.

## django-zerobucket [0.3.0] - 2026-11-21

Operations: opt-in image cleanup and an admin action to tier images. Tiering-aware URLs are not in this release (see the end).

### Added

- **`django_zerobucket.signals.connect_cleanup(Model, fields=None, *, delete=True, replace=True, check_references=True)`**, opt-in, per
  model, from `ready()`. It deletes a model's ZeroBucket images when an instance is deleted (including `QuerySet.delete()` and cascades),
  and the previous image when an instance is saved with a different one or the field is cleared. Because it deletes data it is
  conservative: nothing is deleted until the transaction commits (`transaction.on_commit`), so a rolled-back delete or save loses
  nothing; an image another row of the same model still uses is kept; only fields on a `ZeroBucketStorage` are ever touched, and naming
  any other raises `ImproperlyConfigured`; a failed deletion is logged (logger `django_zerobucket`) and never raises. Saving with
  `update_fields` that exclude the image skips the extra "what was the old image" query, and raw saves (fixtures) do nothing.
  `disconnect_cleanup(Model)` undoes it, and calling `connect_cleanup` again for the same model replaces the connection instead of
  stacking. Deleting a tiered image also removes its object-storage copy (core's `delete()` does that). `QuerySet.update()`,
  `bulk_update()` and raw SQL send no save signals, so they cannot trigger the replace half.
- **`django_zerobucket.admin.tier_selected_images`**, an admin action ("Move selected images to object storage") for
  `ModelAdmin.actions`. It tiers every ZeroBucket image field of the selected objects (or the ones named in the ModelAdmin's
  `zerobucket_fields`), counts moved / already tiered / not found / failed, shows the first error, and carries on past a failed image.
  It needs `object_storage` in the storage's `OPTIONS` and says so, changing nothing, if it is missing. Only users with the change
  permission are offered it. One click handles at most 100 objects (`ZEROBUCKET_ADMIN_TIER_LIMIT`, `None` for no limit) so an admin
  request cannot run for minutes; the message says when it stopped early and points at `manage.py zerobucket_tier --all`.
- `ZeroBucketStorage.tier_to_object_storage(name)`, the sync wrapper the action uses (True if moved, False if already tiered).
- Tests: `tests/test_cleanup.py` (28) and `tests/test_admin_action.py` (16), 106 in all with the existing 62. Each behaviour above was
  reverted in turn and a test failed (two tests were strengthened after a first round showed a mutation surviving). The admin action was
  also run through a real Django admin changelist POST, with the real messages framework, a real S3 server and a scratch database: the
  action was offered, 3 images moved and stayed readable, a second run said "3 already in object storage".

### Changed

- README: new "Cleaning up deleted and replaced images" and "Admin: move images to object storage" sections; the "no signal-based
  cleanup" bullet is gone (it was only a recipe before); the "no tiering-aware URLs" bullet now says why.
- Test app: a second model (`Album`, two optional ZeroBucket image fields and a file on another storage) and its migration.

### Fixed

- The 0.2.0 entry below is now dated 2026-11-21, the day it was published (it said 2026-11-19, written before the release).

### Not done

- **Tiering-aware URLs.** `storage.url()` still always points at the serving view, which serves an image the same way before and after
  it is tiered, so URLs do not break. Redirecting to a direct, presigned object-storage URL needs two things the core library does not
  have: a way to ask whether an image is tiered, and presigned URLs on `ObjectStorage` (its S3 client is private and metadata does not
  say where the bytes are). That is a core change, so it is left for a decision rather than reaching into private attributes.

## django-zerobucket [0.2.0] - 2026-11-21

Async support, on the core library's async client, plus a Django CI job (the package had none).

### Added

- **Async storage methods on `ZeroBucketStorage`:** `asave()`, `aopen()`, `aexists()`, `asize()`, `adelete()` and `aclose()`. Django's
  `Storage` has no async API, so these names are this package's. `asave()` makes the same name checks as `Storage.save()`
  (`validate_file_name` before and after `get_available_name`, and on the result), reads the upload in a worker thread so the event
  loop is not blocked, and returns the new image id. They read and write the same data as the sync methods.
- **`AsyncServeImageView`** and a second route module, **`django_zerobucket.urls_async`**. Include it instead of
  `django_zerobucket.urls`: both define the route name `django_zerobucket:serve`. Under ASGI the view uses the async client and
  Django streams the response without blocking the loop. If the image is deleted between the view's two lookups the answer is a 404.
- **Under WSGI the async view serves the request with the sync client, in a worker thread.** Django runs an async view in a throwaway
  event loop per request under WSGI, and an async connection pool cannot survive that. The view tells the two apart by whether the
  request is an `ASGIRequest`. Measured on gunicorn (1 sync worker, 100 sequential requests): median 2.2 ms with this, 13.4 ms without
  (every request builds and opens a pool), and the "new event loop" warning below appears without it.
- **The async client is cached per event loop**, not globally. The first time a new loop is seen after an earlier one was closed without
  `aclose()`, a one-time `RuntimeWarning` explains that this looks like WSGI. `await storage.aclose()` and
  `aclose_async_clients()` (in `django_zerobucket.storage`) close a loop's clients so a short-lived loop does not abandon its pool.
- **Async access-control hooks.** `before_get` / `before_put` in `OPTIONS` may be `async def`. The async client awaits them, and the
  sync client runs them through `async_to_sync`. Without that, the sync client would treat the coroutine object an `async def` hook returns
  as truthy and silently allow every read and write.
- A **`test-django` CI job**: the Django package's tests were never run in CI before (only locally). It runs the suite on Python 3.10 and
  3.12 with Django 5.2, and on 3.12 with Django 6.0, against PostgreSQL 16.
- Tests: `tests/test_async_storage.py` (24) and `tests/test_async_views.py` (12), 62 in all with the existing 26. Each behaviour above
  was reverted in turn and the matching test failed. Also run by hand, outside the suite: a real uvicorn server (180 concurrent requests,
  PostgreSQL connections steady at 7 across rounds) and a real gunicorn WSGI server with the same async view (steady at 4), both with
  correct bytes and a 404 for a missing id.

### Changed

- **`zerobucket>=0.33.0`** (was `>=0.26.0`), also for the `[s3]` extra. The suite was run against exactly 0.33.0 from PyPI.
- `Content-Disposition` is now built by Django's `content_disposition_header()` (RFC 6266) in both views. For an ordinary filename the
  header is unchanged (`inline; filename="photo.jpg"`). A filename containing a double quote used to produce a malformed header, and a
  non-ASCII one was encoded wrongly; now they are escaped (`filename="a\"b.jpg"`) or sent as `filename*=utf-8''caf%C3%A9.jpg`.
- `pytest-asyncio>=0.23` joins the `dev` extra; `asyncio_mode = "auto"` in `pyproject.toml`.
- Tests: `tests/conftest.py` selects a `SelectorEventLoop` on Windows, the same way the core package's conftest does. psycopg3's async mode
  cannot run on Windows' default `ProactorEventLoop`, and without this 20 of the 62 tests (every one that opens the async pool) failed on
  Windows with the core package's "cannot run under Windows' default ProactorEventLoop" error. Found by running the suite on Windows; the
  first version of this release had only been run on Linux. The Windows CI jobs are SQLite-only, so the Django suite is not run on Windows
  in CI.
- README: a "Windows" note in the async section (async code needs a selector loop; the sync API and the async view under WSGI are unaffected).
- README: new "Async (ASGI)" section; "No async support" is removed from the list of things the package doesn't do.

### Fixed

- The 0.12.1 npm entry below is now dated 2026-11-19, the day it was published (it said 2026-11-18).

### Not changed

- The synchronous API, the model field behaviour, the management commands and the default URL route (`django_zerobucket.urls`). Nothing
  changes for existing sync users except the dependency floor and the corrected `Content-Disposition` for unusual filenames.

## npm `zerobucket` [0.12.1] - 2026-11-19

Bun and Deno are now tested, instead of "expected to work". No change to the library code: the package behaves the same, and the
published `dist/` is the same code as 0.12.0 (checked against the published tarball: `index.cjs` is byte-identical, and in the ESM files and the shared chunk only a build hash in one filename and its sourcemap line differ).

### Verified

- **Bun 1.4.4 and Deno 2.9.6 (Linux) pass the whole test suite: 440 of 440**, the same as Node 22, against PostgreSQL 16,
  MariaDB 10.11, SQLite and an S3 server (so SQLite, tiering, HEIC, the CLI, the HTTP handler, streaming and the validation memory
  test all ran on those runtimes). Checked first that the tests really run on Bun: the test process and its child processes report
  Bun, not Node.
- **Installing the packed tarball into a fresh project and importing `zerobucket` and `zerobucket/http` by name works on Node, Bun
  and Deno.**
- Two ways of using Deno that do **not** work, now documented: bare `npm:zerobucket` imports with no `node_modules` cannot see the
  optional drivers (`better-sqlite3`, `pg`, `mysql2`); an import map does not help. What does work is in the README
  ("Runtime notes").

### Added

- `npm run test:runtimes` (`tests/runtimes/check.mjs`, started by `run.mjs`): 23 checks of the **built** package in plain JavaScript,
  with no vitest and no TypeScript loader. It covers loading as ESM and as CommonJS, SQLite (put, get, streaming, putMany, delete,
  20 concurrent writes), validation errors, a size limit, optimize, HEIC, the HTTP handler (200, 304, 206, 404) and a real
  `node:http` socket, the CLI run by the same runtime (`init`, `info`, `verify` exiting 1 on a corrupted image, a usage error),
  PostgreSQL, MySQL/MariaDB and S3 tiering. PostgreSQL, MySQL and S3 run when the same `ZEROBUCKET_TEST_*` settings the suite uses
  are present. It runs on every runtime found on PATH and fails if any fails or does not exit by itself (so an unclosed pool or a
  HEIC worker thread that keeps the process alive is caught). Checked that it can fail: pointing it at an unreachable S3 endpoint
  makes it exit 1 on all three runtimes.
- **CI: a `test-runtimes` job** runs the check and the full suite on Bun 1.4.4 and Deno 2.9.6 against PostgreSQL 16, MariaDB 10.11
  and moto. The versions are pinned to the ones this was verified on. This is the one part not run before release (it needs GitHub's
  runners); the commands in it are the ones that were run locally.

### Changed

- Tests: helper processes (the SQLite write-lock holder, the `--import tsx` child scripts) now start through
  `tests/support/nodeBinary.ts`, which is `process.execPath` everywhere except on Deno, where it is `node`. Those helpers are written
  for Node, and before this 5 of the 440 tests failed on Deno for that reason alone: with a real Node for the helpers, the same 5
  pass. The library code under test still runs on Deno itself. On Node and Bun nothing changes.
- README, "Runtime notes": "Bun/Deno: expected to work, not yet tested" is replaced by what was tested, what was not (Windows
  and macOS on Bun/Deno, MySQL 8.0 on them, Deno Deploy, `bun:sqlite`) and the Deno setup that works.

## Python `zerobucket` [0.35.0] - 2026-11-16

SQLite now reports and retries every operation. Since 0.27.0 three of them were left out on purpose: sync `get_stream()`, sync
`tier_to_object_storage()` and async `tier_to_object_storage()`. They are in now, so the two SQLite backends and the other databases no longer
differ in what `on_operation` sees.

### Added

- **Sync `SQLiteBackend.get_stream()` reports to `on_operation`:** one `get_stream` event for the size lookup, then one per chunk read, the same
  shape as Postgres and async SQLite. Each chunk's duration covers the read only, never the time your code spends between chunks. A failed read
  (for example a row that ran out of bytes) reports a failure event before it raises `StorageError`, as before. A tiered image reports only
  the lookup, because its bytes come from S3. Same on Python 3.10 (the `substr()` fallback) and 3.11+ (`blobopen()`), and in dedup mode.
- **Sync `get_stream()` retries the lookup** on `SQLITE_BUSY`/`SQLITE_LOCKED`, up to `max_retries`, with the usual backoff. Chunk reads are not
  retried: the stream holds one connection and one read snapshot, so replaying a read cannot fix anything, and reopening would lose the
  snapshot. A caller-supplied `connection=` runs once, without retry, and still reports.
- **`tier_to_object_storage()` reports and retries on both SQLite backends:** one `tier_to_object_storage` event per call (success, already
  tiered, not found, or failure), and lock contention (including `BEGIN IMMEDIATE` not getting the write lock) is retried like every other
  operation. A retry replays the whole transaction including the upload. That is safe for the reason Postgres' is: the object key is the image
  id, so the repeat upload overwrites the same object with the same bytes. Only SQLite lock errors are retried, never an upload failure. A
  caller-supplied `connection=` runs once, without retry, and still reports.
- Tests: `tests/test_sqlite_instrumentation.py` (41 tests), covering events, retry (injected and real lock contention), the exhausted and
  `max_retries=0` cases, failures, caller-supplied connections, tiered rows, abandoned streams, both read implementations and dedup mode.
  Each behaviour was reverted in turn and the matching tests failed.

### Changed

- **A failure to open the database in sync `get_stream()` is now a `StorageError`** ("Failed to retrieve image metadata: ..."). Before, the raw
  `sqlite3.OperationalError` came out of `get_stream()` unwrapped, unlike every other method. Code that caught `sqlite3.OperationalError`
  around `get_stream()` should catch `StorageError`.
- Internal: `_connect()` and `_run()` take `autocommit=True` for work that issues its own `BEGIN IMMEDIATE`/`COMMIT`, and the sync adapter
  gets the same `_with_retry()` the async one has. Tiering now opens its connection through `_connect()`, so it also gets `foreign_keys=ON`
  like every other operation (no effect: the only statement it runs touches one table).
- Tests: `test_sync_get_stream_is_not_instrumented` became `test_sync_get_stream_is_instrumented`.

### Changed (documentation)

- README: the SQLite section no longer lists these operations as exempt; it describes what they report and what is retried. "Four
  differences" became three. The 0.27.0 "Not instrumented" note is left as written, because it was true for that release.

### Not changed

- Behaviour of the data: nothing is stored differently, and return values, errors (other than the one above) and locking are the same.
  Tiering still takes `BEGIN IMMEDIATE` for the whole upload. Postgres and MySQL are untouched.

## npm `zerobucket` [0.12.0] - 2026-11-15

The PostgreSQL `migrateClassicToDedup()` now behaves like the SQLite and MySQL/MariaDB ones (0.11.0), and like the Python package from 0.34.0.
It is a change to released behaviour, so it gets its own release.

### Changed

- **`updated_at` is kept.** The PostgreSQL migration used to copy `created_at` only, so every migrated image got `updated_at` = the time of the
  migration and looked modified that day. It now copies both timestamps exactly, as text, so microseconds survive (the same way `created_at`
  always did). Neither library reads or exposes `updated_at` through its API, so this only shows if you query the table directly. Rows you
  already migrated stay as they are; because a migration never touches the classic table, the original values are still there, and the README
  gives one `UPDATE` statement that restores them.
- **It reports an event.** One `migrate_to_dedup` event goes to `onOperation`, success or failure, as on SQLite and MySQL/MariaDB (before, the
  PostgreSQL migration reported nothing).

### Added

- Tests: in `tests/migrate_dedup.test.ts` the PostgreSQL exceptions are gone: the main test now compares both timestamps on all three databases,
  the event test runs on PostgreSQL, and a new test sets distinct known `created_at` and `updated_at` values (with microseconds) and checks they
  come out exactly. Reverting either change makes the PostgreSQL cases fail.

### Changed (documentation)

- README: the migration section says it runs under a lock on every database and keeps both timestamps, and gives the repair statement for
  PostgreSQL migrations run before 0.12.0. The Python comparison table now says "0.34.0 or later", and its "other behaviour" row (Python's
  PostgreSQL migration had no lock) is removed: since Python 0.34.0 that difference is gone.

### Not changed

- The advisory lock (this package has had it since 0.11.0; Python 0.34.0 now takes the same one). SQLite and MySQL/MariaDB (already correct).
  The `vitest` dev dependency (see 0.11.1). Bun and Deno are still untested. (Tested in 0.12.1.)

## Python `zerobucket` [0.34.0] - 2026-11-15

The PostgreSQL `migrate_classic_to_dedup()` now behaves like the SQLite and MySQL/MariaDB ones (0.31.0). It is a change to released behaviour,
so it gets its own release.

### Changed

- **`updated_at` is kept.** The PostgreSQL migration used to copy `created_at` only, so every migrated image got `updated_at` = the time of the
  migration and looked modified that day. It now copies both timestamps exactly. Neither library reads or exposes `updated_at` through its API,
  so this only shows if you query the table directly (for example "which images changed since March?"). Rows you already migrated stay as they
  are; because a migration never touches the classic table, the original values are still there, and the README gives one `UPDATE` statement
  that restores them (the statement is covered by a test).
- **It reports an event.** One `migrate_to_dedup` event goes to `on_operation`, success or failure, as on SQLite and MySQL/MariaDB (before, the
  PostgreSQL migration reported nothing).
- **Two migrations started at once can no longer collide.** The migration now takes a transaction-level advisory lock
  (`pg_advisory_xact_lock(hashtext('zerobucket_migrate_dedup'))`), released at commit or rollback; the second run waits and then finds every id
  already migrated. It is the same lock the npm package takes, so a Python and a Node migration of one database exclude each other. Before, the
  second run failed with a unique-key error and rolled back (checked: nothing was double-counted, but one run errored).
- **Argument checks, as on the other two databases.** `batch_size` below 1 raises `ValueError` (it used to migrate nothing, silently), and a
  backend created without `dedup=True` raises a `StorageError` saying so (it used to fail with a raw database error).

### Added

- Tests: `tests/test_migrate_dedup_postgres.py` (9 tests): both timestamps kept exactly; one event on success; a failure part-way (a unique
  index makes the fourth image fail) is reported and leaves the dedup tables untouched, and a re-run completes; two simultaneous migrations
  both succeed and copy each image once; the migration waits for the lock when another session holds it (the one npm takes) and then runs; the
  lock is released after both success and failure; the argument checks; and the documented repair statement.

### Not changed

- SQLite and MySQL/MariaDB (already correct). The async clients (migration is a one-time, synchronous maintenance operation). Events and retry
  for sync SQLite `get_stream()` and `tier_to_object_storage()` stay as documented (a later release).

## npm `zerobucket` [0.11.1] - 2026-11-14

Documentation and tests only; no change to how images are stored or read.

### Fixed (documentation)

- **The README's "Differences from the Python package" section was out of date after Python 0.31.0 to 0.33.0.** The Python column is now
  "0.33.0 or later" (it said 0.30.0). The "databases" row for `migrateClassicToDedup` ("Python: PostgreSQL only") and the "CLI" row
  ("`migrate --to-dedup` on PostgreSQL only") are removed: since Python 0.31.0 both packages do all three databases, so they are no longer
  differences. The Limitations bullet that said the Python package "still has it for PostgreSQL only" now says npm since 0.11.0, Python since
  0.31.0. The row "Async clients: dedup and tiering" is now "Async client feature set": the Python async client has everything the sync
  client has (hooks, `optimize` and `validator` since 0.32.0, `connection=` since 0.33.0).
- **A real difference is now documented: Python's PostgreSQL migration takes no lock.** This package runs `migrateClassicToDedup()` under a
  PostgreSQL advisory lock; the Python one does not, so two Python runs started at once make the second fail with a unique-key error and
  roll back (checked: 40 rows migrated once, reference counts correct, one run reporting the error). Python's SQLite and MySQL/MariaDB
  migrations do exclude each other (write lock; the same named lock this package uses).
- **"Tested versions" described an older CI.** CI runs PostgreSQL 16, MariaDB 10.11 and MySQL 8.0 on Node 20, 22 and 24, runs the Node/Python
  conformance harness on both MySQL servers, and runs the SQLite and filesystem tests on Windows. The README said MySQL 8.0.46 "was also run
  by hand".

### Added

- Tests: `tests/mysql_timezone.test.ts` (6 tests: `olderThanDays` under session time zones `+13:00` (the most MariaDB accepts), `-12:00` and
  `+00:00`, in classic and dedup mode, each first checking the session time zone really changed). The age filter already compared against
  `UTC_TIMESTAMP(6)` and never `NOW()`, so no code changed; until now every test ran on a UTC server, where the two agree, so a wrong `NOW()`
  would have passed everything. Also run against real MySQL 8.0; replacing `UTC_TIMESTAMP` with `NOW` makes the `+13:00` and `-12:00` cases fail.

### Not changed

- **The `vitest` dev dependency stays on 2.x.** `npm audit` reports 0 vulnerabilities in what this package ships and 6 in dev tooling (vitest,
  vite, esbuild and others, 2 critical), all reached through vitest. The fix npm offers is vitest 5.1.0, which needs Node 22.12 or newer and so
  could not run the suite on Node 20, which this package supports and tests. Checked: vitest 3.2.7 leaves 4 of the 6 (2 critical), and vitest 4
  could not be resolved by npm against this project's lockfile (npm error). Left for a decision about the Node 20 test matrix.

## Python `zerobucket` [0.33.1] - 2026-11-14

A fix for a misleading error, and two things checked and now proven by tests. No change to how images are stored or read.

### Fixed

- **An incompatible `aiomysql` + PyMySQL pair now fails at start-up, and says why.** `aiomysql` 0.3.2 imports internal PyMySQL names that
  PyMySQL 1.2 removed (1.2.1) or replaced with a poison-pill string (1.2.2 and later). With PyMySQL 1.2.1, `import aiomysql` failed and
  `AsyncMySQLBackend` reported "Async MySQL/MariaDB support requires aiomysql. Install it ...", the wrong advice, since it was installed.
  With 1.2.2 or later the import succeeded and the first query that sends bytes, that is the first image upload, failed with
  `TypeError: 'str' object is not callable`. Both cases now raise a `StorageError` on first use, before any connection is made, naming the
  installed `aiomysql` and PyMySQL versions and telling you to install `PyMySQL<1.2.0` (the `zerobucket[mysql,mysql-async]` extra already
  pins it). A genuinely missing `aiomysql` still gets the original "install it" message.

### Verified, no code change

- **The `PyMySQL<1.2.0` pin stays.** Re-tested with PyMySQL 1.2.4 (released 2026-11-09) and `aiomysql` 0.3.2, the latest `aiomysql`:
  `import aiomysql` succeeds, a plain query works, and a query that binds bytes still fails with `TypeError: 'str' object is not callable`.
  The same query works on PyMySQL 1.1.x. The pin is lifted only when `aiomysql` catches up, or is replaced.
- **`older_than_days` (and so `zerobucket tier --older-than`) on MySQL/MariaDB is correct whatever time zone the session is in.** It
  compares the naive-UTC `created_at` against `UTC_TIMESTAMP(6)`, never `NOW()`. Until now every test ran on a UTC server, where the two agree,
  so a wrong `NOW()` would have passed everything. New tests set the session time zone to `+13:00` (the most MariaDB accepts), `-12:00` and
  `+00:00`, and use images 23 and 25 hours old; with `NOW()` the first two zones each misclassify one image, in opposite directions.

### Added

- Tests: `tests/test_mysql_async_compat_guard.py` (4 tests, no database needed: the poison pill, an installed-but-broken `aiomysql`,
  a missing `aiomysql`, and the detector itself) and `tests/test_mysql_session_timezone.py` (6 tests: three session time zones, in classic and
  dedup mode, each first checking that the session time zone really changed). Also run against real MySQL 8.0.

### Changed

- Documentation only: `aiomysql` is no longer described as "unmaintained since 2023". Its latest release, 0.3.2, is from October 2025; the
  accurate statement is that it has not kept pace with PyMySQL. Reworded in the `mysql_async` module docstring and both READMEs (the earlier
  CHANGELOG entry that used the old wording is left as written).

## Python `zerobucket` [0.33.0] - 2026-11-13

`AsyncZeroBucket` now takes `connection=`, so a call can run inside your own transaction, exactly as on the sync client. With this the
async client has everything the sync client has.

### Added

- **`connection=` on every `AsyncZeroBucket` method**: `put`, `put_many`, `get`, `get_many`, `get_stream`, `stream_to`, `metadata`,
  `exists`, `delete`, `delete_many` and `tier_to_object_storage`; and on every method of `AsyncStorageBackend` and the three async
  adapters (`AsyncPostgresBackend`, `AsyncSQLiteBackend`, `AsyncMySQLBackend`), including their dedup paths. Pass your own open async
  connection of that database's driver (a `psycopg.AsyncConnection`, an `aiosqlite.Connection` or an `aiomysql.Connection`) and the call
  runs once on it, never commits, is never retried (a transient error surfaces at once, because replaying part of a caller's
  transaction could silently half-apply it), still reports an `on_operation` event (`retry_count` is always 0), and leaves your
  connection open. Without it nothing changes: the call commits on its own, whatever your own transaction does afterwards. Same contract as
  the sync adapters' `_run()`.
- **The sync client's transaction rules carry over.** With a connection, `delete()` and `delete_many()` do not remove a tiered image's
  object from object storage (only you know whether your transaction will commit; a rollback would leave a row pointing at nothing).
  `tier_to_object_storage()` joins your transaction on PostgreSQL and MySQL; on SQLite it runs its own `BEGIN IMMEDIATE ... COMMIT` on your
  connection (which must be opened with `isolation_level=None`), exactly as the sync adapter does, and does not close your connection.
- **Backward compatible for custom backends.** `AsyncZeroBucket` passes `connection=` to the backend only when you give one, so a custom
  `AsyncStorageBackend` written before 0.33.0 keeps working; passing a connection to such a backend raises `TypeError`.
- Tests: `tests/test_async_transactions.py` (51 tests: 17 scenarios on each of SQLite, PostgreSQL and MySQL/MariaDB, each opening a
  real transaction on that database's own async driver): the default still commits independently; a put, `put_many`, delete and
  `delete_many` roll back or commit with the caller's transaction; the image and the caller's own write are atomic; reads with the
  connection see uncommitted work that other connections do not; dedup puts leave no blob behind on a rollback; a connection call is
  reported once and a dead connection fails once, as the library's `StorageError`, without a retry; the connection stays open and usable; tiering follows each
  database's rules; deleting a tiered image with a connection leaves the object; an old-style backend keeps working.

### Changed

- The three existing tests that wrap an adapter's private `_run()` to inject a failure (the async "retry reruns the whole batch" test
  for PostgreSQL, its MySQL twin and its SQLite twin) now accept and pass on the new `connection` argument.
- README: a new "Transactions with `AsyncZeroBucket`" section (one example, and the per-database rules: autocommit off for MySQL,
  SQLite's single writer and the `isolation_level=None` tier case), and the async section and roadmap no longer list `connection=` as a gap.
  The `AsyncZeroBucket` module docstring describes it.

### Not changed

- The sync client and adapters. The retry behaviour without a connection. The PostgreSQL migration (still no event, `updated_at` reset),
  still waiting for a decision.

## Python `zerobucket` [0.32.0] - 2026-11-12

`AsyncZeroBucket` now has the sync client's access-control hooks, `optimize=True` and custom `validator=`. The only feature it still
lacks is `connection=` (see "Not changed").

### Added

- **`before_get` / `before_put` hooks on `AsyncZeroBucket`, with `context=`.** Same semantics as the sync client: a denial raises
  `AccessDeniedError` before any validation or database work; a hook that raises is not swallowed (fail closed); `get_many()` evaluates
  the hook once per id and leaves denied ids out of the database query (`error="access denied"`); `put_many()` evaluates it once for the
  whole batch and marks every item on a denial or a hook error; a malformed id is "not found" and never reaches the hook; `exists()` and
  `delete()` stay ungated, as on the sync client. `context=` is accepted by `get()`, `get_many()`, `get_stream()`, `stream_to()`,
  `metadata()`, `put()` and `put_many()`. **One difference, by design:** a hook may be a plain function or an `async def` function
  (it is awaited), so it can consult your database or an auth service without blocking the event loop.
- **`optimize=True` (with `max_width=`, `format=`, `quality=`) on `AsyncZeroBucket.put()` and `put_many()`**, and **custom `validator=`**
  (for example `PDFValidator()`), with the same incompatibility as the sync client (`optimize=True` together with `validator=` raises
  `ImageValidationError`). The CPU-bound work runs in a worker thread, so the event loop stays free.
- Tests: `tests/test_async_client_parity.py` (126 tests: 42 scenarios on each of SQLite, PostgreSQL and MySQL/MariaDB), mirroring the
  sync access-control, optimization and custom-validator tests case by case, plus checks that the async and sync clients store identical
  optimized bytes and that optimizing does not block the event loop.

### Changed

- **One implementation of the per-image work.** The read/validate/optimize/checksum code of `ZeroBucket.put()` and `put_many()` moved into
  a module-level function, `zerobucket.client.prepare_row()`, which both clients now call, so the two cannot drift apart. The sync
  client's behaviour is unchanged. (The async client used to make three separate worker-thread calls per image; it now makes one.)
  The existing test `test_put_many_validation_runs_concurrently` patched `validate_image` inside `async_client.py`; it now patches it in
  `client.py`, where the shared function looks it up. It still proves that a `put_many()` batch validates concurrently.
- README: the async section, the Limitations list and the roadmap now list `connection=` as the only remaining async gap.

### Not changed

- **`AsyncZeroBucket` still has no `connection=`** (passing your own open connection so a call commits or rolls back with your
  transaction). The async backends have no such parameter, so adding it means changing every method of all three async adapters; it is
  left as its own piece of work. Use the sync client, for example through `asyncio.to_thread`, where a call must take part in your
  own transaction.

## Python `zerobucket` [0.31.0] - 2026-11-11

`migrate_classic_to_dedup()` and `zerobucket migrate --to-dedup` now work on SQLite and MySQL/MariaDB, not only PostgreSQL, with the same
behaviour as the npm package since 0.11.0.

### Added

- **`migrate_classic_to_dedup()` on `SQLiteBackend` and `MySQLBackend`.** Same contract and same result dict as the PostgreSQL version: a
  one-time, non-destructive copy of every classic row into the dedup tables that keeps each id (external references keep working),
  deduplicates identical content, never touches the classic table, reads the classic table in keyset pages of `batch_size` (bounded
  memory), and is safe to re-run (already-migrated ids are skipped and counted, never double-counted in a blob's `ref_count`). Tiered
  classic rows are skipped and counted as `tiered_rows_skipped`. The image bytes are copied inside the database (`INSERT ... SELECT`),
  so they never pass through Python or `max_allowed_packet`.
- **One public function for every backend.** `zerobucket.migrate_classic_to_dedup(backend, batch_size=200)` (new module
  `zerobucket/adapters/migrate.py`) picks the right implementation for a `PostgresBackend`, `SQLiteBackend` or `MySQLBackend`, and raises a
  clear `StorageError` for anything else. `zerobucket.adapters.postgres.migrate_classic_to_dedup` is unchanged and still importable.
- **All-or-nothing on every database.** SQLite runs the whole copy in one `BEGIN IMMEDIATE` transaction (and so holds SQLite's single write
  lock for the duration: other writers to that file wait, readers do not); MySQL/MariaDB runs it in one transaction. A failure part-way leaves
  the dedup tables exactly as they were, and a later run then completes.
- **Two migrations started at once cannot race.** SQLite: the write lock. MySQL/MariaDB: a named lock (`GET_LOCK("zerobucket_migrate_dedup")`,
  the same name the npm package uses, so a Python and a Node migration of one database also exclude each other), taken BEFORE the
  transaction begins and released only AFTER it commits or rolls back. Releasing it earlier would let a second migration start while the
  first one's rows are still uncommitted and invisible to it. Blobs are upserted in checksum order, so a concurrent `put()` of the same
  content cannot deadlock with the migration.
- **Both timestamps are kept.** On SQLite and MySQL/MariaDB each migrated row keeps its `created_at` and `updated_at` exactly (MySQL's
  `DATETIME(6)` microseconds included).
- **A `migrate_to_dedup` event** is reported to `on_operation` (success or failure) by the SQLite and MySQL migrations.
- **`zerobucket migrate --to-dedup [--skip-tiered]` on SQLite and MySQL/MariaDB** (`--sqlite PATH`, or a `mysql://` / `mariadb://` URL). It
  refuses a SQLite path that does not exist instead of silently creating an empty database file.
- Tests: `tests/test_migrate_dedup.py` (26 tests: ten scenarios on each of SQLite and MySQL, including more rows than one batch with every
  row sharing one `created_at`, tiered rows, content already in the dedup tables, a failure injected mid-copy, two concurrent migrations,
  and, on MySQL, the lock being released only after the commit and being free again after a failed migration). The mid-copy failure is
  injected with a temporary unique index on the file name rather than a trigger, because creating a trigger on MySQL with binary logging on
  (MySQL 8's default) needs the SUPER privilege, which the test user does not have. The MySQL tests were run against MySQL 8.0 and MariaDB 10.11. The CLI tests for
  `migrate --to-dedup` now run on every database instead of only PostgreSQL, and the test that asserted SQLite and MySQL were refused is
  replaced by one that checks a missing SQLite file is not created.

### Changed

- `MySQLBackend._run()` takes an optional `lock=(name, timeout)`; only the migration uses it.
- `zerobucket.migrate_classic_to_dedup` is now the dispatching function above rather than the PostgreSQL one. Calling it with a
  `PostgresBackend` behaves exactly as before.
- README: the migration section, the CLI section, the SQLite intro and the roadmap now say migration works on all three databases.

### Not changed

- The PostgreSQL migration: it still reports no `on_operation` event, and the migrated rows' `updated_at` is the time of the migration
  (only `created_at` is kept). Changing either alters released behaviour, so it is left for a decision.
- The async clients have no migration (it is a one-time, synchronous maintenance operation).

## CI and documentation only - 2026-11-10 (no package changes)

No code in either package changed, so no version is bumped.

### Changed

- **CI runs against MySQL 8.0 as well as MariaDB 10.11.** One extra Python run (3.12) and one extra npm run (Node 22, including the
  cross-language conformance step) use the `mysql:8.0` image. The MySQL service now takes its image from the job matrix and uses the
  `MYSQL_*` environment names, which both images understand; its health check allows 10 retries instead of 5.
- **CI runs the SQLite-and-filesystem tests on Windows.** Two new jobs (Python 3.12 and Node 22 on `windows-latest`) set
  `core.autocrlf false` before checkout. GitHub's Windows runners cannot run service containers, so the PostgreSQL, MySQL and S3 tests
  skip themselves there, as they do whenever their `ZEROBUCKET_TEST_*` setting is missing.
  The Windows npm job installs with `npm ci --ignore-scripts`: from a lockfile npm otherwise tries to compile `better-sqlite3` with
  node-gyp, which needs Visual Studio, although the package ships a Windows binary. No other package in the lockfile needs its install
  scripts (`esbuild` finds its binary through its platform package).
- **GitHub Actions moved to their Node 24 versions** in `ci.yml`, `publish.yml` and `publish-npm.yml`: `actions/checkout` v6,
  `actions/setup-python` v6, `actions/setup-node` v6, `actions/upload-artifact` v7 and `actions/download-artifact` v8.
- **CI job names changed** (for example `Python 3.12 / mysql:8.0`, `Node 22 / windows`). Update any branch-protection rule that
  requires the old names.

### Fixed (documentation)

- **README, SQLite section:** removed "Experimental, in progress -- not yet at feature parity", and the "as of 0.19.0" marker on the
  list of what works. Added a fourth difference to the "real, verified differences" list: which operations report to `on_operation`
  and retry differs between the sync and async SQLite backends (sync `get_stream()` and `tier_to_object_storage()` do neither; async
  `get_stream()` does both; async `tier_to_object_storage()` does neither).
- **README, MySQL section:** the retry bullet said retry was deliberately not in `AsyncMySQLBackend` (it has been since 0.27.0), and the
  `aiomysql` bullet said a tiered image read through the async client fails with an unhelpful error (since 0.30.0 it raises a clear
  `StorageError`, or reads the image when `object_storage=` is given).
- **README, Limitations:** "No image resizing/optimization pipeline yet" now says `optimize=True` exists and is opt-in (not on
  `AsyncZeroBucket`); "PostgreSQL only, for now" now names the three supported databases.
- **README, project structure:** dropped the "(in progress)" labels, added `mysql_async.py` and the `packages/typescript/` package.
- **README, migration and CLI:** stated that `migrate_classic_to_dedup()` and `zerobucket migrate --to-dedup` are PostgreSQL-only in
  the Python package, while the npm package has supported all three databases since 0.11.0. The CLI paragraph no longer says the Python
  CLI is the same as the npm CLI without this exception.
- **README, Roadmap:** the npm package item is checked off at `zerobucket@0.11.0` (it said "in progress, 0.10.0"), and the two open
  Python items (migration on SQLite and MySQL, `AsyncZeroBucket` parity) are listed as unchecked.

## npm `zerobucket` [0.11.0] - 2026-11-05

`migrateClassicToDedup()` and `zerobucket migrate --to-dedup` now work on SQLite and MySQL/MariaDB, not only PostgreSQL.

### Added

- **`migrateClassicToDedup()` on `SQLiteBackend` and `MySQLBackend`** (and through `new ZeroBucket({ sqlite | mysql, dedup: true })`),
  with the same contract as PostgreSQL: a one-time, non-destructive copy of every classic row into the dedup tables that keeps each
  id (external references keep working), deduplicates identical content, never touches the classic table, runs in small batches
  (bounded memory), and is safe to re-run (already-migrated ids are skipped and counted, not an error). Tiered classic rows are
  refused up front with a message naming `skipTiered: true`, or skipped and counted with it. It returns the same
  `MigrateToDedupResult`. The SQLite and MySQL versions also report a `migrate_to_dedup` event to `onOperation` (success or
  failure); the existing PostgreSQL migration has never reported one, and still does not.
- **All-or-nothing on every database.** SQLite runs the whole copy in one `BEGIN IMMEDIATE` transaction (and so holds SQLite's single
  write lock for the duration: other writers to that file wait, readers do not). MySQL runs it in one transaction. A failure part-way
  leaves the dedup tables exactly as they were, and a later run then completes.
- **Two migrations started at once cannot race:** MySQL takes a named lock (`GET_LOCK`), PostgreSQL its advisory lock, SQLite its write
  lock. Together the two runs copy each image exactly once and no blob's `ref_count` is double-counted. The MySQL lock is taken
  BEFORE the transaction begins and released only AFTER it commits, so a second migration can never start while the first one's rows
  are still uncommitted and invisible to it (releasing it earlier, inside the transaction, lets the second collide on primary keys
  with `Duplicate entry ... for key 'PRIMARY'`). A regression test with a deliberately slow `COMMIT` pins that ordering.
- **`zerobucket migrate --to-dedup [--skip-tiered]` on SQLite and MySQL** (`--sqlite PATH`, or a `mysql://` / `mariadb://` URL). It refuses a
  SQLite path that does not exist instead of silently creating an empty database file.
- Tests: `tests/migrate_dedup.test.ts` (33 tests: eleven scenarios on each of PostgreSQL, SQLite and MySQL, including more rows than one
  batch with every row sharing one `created_at`, tiered rows, a failure injected mid-copy, two concurrent migrations, and, on MySQL, a
  deliberately slow `COMMIT`), and the CLI
  tests for `migrate --to-dedup` now run on every database instead of asserting that SQLite and MySQL are refused.

### Changed

- **The SQLite and MySQL migrations preserve `updated_at`** as well as `created_at`. The PostgreSQL migration (npm and Python) has
  always preserved `created_at` only and lets `updated_at` reset to the migration time; that is unchanged here, so the databases now
  differ in that one detail. Timestamps travel as text, never as JS dates, because MySQL's `DATETIME(6)` keeps microseconds and a JS date
  keeps only milliseconds (a truncated keyset cursor sorts before its own row and would loop forever).
- **Two timing-sensitive tests no longer depend on how fast a connection opens.** The PostgreSQL "pool timeout is explicit" test (and its
  MySQL counterpart) opened their first connection under the very 150 ms / 300 ms timeout they were checking, so on a slow or busy
  machine `ready()` failed with `Connection terminated due to connection timeout` before the test reached the pool behaviour. Setup now
  runs under a generous timeout and only the wait for a free slot runs under the short one; the PostgreSQL test also asserts that
  `poolTimeoutMs` really reaches pg-pool. Reproduced deterministically by adding 250 ms to every new connection (the old test failed
  with exactly that error, the new one passes), and the whole suite passes under that delay.
- The README's Python-versus-npm table is brought up to date with Python 0.30.0: SQLite and MySQL retry and `on_operation`, the Python
  CLI, and S3 delete failures are no longer listed as gaps, and a row for which databases `migrateClassicToDedup` supports was added.

### Known limits

- Migrating a classic table that has tiered rows needs `skipTiered`, and those images then do not exist in the dedup tables.
- The Python package still has `migrate_classic_to_dedup()` for PostgreSQL only.

## Python `zerobucket` [0.30.0] - 2026-11-04

The async adapters are no longer classic-only: they now support dedup mode and object-storage tiering, like the sync adapters.

### Added

- **`dedup=True` on `AsyncPostgresBackend`, `AsyncSQLiteBackend` and `AsyncMySQLBackend`** (and on `AsyncZeroBucket(database_url=...)`).
  Content-addressed storage with reference counts: identical images are stored once, a shared blob survives until its last
  reference is deleted, and `put_many()`/`delete_many()` lock blobs in one global order so overlapping batches cannot deadlock.
  Same SQL as the sync adapters (imported, not copied), so the async and sync adapters share their tables: an image written by one is
  readable by the other.
- **`object_storage=` and `tier_to_object_storage()` on the same three adapters** (and `AsyncZeroBucket.tier_to_object_storage()`,
  which raises `ImageNotFoundError` for a missing id like the sync client). `get()`, `get_many()` and `get_stream()` read a tiered
  image back from the bucket (`get_stream()` with real HTTP byte-range requests), `delete()`/`delete_many()` remove the object after
  the row (a failed cleanup never fails the delete, reported as an `"object_storage_delete"` event, as in 0.29.0), and tiering uploads
  inside the transaction that locked the row, so a failed upload leaves the row untouched.
- **The blocking boto3 calls run in worker threads** (`asyncio.to_thread`), so a slow upload or download never stalls the event
  loop. A test proves it: a ticker task keeps running during a 0.6 s blocking upload.
- `AsyncStorageBackend._delete_tiered_object()` (internal): the async counterpart of the 0.29.0 helper.
- Tests: `tests/test_async_dedup_tiering.py` (52 tests, every scenario on all three async adapters, including sync/async
  interoperability on shared tables and tiered images, a failed upload rolling back, and a failed cleanup).

### Changed

- **Reading a tiered image through an async adapter without `object_storage=`** now raises a clear `StorageError` naming the missing
  option. It used to fail with an unhelpful `bytes(None)`-shaped `TypeError` (a limitation that was documented in the async MySQL
  adapter's docstring and is now gone).
- **Async `get_stream()` on PostgreSQL** now looks the image's size up with the same query the sync adapter uses (it still reports
  one `"get_metadata"` event, as before). No behaviour change for classic, untiered images.

### Known limits (same as the sync adapters)

- `dedup=True` and `object_storage=` cannot be combined (`ValueError`), and `tier_to_object_storage()` is refused in dedup mode.
- `tier_to_object_storage()` holds the row lock (PostgreSQL, MySQL) or SQLite's whole-database write lock for the duration of the
  upload; other writers to that row, or to that SQLite file, wait. Plain reads are not blocked.
- `AsyncSQLiteBackend.tier_to_object_storage()` opens its own connection like the sync adapter, so it is not covered by retry or by an
  `OperationEvent`.
- `connection=` transaction participation, `before_get`/`before_put` hooks, `optimize=True` and a custom `validator=` are still not
  available on the async client.

## Python `zerobucket` [0.29.0] - 2026-11-03

A behaviour change: deleting a tiered image no longer fails when the object cleanup fails. This is the same behaviour the npm
package has had since it gained tiering.

### Changed (behaviour change)

- **`delete()` and `delete_many()` no longer raise when removing a tiered image's object from object storage fails.** The row is
  deleted first, so by the time the object is removed the image is already "not found" to every caller. Before, a failed object
  delete raised `StorageError` after the row was gone, which told the caller the image still existed when it did not (and, for
  `delete_many()`, abandoned the rest of the batch's cleanup). Now the delete returns normally and the only consequence is an
  orphaned object in the bucket (a few cents, not a data-integrity problem).
- **The failure is reported instead of raised:** `on_operation` receives an event named `"object_storage_delete"`, once per tiered
  image whose object was removed, with `success=False` and the error text when it failed (and `success=True` when it worked).
  Alert on `success=False` to find orphans. Applies to `PostgresBackend`, `SQLiteBackend` and `MySQLBackend`, in `delete()` and
  `delete_many()`.
- **Unchanged:** with `connection=` the object is still left for you to remove after you commit, and nothing is attempted or
  reported. Dedup mode and the async adapters have no tiering and are unaffected.

### Migration note

If you relied on `delete()` raising when the bucket was unreachable, that no longer happens. Watch for `"object_storage_delete"`
events with `success=False` instead. An orphaned object is removed with `ObjectStorage.delete(key)` (the key is the image id).

### Added

- `StorageBackend._delete_tiered_object()` (internal): the one place the cleanup, the swallowing and the reporting live, shared by
  the three adapters so they cannot drift apart.
- `OperationEvent`'s docstring and the README now list every operation name, including `"info"`, `"list_images"` (0.28.0) and
  `"object_storage_delete"`.
- Tests: `tests/test_tier_delete_failure.py` (22 tests, every scenario on SQLite, PostgreSQL and MySQL: an injected failure, a REAL
  failure from removing the bucket, a partial failure in `delete_many()`, successful cleanup reporting, untiered and missing ids, a
  callback that raises, and `connection=` still skipping the cleanup).

## Python `zerobucket` [0.28.0] - 2026-11-03

The Python CLI now does what the npm CLI does: it works on all three databases, in both modes, and can check images that were
tiered to object storage.

### Added

- **`zerobucket init/migrate/info/verify/tier` work on SQLite and MySQL/MariaDB**, not only PostgreSQL. Choose the database with
  `--database-url` (a `mysql://` or `mariadb://` URL selects MySQL/MariaDB, anything else is PostgreSQL) or the new `--sqlite PATH`,
  or with the `ZEROBUCKET_DATABASE_URL` / `ZEROBUCKET_SQLITE_PATH` environment variables. Flags beat the environment; passing
  both `--sqlite` and `--database-url`, or setting both variables, is a usage error (exit 2), as in the npm CLI.
- **`--dedup` on every command** operates on the dedup-mode tables. `info --dedup` reports the distinct blobs and the physical bytes
  saved; `init --dedup` creates the dedup tables. `tier --dedup` is refused (a deduplicated blob can be shared by many images).
- **`verify --bucket ...`** (with `--endpoint-url`, `--region`, `--aws-access-key-id`, `--aws-secret-access-key`, the same options as
  `tier`) also verifies images tiered to object storage: their bytes are read back from the bucket and checksummed. Without it,
  tiered images are skipped and the run says how many and how to include them.
- **`migrate --to-dedup [--skip-tiered]`** exposes the existing `migrate_classic_to_dedup()` on the command line (PostgreSQL only,
  non-destructive, re-runnable). Unlike calling the function directly, the CLI refuses when classic images are tiered to object
  storage unless `--skip-tiered` is given, matching npm. The function itself is unchanged.
- **`info` shows more:** images tiered to object storage (classic mode), and a mode-appropriate on-disk size for each database.
- **`get_info()` and `list_images()` on `PostgresBackend`, `SQLiteBackend` and `MySQLBackend`** (classic and dedup mode), the
  methods the CLI is built on. `list_images(min_size=, older_than_days=, only_untiered=, limit=, sample=)` returns
  `ImageListEntry(id, tiered)` rows, oldest first or a random sample; `get_info()` returns a `StorageInfo`, or `None` if the tables
  don't exist yet. New types `StorageInfo`, `ImageListEntry`, `FormatStat`, `TieredStats`, `DedupStats` in `zerobucket.adapters.base`.
  Custom backends are not required to implement them.
- Tests: `tests/test_cli_backends.py` (59 tests: every command on SQLite, PostgreSQL and MySQL in both modes, tiered verification
  against mocked S3 including a corrupted object, `migrate --to-dedup`, usage errors, and the two new backend methods).

### Changed

- **`verify` reads images through the backend** instead of raw PostgreSQL SQL, so it works the same on every database. Its note
  about tiered images now reads "Note: N image(s) tiered to object storage were skipped. Pass --bucket (and credentials) to verify
  them too." (it used to be appended to the OK line), and it now reports images it could not read as `ERROR` instead of crashing.
- **The CLI no longer retries.** It opens backends with `max_retries=0` so a failure is reported promptly instead of after backoff
  delays (this matters now that SQLite and the other adapters retry by default).
- A connection problem is reported before any work starts, as `Error: could not connect: ...` with exit code 2.
- `--sample`, `--limit`, `--min-size` and `--older-than` are validated (`--sample` and `--limit` must be >= 1, the others >= 0).
- `info`, `verify` and `tier` on a SQLite path that does not exist report it and exit 1 instead of silently creating an empty file.

### Known limits

- `migrate --to-dedup` is PostgreSQL only (as in npm). A SQLite/MySQL version is not planned yet.
- `tier --older-than` on MySQL compares against `UTC_TIMESTAMP()`, as the npm package does; the test suite runs on a UTC server, so a
  non-UTC session timezone is not exercised by a test.

## django-zerobucket [0.1.1] - 2026-11-02

Metadata only. No code change.

### Changed

- The package author e-mail in `pyproject.toml` is now `kedarghadyalji@gmail.com` instead of the `your-email@example.com`
  placeholder. PyPI metadata cannot be edited in place, so this needs a release to take effect.
- The `zerobucket` dependency floor is raised from `>=0.15.0` to `>=0.26.0` (also for the `[s3]` extra), so installs always get
  the UUID handling fix from 0.26.0.

## Python `zerobucket` [0.27.0] - 2026-11-02

The async adapters now have the resilience and observability the sync adapters have had since 0.25.0: automatic retry with
backoff and the `on_operation` metrics hook. SQLite, sync and async, gets both too.

### Added

- **`AsyncMySQLBackend`, `AsyncPostgresBackend` and `AsyncSQLiteBackend` accept `max_retries` (default 3), `retry_base_delay`
  (default 0.1) and `on_operation`**, with the same names, defaults, `OperationEvent` shape, backoff formula and operation names
  as the sync adapters. One event is emitted per call, after the final attempt; `duration_seconds` includes backoff; an exception
  raised by the callback is swallowed. A `migrate` event is emitted for the lazy first-call migration.
- **`SQLiteBackend` accepts the same three options.** A `migrate` event is emitted at construction (when `auto_migrate=True`).
- **`AsyncZeroBucket(database_url=...)` accepts `max_retries`, `retry_base_delay` and `on_operation`** and passes them to the
  PostgreSQL backend it builds. With `backend=...` they are ignored; pass them to that backend instead (same as the sync client).
- Tests: `tests/test_async_retry_metrics.py` (new, 16 tests, includes a **real PostgreSQL deadlock** that the retry recovers),
  `tests/test_sqlite_retry_metrics.py` (new, 25 tests, includes **real SQLite lock contention** for both sync and async), and a
  block of async tests in `tests/test_mysql_async_adapter.py` (includes a **real InnoDB lock-wait timeout**).

### Behaviour to know about

- **What is retried.** Each retry re-runs the WHOLE operation on a fresh connection after a rollback, never one statement, so
  multi-statement work such as `put_many()` is never half-applied. MySQL: `OperationalError` (connection loss, lock-wait timeout,
  deadlock). PostgreSQL: the same classification as the sync adapter. SQLite: only `SQLITE_BUSY`/`SQLITE_LOCKED`; other
  `OperationalError`s (no such table, unable to open file, read-only database) are never retried.
- **SQLite can now take longer to fail.** SQLite already waits up to 10 s per attempt inside the engine, so a lock that is truly
  stuck can take up to `(max_retries + 1) x 10 s` instead of 10 s. Pass `max_retries=0` to keep the old behaviour. Retrying also
  fixes the case where SQLite reports "locked" instantly (a transaction that began with a read and then tries to write).
- **Async MySQL does not retry pool-acquire timeouts** (`pool_timeout` is already a bounded wait). Async PostgreSQL does, as the
  sync adapter does.
- **Not instrumented:** sync `SQLiteBackend.get_stream()` (opens its own connection) and `tier_to_object_storage()` on SQLite emit
  no events and are not retried. Async SQLite `get_stream()` emits one event for the size lookup plus one per chunk.
- No `connection=` parameter exists on the async adapters, so there is no "caller owns the transaction, never retry" path there. On
  sync SQLite a caller-supplied `connection=` runs once, with no retry, and still emits an event with `retry_count` 0.

### Changed

- The package author e-mail in `pyproject.toml` is now `kedarghadyalji@gmail.com` (this package and `django-zerobucket`).

## Python `zerobucket` [0.26.1] - 2026-10-27

Fixes SQLite streaming on Python 3.10. No change for Python 3.11 and later.

### Fixed

- **`SQLiteBackend.get_stream()` (and everything built on it: `stream_to()`, the Django serving view, any HTTP serving through
  the sync client) failed on Python 3.10** with `StorageError: Failed to stream image: 'sqlite3.Connection' object has no
attribute 'blobopen'`. The method used `Connection.blobopen()`, which only exists from Python 3.11, while the package declares
  support for 3.10. Affects 0.19.0 through 0.26.0 on 3.10 only; classic and dedup mode alike. It was found by the Python 3.10 job in
  CI, which had not got as far as running these tests before the 0.21.1 import fix.
  - On Python 3.11+ the code path is unchanged.
  - On 3.10 it now reads the same bytes with `substr()` range queries inside **one held read transaction**, so a stream that has
    started still keeps its snapshot if another connection deletes the row mid-stream, exactly as the `blobopen()` path does. A
    caller's own open transaction is used as it is and left open; otherwise the transaction is released when the stream finishes or
    is abandoned.
  - `AsyncSQLiteBackend` was never affected: it already streams with `substr()`.

### Added

- `tests/test_sqlite_stream_fallback.py` runs every scenario through **both** implementations by switching a module flag, so the
  fallback is exercised on 3.11 and 3.12 as well as on 3.10: exact bytes at awkward chunk sizes, the snapshot surviving a concurrent
  delete, a row deleted before the first chunk, the transaction being released after completion and after abandonment, a caller's
  own transaction left alone, writers in other connections not being blocked by an open stream, and dedup mode. Each of three
  deliberate breakages of the fallback (no held transaction, never released, off-by-one offset) is caught.

### Verified

- On a real Python 3.10.20 the whole suite passes: 474 passed, 13 skipped (the `blobopen` variants, which cannot run there), 0
  failed, with PostgreSQL 16 and MariaDB 10.11 live. On Python 3.12: 487 passed. Lint clean (`ruff check src tests`).
- Not changed: the author e-mail in `pyproject.toml` is still the `your-email@example.com` placeholder.

## Repository changes with no package release (Python and Django tests)

- **The Python and `django-zerobucket` test suites now read the repository's `.env`**, the way the npm tests already did. Before,
  `pytest` ignored `.env`: with the variables only in `.env`, the PostgreSQL and MySQL tests were silently skipped (Python) or the
  run crashed with `password authentication failed for user "postgres"` (Django, which fell back to `postgres:postgres`).
  Same rules as npm: only `ZEROBUCKET_*` keys, a value in `.env` wins over the shell, an empty value is ignored, passwords are never
  printed. A `pytest` run without `-q` names the keys it read in its header. `tests/_dotenv.py` (no new dependency; a copy lives in each package's
  `tests/`) plus `tests/test_dotenv.py` (5 tests). `.env.example` and `CONTRIBUTING.md` no longer say the Python tests ignore `.env`.
- No change to the published `zerobucket` or `django-zerobucket` packages.

## Repository and CI changes with no package release (npm)

- **The npm CI conformance step failed with `Checksum mismatch ... in response header "content-md5"`.** Reproduced with the CI's
  exact Python dependency: the step's `pip install` kept Ubuntu's system `boto3 1.34.46`, which sends `Content-MD5` on plain-HTTP
  uploads; the moto server echoes it on every GET (ranged ones too), and the Node SDK then compares it with each partial body. With
  boto3 1.43 the same script passes all six modes. The job now installs the Python side on a `setup-python` interpreter, which sees
  current PyPI packages instead of the OS ones. Real S3 does not send `Content-MD5` on GETs; a library-level hardening for servers
  that do is possible but is not part of this change.
- **The npm publish workflow no longer fails when the version is already on npm** (published by hand and then tagged, or a re-run):
  it says so in a warning and finishes green. It still fails on any other publish error.
- **`package.json` `bin` is now `dist/bin.js`** instead of `./dist/bin.js`. npm 11 rewrites the old value when publishing and
  reported it as "script name was invalid and removed"; the published packages were checked and always kept their `bin` entry
  (the CLI runs from 0.10.1), so this only removes the warning. It ships with the next npm release.
- A new CI step runs `npm pkg fix` on a copy of `package.json` and fails if npm would change anything, so a value that npm silently
  rewrites is caught on the pull request rather than in a publish log.

## npm `zerobucket` [0.10.1] - 2026-10-26

Reading images back from PostgreSQL uses less memory and, for large images, less time. No API or behaviour change: the bytes
returned are identical.

### Changed

- **PostgreSQL reads ask for base64 instead of hex text.** PostgreSQL sends a `bytea` column as hex by default, two characters per
  byte, so an 11.5MB image crossed the wire as about 24MB, became one 24MB string, and was decoded back. `get()`, `getMany()` and
  the 1MB chunk reads behind `getStream()` (the path `createImageHandler` serves images through), in classic and dedup mode, now
  select `encode(data, 'base64')` and decode it with `Buffer.from(..., 'base64')`: 33% fewer bytes on the wire. Measured on the
  maintainer's single-core box, PostgreSQL on the same machine, both builds read alternately in one process:
  - **`get()` and streaming are about 20-30% faster from about 2MB up** (11.5MB: `get()` 103 to 72ms, streaming 81 to 65ms).
  - **`get()` needs 37-47% less peak memory at every size** (11.5MB: 110 to 66MB; 96MB: 1027 to 646MB). It had been about ten
    times the image's size.
  - **Streaming memory is bounded either way** (roughly 10-75MB whatever the image size) and is not claimed to improve.
  - **From about 0.5MB to 1.3MB there is no reliable gain and probably a small cost**: 201 interleaved rounds gave 516KB `get()` 2.4
    to 2.8ms and 1.3MB streaming 6.8 to 7.5ms. Under a millisecond, cause unknown, and measured on localhost, where fewer bytes on the
    wire cost nothing; over a real network the 33% saving should help at every size, but that is reasoning, not a measurement.
  - SQLite and MySQL/MariaDB reads are unchanged.
- Not changed: migration and tiering still read `bytea` as hex. They are rare maintenance operations that write the bytes straight
  back.

### Findings recorded

- 0.10.0's benchmarks showed PostgreSQL reads as the slowest backend (136ms for 11.5MB against 13ms on MariaDB) with the cause
  unknown. The cause is the hex transport, roughly linear at 7-11ms per MB, about a third of it PostgreSQL formatting the hex.
  Decoding the hex is not the cost, and the protocol parser does not copy quadratically.
- **node-postgres's `binary: true` corrupts `bytea`**: its parser turns every field into a UTF-8 string before any column parser
  runs, so the bytes come back wrong (and slower). It is not an option; 9 byte-exact tests guard the path that is used instead.

### Added

- `tests/pg_bytes.test.ts` (9 tests): arbitrary bytes inserted straight into the tables (every byte value, lengths around base64
  padding and PostgreSQL's 76-character line wrapping, 20MB, all-zero and escape-looking data) must come back exactly from `get`,
  `getMany`, ranged and tiny-chunk `getStream`, and dedup mode; the result is independent of the session's `bytea_output`; tiered
  rows and missing or malformed ids behave as before; and a guard fails if the SQL falls back to hex. Confirmed to fail on a wrong
  decoder and, for the guard, on the 0.10.0 adapter.
- Benchmarks (repository only): `npm run read-cost` (PostgreSQL read time and fresh-process peak memory) and
  `npm run compare-builds` (two builds read alternately in one process). Results in `benchmarks/node/results/<version>/postgres-reads.csv`.

### Fixed (tests only)

- The 0.10.0 memory test for validation started its measuring process directly from a large test worker. On Linux a child begins with
  its parent's current size as its peak-memory counter, so a large parent could hide the growth and let the test pass without
  detecting anything. It now goes through a small launcher; confirmed to fail on the old `stats()` implementation (114MB against a
  40MB limit). `read-cost` uses the same launcher.

### Verified

- 395 tests pass on PostgreSQL 16, MariaDB 10.11 and an S3 emulator, from an empty environment with every setting taken from `.env`.
  The package is still 20 files. Not verified: Windows, MySQL 8 (the package's own tests), a real network between application and
  database, multi-core behaviour.

## npm `zerobucket` [0.10.0] - 2026-10-24

Faster, lighter image validation, and a validation hole closed. This is a minor version because one behaviour changes (see
**Behaviour change**); everything else is the same API.

### Changed

- **`validateImage()` (and so `put()` and `optimize`) decodes images much more cheaply.** After reading the header it used
  to force a full pixel decode with sharp's `stats()`, which also computes entropy, sharpness and the dominant colour (none of
  it used) and keeps the whole decoded image in memory. It now streams every scanline through a one-pixel-wide extract and
  discards it: the same decode work, nothing kept. On the maintainer's single-core benchmark box:
  - validation is 4.6x to 7.8x faster (155ms instead of 1208ms for an 11.5MB, 45-megapixel JPEG);
  - `put()` is 2.5x to 3.9x faster (353ms instead of 1383ms at that size on PostgreSQL; 210ms instead of 1273ms on SQLite);
  - `put()` throughput at 100KB rose from about 60-70 to about 190-375 per second;
  - peak memory while validating a baseline JPEG or non-interlaced PNG fell by 80-95% (11MB instead of 148MB for the 45-megapixel
    JPEG). WebP, progressive JPEG and interlaced PNG cannot be streamed by their decoders and still need roughly the decoded
    image in memory.
  - The npm package is now about as fast as the Python package for `put()` of images of 1MB and up.

### Fixed

- **A truncated or damaged interlaced PNG passed validation and was stored.** sharp's `stats()` did not detect it (an
  interlaced PNG cut to 30% was accepted; in a 2,462-file test it accepted every damaged variant of one interlaced PNG that a
  plain decode rejected). The Python package already rejected these. A bit-flipped palette PNG that a full decode rejects is now
  rejected too. A generic libvips "Unknown error" for such files is reported as "the decoder stopped before the end of the image".

### Behaviour change

- A damaged **interlaced PNG** (and, rarely, a PNG with a corrupted palette) that 0.9.x stored now fails `put()` with
  `CorruptedImageError`. Images already stored are not re-validated: `zerobucket verify` re-checksums bytes only, so nothing
  existing is flagged. Nothing else changes: for every damaged file the old check rejected, the new one rejects it with the
  identical message (1,250 of 1,250 in the test), and it never accepts a file the old check rejected (0 of 2,462).
- A JPEG missing only its last 1-2 bytes (the end-of-image marker) is still rejected, as before. The Python package accepts it;
  that difference is recorded in the Differences table and not changed here.

### Added

- `tests/validation.test.ts` (22 tests): an intact-image check for 16 format variants; a comparison with a plain full decode on 400
  seeded damaged files; regression tests for an interrupted JPEG upload and a truncated interlaced PNG; the pixel-limit path;
  and a fresh-process memory check that fails if the decoded image is held again. They were confirmed to fail against the
  old `stats()` version and against a faster `resize(1, 1)` version that was tried and rejected because it accepts JPEGs missing
  their last few bytes.
- Benchmarks (repository only): `npm run validation-cost` now times the old and new steps side by side, and results are kept per
  version in `benchmarks/node/results/<version>/` (0.9.0 is the baseline). `benchmarks/node/RESULTS.md` has the full before and after.

### Tooling (tests only; nothing here ships in the package)

- **`npm test` now reads `.env`.** Vitest never put `.env` values into `process.env`, so the documented "copy `.env.example` to
  `.env`" step did nothing: the tests read `process.env.ZEROBUCKET_TEST_*` directly and either skipped a backend or used a stale
  value left in the shell by an old `set`/`setx`, which showed up as "password authentication failed" after changing a password.
  `vitest.config.ts` now loads the repo root's `.env` and `.env.local` (and the same two in `packages/typescript/`) through
  `tests/support/loadTestEnv.ts`, with no new dependency. A value in a file wins over an inherited shell value, and
  `ZEROBUCKET_IGNORE_DOTENV=1` hands control back to the shell. Only `ZEROBUCKET_*` and `AWS_*` keys are read. CI has no `.env`
  and the loader prints nothing there.
- **The loader reports everything it cannot find or read, because the failures it prevents were silent.** It prints which files
  it read and which values it used (passwords and secret keys hidden, including a password that wrongly contains an unencoded
  `@` or `/`), says when it replaced a different shell value, says when no `.env` was found and what the shell supplies
  instead, warns about a file called `.env.txt`, warns about an `.env.example` placeholder or a URL whose password is not
  URL-encoded, and states which test groups will be **skipped** because their setting is missing. It reads UTF-16 files, which
  Windows PowerShell's `echo ... > .env` writes and which would otherwise yield no settings.
- **`npm run test:env`** (`tests/support/checkEnv.ts`) shows the same picture on demand and then connects to PostgreSQL,
  MySQL/MariaDB and the S3 endpoint, printing what each answered with a hint for the usual causes (wrong password, missing
  database, nothing listening). Plain ASCII output; exits 1 if a configured service rejects its settings.
- 29 tests (`tests/env.test.ts`). `.env.example` is rewritten (placeholders, the MySQL and S3 settings, URL-encoding of special
  characters in passwords) and `CONTRIBUTING.md` gains a section on running the npm tests. The Python tests still do not read
  `.env`.

### Verified

- 386 tests pass on PostgreSQL 16, MariaDB 10.11 and an S3 emulator, started from an empty environment with every setting taken
  from `.env`; typecheck and build are clean; `npm pack` lists 20 files.
  HEIC validation is a separate code path and was not touched (its tests pass).
- Not verified: Windows, MySQL 8 (the package's own tests), and multi-core throughput.

## npm `zerobucket` [0.9.1] - 2026-10-23

Documentation-only release: **no code in the package changed.** It exists so the new Performance section and the corrected
Differences table reach the npm page.

### Added (repository only, not shipped in the package)

- **`benchmarks/node/`**, a runnable benchmark project for the npm package, installed against the packed build like
  `examples/node-integration`: latency, memory, event-loop stall and throughput on PostgreSQL, SQLite and MySQL/MariaDB
  across six sizes from 10KB to 10MB (`npm run bench`), a compression and SSIM sweep (`npm run compression`), a timing of each
  validation stage (`npm run validation-cost`), and a Pillow comparison on identical files (`compare_python.py`). Results are
  in `benchmarks/node/RESULTS.md` and `COMPRESSION_RESULTS.md`. CI runs a quick smoke pass of both so the harness cannot rot.

### Documentation

- The npm README has a **Performance** section with the measured size guidance, and its Differences table gains a row for the
  JPEG encoder.
- The root README points to the npm results.

### Findings recorded (no behaviour changed)

- On the same machine and database, npm `put()` is several times slower than Python's. The cause is `validateImage()`
  forcing a full decode with sharp's `stats()`, which also computes entropy, sharpness and dominant colour: about 5-6x the cost
  of a bare decode, which matches Pillow. On 12 truncated, corrupted and intact JPEG/PNG/WebP cases a bare decode accepted and
  rejected exactly what `stats()` did. A faster validation is a possible follow-up; it is not part of this release.
- `optimize` encodes JPEG with mozjpeg: on smooth photos about half the size of Python's output at about the same SSIM.
  WebP is effectively identical between the two packages.
- Peak memory during `put()` scales with decoded pixels (about 130MB for an 11.5MB, 45-megapixel JPEG).

## npm `zerobucket` [0.9.0] - 2026-10-20

### Changed (behaviour change)

- **`beforeGet` is now only ever called with a well-formed UUID.** A malformed id (such as one taken straight from a
  URL: `/images/garbage`) can never exist, so `get`, `getStream`, `streamTo` and `metadata` now throw
  `ImageNotFoundError`, and `getMany` returns `error: "not found"` for that item, **before your hook runs**. Previously
  the hook received the raw string, which made an ordinary hook a trap: one that uses the id in SQL
  (`WHERE id = $1` on a `uuid` column) turned a request for `/images/garbage` into a database error and a `500`, a
  deny-all hook turned it into a `403`, and a hook that logged or counted accesses saw junk. Measured with the fix
  reverted: a deny-all hook answered `/images/not-a-uuid` with `403`.
  - What changes for you: a hook no longer needs to validate the id format, and a malformed id is now consistently a
    plain `404` over HTTP whatever the hook would have said. Well-formed ids are unaffected: the hook is still called,
    its denial still wins (`AccessDeniedError` / `403`), and `exists()` is still not gated.
  - If you worked around the old behaviour with your own format check, it is now redundant but harmless.
  - The Python package still passes the raw id to its hooks (see the README's Differences table).

### Documentation

- The README's Access control section states the new contract, and the example app (`examples/node-integration`) drops
  its format-check workaround and now requires `zerobucket@^0.9.0`.

### Verified

- Tests fail without the change and pass with it: hooks never called for 7 kinds of malformed id across `get`,
  `metadata`, `getStream`, `streamTo` and `getMany`; the realistic SQL-casting hook no longer errors; well-formed and
  upper-case ids still reach the hook; and the HTTP handler answers `404` for malformed ids even with a deny-all or a
  throwing hook.

## npm `zerobucket` [0.8.2] - 2026-10-19

Documentation-only release: **no code in the package changed.** It exists so the fixes below reach the npm page, which
only updates when a new version is published.

### Documentation

- **Documented a trap in `beforeGet` hooks.** The hook receives the id exactly as the caller supplied it, before
  ZeroBucket validates it, so it can be a malformed string such as one taken straight from a URL. A hook that uses it in
  SQL (`WHERE id = $1` on a `uuid` column) turns a request for `/images/garbage` into a database error and a `500`. The
  README's Access control section now says to check the format first, and to return `true` for a malformed id so
  ZeroBucket answers "not found".
- The README links the new example app (below).

### Repo only (not part of the npm package)

- **A runnable full-stack example**, `examples/node-integration`: a post, an image and a PDF written in one transaction
  (a failed upload leaves nothing behind), ETag/304 and Range/206 serving, image optimizing, a PDF validator, and a
  `beforeGet` hook that stops `/images/:id` serving a PDF and vice versa. `npm run verify` drives it over real HTTP with
  18 checks, and CI runs it against the packed build on Node 22. It is the npm counterpart of the Python
  `examples/zerobucket_integration`.

## npm `zerobucket` [0.8.1] - 2026-10-19

Documentation and parity release. One small additive feature, no behaviour change unless you opt in.

### Added

- **`migrateClassicToDedup({ skipTiered: true })` and `zerobucket migrate --to-dedup --skip-tiered`.** Classic images
  already tiered to object storage cannot be migrated (their bytes are not in the database, and dedup mode has no
  tiering). The default is unchanged: the migration **refuses** and changes nothing, and the error message now names the
  opt-in. With `skipTiered`, those images are skipped, left untouched in the classic table, and counted in the new
  `tieredSkipped` field of the result (the CLI prints it); they will not exist in the dedup tables. This gives npm the
  same capability the Python package gained in 0.25.1, which always skips. New types `MigrateToDedupOptions` and
  `MigrateToDedupResult` are exported.
- **Operations Guide for every backend** (`docs/OPERATIONS.md`, linked from the README). It previously covered only
  PostgreSQL. It now also covers the dedup tables, MySQL/MariaDB (`mysqldump`, `max_allowed_packet`, `OPTIMIZE TABLE`)
  and SQLite (backing up a WAL database, `VACUUM`). The figures in it were measured, not assumed: SQLite's main-file copy
  contained no table while data was still in the `-wal` file; a 2 MB SQLite file stayed 2 MB after deleting every row and
  fell to 8 KB after `VACUUM`; an InnoDB file stayed at 32 MB after deleting 29 of 30 rows and fell to 4 MB after
  `OPTIMIZE TABLE`; `max_allowed_packet` defaults to 16 MB on MariaDB 10.11 and 64 MB on MySQL 8.0.
- **A "Limitations (read before using in production)" section** in the README, replacing "What's not here yet" (whose
  planned MySQL operations guide now exists).

### Changed

- `MigrateToDedupResult` gains `tieredSkipped` (always `0` unless `skipTiered` is set). Code that compares the whole
  result object with strict equality needs the new field.
- The README's "Differences from the Python package" table was brought up to date with Python 0.25.1. Four rows were
  stale: migration re-runs and batching, dedup lock ordering, `delete(connection=...)` on tiered images, and CLI
  `verify` on tiered rows are now the same in both packages or differ only as described. It also gains rows for MySQL
  retry/metrics and tiered-row handling in migration.

### Verified

- The new migration and CLI tests pass against PostgreSQL 16; typecheck and build are clean.

## npm `zerobucket` [0.8.0] - 2026-10-11

### Added -- MySQL / MariaDB: dedup mode and the CLI

- `new ZeroBucket({ mysql: url, dedup: true })` (and `MySQLBackend({ dedup: true })`): content-addressed storage with
  reference counting, on the Python package's own tables (`zerobucket_blobs`, `zerobucket_image_refs`). `SHOW CREATE TABLE`
  was compared against tables created by the Python `MySQLBackend`: both dedup tables are byte-identical. The conformance
  harness now runs a MySQL dedup section in both directions (Python-written refs to a shared blob deleted from Node and the
  reverse, ref_count 3 -> 2 each way). `dedup: true` together with `objectStorage` throws, and `tierToObjectStorage()` is
  refused in dedup mode, as in the other backends. `migrate --to-dedup` stays PostgreSQL-only (also true in Python).
- The `zerobucket` CLI works on MySQL/MariaDB: a `mysql://` or `mariadb://` `--database-url` (or `ZEROBUCKET_DATABASE_URL`)
  selects it. `init`, `migrate`, `info`, `verify` and `tier` all run, in classic and dedup mode. The CLI test matrix now has
  a third backend: the same 19 scenarios that run against PostgreSQL and SQLite run against MySQL (19/19). The Python CLI has
  no MySQL support, so there is no reference output; on-disk size comes from `information_schema` and is labelled
  approximate (MySQL 8 caches those statistics for up to 24 hours).
- `MySQLBackend.getInfo()` and `listImages()` (what the CLI uses): counts, sizes, per-format breakdown, dedup savings,
  tiered counts, and filters by size, age (compared against `UTC_TIMESTAMP`, since stored times are naive UTC), sampling and
  limit.

### Fixed -- batch deletes could deadlock on MariaDB (found while building dedup; also affected classic mode in 0.7.0)

- `deleteMany` used `SELECT ... FOR UPDATE` followed by `DELETE ... WHERE id IN (...)`. On **MariaDB 10.11**, with a small
  table, that delete is planned as a full scan (`EXPLAIN`: `type=ALL`) while the ordered `SELECT` gets a range plan, and a
  scan under REPEATABLE READ locks every row it passes, including rows another batch holds. Two overlapping `deleteMany`
  calls then deadlocked: measured 126 deadlocks in 300 concurrent transactions. Retry hid it in normal use (a deadlock
  rolls back and the call is re-run), but it cost latency and surfaced with `maxRetries: 0`.
- **On MySQL 8.0.46 the same test does not deadlock**: it plans that delete as a `range` over just the listed keys. With
  the old code restored, both deadlock tests passed there. So this was a MariaDB-plan problem, not a MySQL 8 one; the fix is
  harmless on MySQL 8 and no longer depends on what the optimizer chooses.
- Measured alternatives on MariaDB 10.11: `FORCE INDEX (PRIMARY)` alone, 142 deadlocks; `READ COMMITTED`, 142; **a
  set-based `SELECT ... FOR UPDATE ... ORDER BY id` followed by point deletes by primary key, 0** (also 0 with a
  concurrent writer on the same blobs, 450 transactions). Batches now do that, in classic and dedup mode. Dedup blob counts
  are decremented, and blobs removed, one checksum at a time in sorted order.
- The Python `MySQLBackend` has the same `IN`-list delete but did **not** deadlock when measured the same way (two
  `delete_many` calls released together by a barrier, retry disabled, 300 calls each in classic and dedup mode: 0
  failures). It has no `ORDER BY`, so both its statements get the same full-scan plan, take locks in the same order and
  merely serialize; the Node deadlock needed the mixed plan (a range-planned `SELECT ... ORDER BY id` followed by a
  scanned `DELETE`). That is a property of the optimizer on small tables, not a guarantee, and nothing here changes Python.
- A regression test covers classic mode and was checked to be able to fail **on MariaDB**: with the old `IN`-list delete
  restored it fails with the real "Deadlock found" error; with the fix it passes. The dedup suite's opposite-order test was checked
  the same way for both halves: restoring the `IN`-list refs delete fails it, and removing the sort on the blob upserts
  fails it (3 of 3 attempts).

### Changed (tests)

- The MySQL tests no longer assume the default test password. One test built its "wrong password" URL by string-replacing
  `zerobucket:zerobucket@`, which silently did nothing with any other password and then failed because the "wrong"
  password was correct. Found by running the suite with a custom password (needed on servers with a password policy such
  as MySQL's `validate_password`); the URL is now parsed and its password replaced.

### Verified

- 46 more tests than 0.7.0 (323 in total with Postgres, MariaDB and a moto S3 server all live). The MySQL, dedup and CLI
  test files (137 tests) were run five times back to back on the final code without a failure, using a database user with
  no `PROCESS` or `SUPER` privilege.
- **Real MySQL 8.0.46** (not just MariaDB): the MySQL, dedup and CLI test files pass 137/137, five times in a row; the
  Node/Python conformance harness passes (classic and dedup); and `SHOW CREATE TABLE` is byte-identical between the Python-
  and Node-created classic, blobs and refs tables. The account in that run existed only for `127.0.0.1` with the default
  `caching_sha2_password` plugin, and both mysql2 and PyMySQL logged in.

## npm `zerobucket` [0.7.0] - 2026-10-10

### Added -- MySQL / MariaDB backend (classic mode)

- `new ZeroBucket({ mysql: "mysql://user:pass@host:3306/db" })` (also `mariadb://`, or bring your own pool with
  `mysqlPool`), and `MySQLBackend` for direct use. New optional peer dependency: `mysql2 >=3.23.1`.
- Everything the other backends do except dedup: put/get/putMany/getMany/delete/deleteMany/exists/metadata, streaming and
  byte ranges, access-control hooks, optimize pipeline, custom validators, HEIC, `onOperation` metrics, retry with
  backoff, pooling (`poolMaxSize`, `poolTimeoutMs`), object-storage tiering (`tierToObjectStorage`, transparent reads,
  real S3 Range requests for tiered streams) and `connection` (your own `mysql2` transaction).
- **Same database as the Python package.** The table is byte-identical to the one the Python `MySQLBackend` creates
  (`SHOW CREATE TABLE` compared, 19 lines each), and the conformance harness now runs a MySQL section: Node-written rows
  are read by Python and Python-written rows by Node, including tiered rows and each side cleaning up the other's S3 objects.
- Not available yet: `dedup: true` (throws a clear `TypeError` rather than being ignored) and the `zerobucket` CLI for
  MySQL. Both exist in the Python package.

### Behaviour worth knowing (each verified against MariaDB 10.11)

- No `RETURNING` (MySQL 8.0 has none): `delete`/`deleteMany` use `SELECT ... FOR UPDATE` then `DELETE` in one transaction.
- Timestamps are written as UTC strings, so the server's and the process's timezone cannot change what is stored.
- Blobs are sent with prepared statements (raw bytes, not a hex literal). An image over the server's `max_allowed_packet`
  fails with an error that says so and how to raise it, and is not retried.
- `mysql2`'s pool has no acquire timeout, so `poolTimeoutMs` is implemented in the adapter. Timing out waiting for a free
  connection throws a clear `StorageError` and is not retried. A waiter that gives up never leaks a connection.
- Retry covers connection loss, lock-wait timeout (1205), deadlock (1213), server shutdown and too-many-connections. A retry
  re-runs the whole operation on a fresh connection after a full rollback, never one statement, and a connection that
  failed is destroyed rather than returned to the pool.
- On a caller-supplied `connection`, multi-statement calls first probe for an open transaction (`SAVEPOINT` + `ROLLBACK TO`
  fails with error 1305 when there is none): inside one they use a savepoint so a failed call undoes only its own work;
  in autocommit mode they open and commit their own transaction. Never retried, never commits your transaction.
- Migration takes a server-side lock (`GET_LOCK`) and issues **no DDL when the schema is already current**. Even a no-op
  `ALTER TABLE` needs an exclusive metadata lock, which waits behind every open transaction while all later queries on the
  table queue behind it, so starting an app instance during a long transaction could stall all traffic. (Measured on the
  Python package, which runs `ALTER TABLE ... MODIFY data LONGBLOB NULL` on every startup: with another transaction holding
  the table, `MySQLBackend` startup did not return until that transaction ended, 8 s in the test, and its `pool_timeout`
  does not apply to the DDL.)

### Security -- `mysql2` minimum

- The peer range is `>=3.23.1`, chosen with `npm audit`, not by guess: every `mysql2` before 3.23.1 has a published
  advisory (critical ones before 3.9.7, high before 3.22.0, moderate through 3.23.0), and 3.23.1 is the first release
  that audits clean. The first draft of this change said `>=3.9.0`, which would have allowed the critical ones.

### Verified

- 47 new tests against a real MariaDB 10.11 plus a moto S3 server, run three times back to back without a flake, with
  a least-privilege database user (no `PROCESS`/`SUPER`), and on both `mysql2` 3.24.5 and the new minimum 3.23.1.
- Full existing suite and the Postgres/SQLite/dedup conformance sections still pass.
- Real MySQL 8.x was **not** available; the SQL avoids MariaDB-only features, but MySQL 8 is expected, not verified.

### Changed

- CI: the npm job now has a MariaDB service, so the MySQL tests and the MySQL conformance section run there (without it
  they would have skipped silently).

## npm `zerobucket` [0.6.1] - 2026-10-10

### Security -- `sharp` peer range raised from `>=0.33.0` to `>=0.35.5`

- `sharp` is the library that decodes untrusted uploads, and every version before 0.35.5 bundles image libraries with
  published high-severity advisories. `npm audit` flags each of these ranges: `<0.35.0` (libvips, GHSA-f88m-g3jw-g9cj),
  `<0.35.4` (libheif, GHSA-rgj7-g3m4-5g8c) and `<0.35.5` (librsvg, CVE-2026-96889). 0.35.5 is the first version that
  audits clean, so it is the new minimum. The old range still permitted all of the vulnerable ones.
- Users who ran `npm install sharp` already received a fixed version; this change makes the package state it, so a
  dependency resolver or an old lockfile can no longer quietly keep a vulnerable `sharp` under `zerobucket`.
- The dev dependency moved from `^0.33.5` to `^0.35.5`, so the whole test suite now runs against the fixed version
  (libvips 8.18.7).

### Fixed

- Type-checking against `sharp` 0.35: its typings are split into ESM and CommonJS variants, and under the ESM one the
  callable is the module's `default` rather than the module itself, which made `tsc` fail in `validation.ts` and
  `optimize.ts`. The internal `Sharp` type now resolves to the callable under either shape. Runtime behaviour is unchanged:
  the loader already accepted both module shapes.
- Two tests (`tests/sqlite.test.ts`: many processes opening one new file; `tests/heic.test.ts`: the worker-lifecycle exit
  check) generated a child script that imported the library by a raw Windows path (`C:\...`), which Node's ESM loader
  rejects (`ERR_UNSUPPORTED_ESM_URL_SCHEME`). Both now import by `file://` URL. Test-only: the library itself was not
  affected, and both tests passed on Linux.

### Verified

- Full suite on `sharp` 0.35.5: 230 passed, 0 skipped (Postgres, SQLite, and S3 tiering/CLI against a moto server); 190
  passed and 40 skipped without the S3 server. The same suite on 0.33.5 gave 190 passed with the 40 S3-dependent tests
  skipped, so no test changed result.
- The built CommonJS (`dist/index.cjs`) and ESM (`dist/index.js`) bundles each validated and optimized a real image
  through `sharp` 0.35.5.

### Notes

- Upgrading from 0.6.0: if you pinned `sharp` below 0.35.5, run `npm install sharp@latest`. `sharp` itself needs Node
  20.9 or newer.

## npm `zerobucket` [0.6.0] - 2026-10-07

### Added -- HEIC / HEIF (iPhone photos), parity with the Python `[heic]` extra

- With the optional peer dependency `libheif-js` (libheif + libde265 as WebAssembly), HEIC is accepted by content
  (`ftyp` brands `heic heix hevc heim heis mif1 msf1`, same list as Python), fully decoded to validate, and stored
  as-is with mime `image/heic`. Without it, a HEIC gets an "install libheif-js" error, never a "corrupt" one.
- `optimize` converts FROM HEIC to jpeg / webp / png (orientation applied). Converting TO HEIC is not available (no HEVC
  encoder for Node) and says so; `optimize: true` on a HEIC requires an explicit `format`.
- Decoding runs in a dedicated worker thread: a 12-megapixel photo is ~2 s of CPU and must not freeze a server.
  Verified by a test that the event loop keeps ticking while a 12 MP HEIC decodes.
- Pixel bombs are refused from the container header before any decoding; corrupt files are rejected with libheif's own
  diagnosis, which is no longer printed to stderr.
- Conformance: Node (`libheif-js`) and Python (`pillow-heif`) give identical verdicts on valid, portrait and truncated
  HEIC files, in all four conformance flows (Postgres and SQLite, classic and dedup).
- 19 new tests; HEIC fixtures were made by an independent encoder (`tests/fixtures/make_heic_fixtures.py`).

### Fixed (found while building this)

- Worker lifecycle: the decoder worker is now referenced only while a job is in flight. Previously an idle worker kept
  any script or CLI from ever exiting, and an unreferenced one let the process exit mid-decode. A dying worker's late
  `exit` event can no longer fail the jobs of its replacement. A worker crash is reported as a server fault
  (`StorageError`), not as a corrupt image. Each is covered by a regression test that fails when the bug is reintroduced.

### Notes

- `libheif-js` is LGPL-3.0 and is **not** bundled: users install it themselves, which keeps this package MIT.
- The library build now shims `import.meta.url` for CommonJS (`tsup` `shims: true`).

## npm `zerobucket` [0.5.0] - 2026-10-06

### Added -- `zerobucket` command line tool (parity with the Python package's CLI)

- Commands `init`, `migrate`, `info`, `verify`, `tier` with the same flags, messages and exit codes as Python
  (0 ok / 1 problems found or operation failed / 2 usage or connection error). Output was compared against the Python
  CLI on the same database: identical apart from fixes below.
- Beyond Python's CLI: works on **SQLite** (`--sqlite PATH`, `ZEROBUCKET_SQLITE_PATH`) and in **dedup mode** (`--dedup`);
  `info` reports tiered images and dedup savings; `verify` skips tiered images with a note, or verifies them with
  `--bucket`; `migrate --to-dedup` exposes the classic -> dedup copy (PostgreSQL).
- `info` / `verify` / `tier` never create a missing database or schema.
- Zero new dependencies (Node's built-in `util.parseArgs`). `bin: zerobucket` -> `dist/bin.js` (ESM, shebang).
- Backend maintenance methods `getInfo()` and `listImages()` (filters: sample, limit, min size, older than, untiered only).
- 44 new tests: both backends x classic/dedup, usage errors, corruption detection (including a corrupted dedup blob
  flagging every reference), tiering filters (`--min-size`, `--older-than`, `--limit`, `--dry-run`) against a real S3 API,
  and a real child-process test that exit codes reach the shell. Mutation-checked: `info` creating a database, `verify`
  touching tiered rows, `--min-size` being ignored, and `verify` exiting 0 on corruption each make a test fail.

### Fixed

- Python's `verify` crashes on tiered rows (`bytes(None)`); the npm CLI skips or verifies them. (Python fix pending.)
- Build: `dist/` is now cleared by the `build` script, so parallel library/CLI builds cannot delete each other's output.

## npm `zerobucket` [0.4.0] - 2026-10-05

> **Release note:** versions 0.1.1, 0.2.0 and 0.3.0 below were internal development milestones and were
> **never published to npm separately**. 0.4.0 is the first npm release after 0.1.0 and contains everything
> described in the 0.1.1, 0.2.0, 0.3.0 and 0.4.0 entries.

### Added -- SQLite (parity with the Python package's SQLite adapters)

- `new ZeroBucket({ sqlite: "./images.db" })` (or `":memory:"`), on `better-sqlite3` (optional peer dependency, loaded lazily).
  Classic and dedup modes, streaming and byte ranges, object-storage tiering, hooks, the HTTP handler, optimize,
  validators, `onOperation`. Same file format as the Python `SQLiteBackend` (`storage_backend='sqlite'`, TEXT uuid ids,
  ISO-8601 microsecond timestamps), so Node and Python can share one `.db` file.
- Designed for a synchronous driver inside an async server: lock contention is waited out with async retries
  (`busyTimeoutMs`, default 10 s), never by blocking the event loop; one connection with each unit of work atomic
  (`BEGIN IMMEDIATE`); WAL set once and only if needed; an in-process async write lock.
- Tiering uses its own connection and `BEGIN IMMEDIATE` (whole-database lock for the upload; reads unaffected). A failed
  upload rolls back and leaves the row untouched. `connection` on SQLite takes a `better-sqlite3` Database;
  multi-statement operations use a `SAVEPOINT`.
- `Connection` type (`Queryable | SqliteDatabaseLike`) for the `connection` option; the Postgres backend rejects a
  SQLite handle with a clear error and vice versa.
- Adapter helpers shared by both backends (`adapters/shared.ts`) so they cannot drift apart.
- 34 new tests, including: a second PROCESS holding the write lock while the event loop is verified to keep running;
  8 processes opening one brand-new file at once (the scenario that failed on Windows in the Python package);
  atomicity on autocommit and in-transaction handles; whole-database tiering lock semantics; dedup refcounts under
  concurrency. Mutation-checked: blocking driver waits, committing before the upload, removing the savepoint wrapper, and
  deleting objects inside a caller transaction each make a test fail.
- Conformance harness now also runs on a shared SQLite file in classic mode (with S3 tiering interop) and dedup mode.

### Changed

- Test runs now skip the SQLite suite automatically on Node < 22 (`better-sqlite3` 13 requires Node 22+ and crashes on
  older versions). All other tests pass on Node 20 too. Documented: Postgres works on Node 20+, SQLite needs Node 22+.
- `migrateClassicToDedup()` now always returns a promise (it threw synchronously on backends without support).

### Not available on SQLite

- `migrateClassicToDedup()` (as in Python, which only has it for Postgres).

## npm `zerobucket` [0.3.0] - 2026-10-04

_Internal milestone, not published to npm separately (shipped as part of 0.4.0)._

### Added -- dedup mode (parity with the Python package)

- `new ZeroBucket({ dedup: true })`: content-addressed storage with reference counting, same
  `zerobucket_blobs` / `zerobucket_image_refs` schema as Python, so both packages share one dedup database.
  Works with every existing feature (hooks, streaming, ranges, HTTP handler, optimize, validators, metrics, retry).
  Combining `dedup` with `objectStorage` throws, as in Python.
- `migrateClassicToDedup()`: non-destructive, id-preserving, batched, re-runnable; refuses tiered classic rows.
- Multi-statement operations are now atomic on a caller-supplied `connection` even with no open transaction
  (savepoint inside the caller's transaction, otherwise a transaction of our own). This also hardens classic `putMany`.
- 24 new tests, including: 20 concurrent puts => `ref_count == 20`; put racing the delete of the last reference (25
  rounds, retry disabled); overlapping batches in opposite orders with retry disabled (no deadlocks); atomicity on an
  autocommit connection; migration paging across tied timestamps. Mutation-checked: removing the sorted lock order, the
  atomic wrapper, or the exact-count decrement each makes a test fail.
- Cross-language conformance now also runs in dedup mode: each package deletes a reference to a blob the other
  created, and the ref_count decrements by exactly one with the other reference still readable.

### Found while building

- A migration keyset cursor that round-tripped `created_at` through a JS `Date` (milliseconds) looped forever on
  Postgres microsecond timestamps. Fixed by passing timestamps as text; a no-progress guard now aborts instead of looping.

## npm `zerobucket` [0.2.0] - 2026-10-03

_Internal milestone, not published to npm separately (shipped as part of 0.4.0)._

### Added -- object-storage tiering (parity with the Python package)

- `ObjectStorage` (S3-compatible: AWS S3, MinIO, R2, B2, Spaces) and `ZeroBucket({ objectStorage })`.
  `@aws-sdk/client-s3` is an optional peer dependency, loaded lazily.
- `tierToObjectStorage(id)`: explicit, idempotent (`true` / `false` already tiered / `ImageNotFoundError`).
  The upload runs inside the row-locking transaction, so a failed upload leaves the row untouched.
- Transparent reads of tiered rows in `get`, `getMany`, `getStream`/`streamTo`/`toWebStream`, byte ranges and the HTTP
  handler. Streaming uses real S3 `Range` requests. Size mismatches and missing/short objects raise `StorageError`.
- `delete`/`deleteMany` remove the object after the row. Object-delete failures never fail the delete and are
  reported as `object_storage_delete` events.
- Node and Python interoperate on one table and one bucket (same key scheme); the conformance harness now verifies
  tiering both ways, including cross-package object cleanup.
- 20 new tests against a real PostgreSQL 16 and a real S3 HTTP API. Mutation-checked: reintroducing each of the
  following makes a test fail (UPDATE-before-upload without a transaction; dropping `FOR UPDATE`; deleting objects inside a
  caller transaction).

### Behaviour differences from Python (deliberate)

- `delete(id, { connection })` does not delete the S3 object, so a rolled-back transaction cannot lose data. Python 0.25.0
  deletes it immediately, which leaves a restored row pointing at a missing object.

## npm `zerobucket` [0.1.1] - 2026-10-02

_Internal milestone, not published to npm separately (shipped as part of 0.4.0)._ No runtime code changes
from 0.1.0; moved the release workflow to npm Trusted Publishing.

### Changed

- npm README status line now reads "early (0.1.x)" instead of naming one exact version.
- `tsconfig.json` now also type-checks `conformance/` (development tooling, not shipped).
- Release workflow (`publish-npm.yml`) switched to Trusted Publishing on Node 24 / npm >= 11.5.1.

## npm `zerobucket` [0.1.0] - 2026-10-01

New, independently-versioned package in `packages/typescript/`
(npm tags use the `npm-v*` prefix, e.g. `npm-v0.1.0`).

### Added -- Node.js/TypeScript package, PostgreSQL classic mode

- `ZeroBucket` async client: `put/putMany/get/getMany/metadata/exists/delete/deleteMany`,
  `getStream/streamTo/toWebStream` (with server-side byte ranges), `connection=` transaction
  participation, `beforeGet`/`beforePut` fail-closed hooks, `onOperation` metrics, pooling,
  retry/backoff, `optimize`, pluggable `ContentValidator` + `PDFValidator`.
- `zerobucket/http`: Web-standard `createImageHandler()` (ETag/304, Range/If-Range/206/416, HEAD)
  plus `toNodeHandler()` for Express/Fastify/`node:http`. This also delivers the HTTP range-request
  item that was never built for the Python package.
- Uses the **same schema** as the Python package; a Node and a Python app can share one database.
  `conformance/` verifies this in both directions and checks validation parity on a shared corpus.
- 89 tests against a real PostgreSQL 16, including regression tests for hazards found while building
  the Python adapters (whole-transaction retry, explicit pool timeout, concurrent first-use migration).
- Found and fixed during development: `putMany` initially queued concurrent queries on one `pg`
  client, which `pg` deprecates (removal in pg@9); now sequential, with a test that fails if the
  warning ever returns.
- Not yet: dedup, tiering, SQLite, MySQL, HEIC. See `packages/typescript/README.md`.

## [0.26.0] - 2026-10-20

Makes the Python package consistent with npm `zerobucket` 0.9.0: **a malformed id is "not found" everywhere, and a
`before_get` hook only ever sees a well-formed UUID.** This is a behaviour change, hence a minor version.

### Changed (behaviour change)

- **`before_get` is only ever called with a well-formed UUID.** Ids are always UUIDs generated by `put()`, so a string
  that is not one (for example `"garbage"` taken from a URL) can never exist. `get`, `metadata`, `get_stream` and
  `stream_to` now raise `ImageNotFoundError`, and `get_many` returns `error="not found"` for that item, **before the
  hook runs**. Previously the hook received the raw string: a hook that used the id in SQL (`WHERE id = %s` on a `uuid`
  column) turned `/images/garbage` into a database error and a 500, a deny-all hook turned it into a 403, and a hook
  that logged accesses saw junk. Well-formed ids are unaffected: the hook is still called, its denial still wins
  (`AccessDeniedError`), and `exists()` is still not gated.
- **The PostgreSQL backends (sync and async, classic and dedup) now answer "not found" for a malformed id instead of
  raising `StorageError`.** Before, `PostgresBackend` / `AsyncPostgresBackend` raised
  `StorageError("invalid input syntax for type uuid")` for a malformed id on **every** operation, including `exists()`,
  `delete()`, `get_many()`, `delete_many()` and `tier_to_object_storage()`. They now return `None` / `False`, skip the id
  in a batch (one bad id no longer fails the whole batch), and make no database round trip, so no `on_operation` event is
  emitted for it. `SQLiteBackend` and `MySQLBackend` already behaved this way; this makes all three match, and matches
  the npm package.
  - **Code that caught `StorageError` to detect a bad id needs updating**: it now gets `ImageNotFoundError` (reads) or
    `False` (`exists`/`delete`).
  - **Only the canonical hyphenated form is accepted, case-insensitively** (`xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`).
    PostgreSQL's own `uuid` type also accepted `{braces}` and the 32-hex form without hyphens, so `get("{...}")` used to
    find the row on Postgres (measured on 0.25.1) and is now "not found". Ids returned by `put()` are always canonical,
    so this only affects ids you reformatted yourself.
  - **`uuid.UUID` objects are still accepted** (and passed to a hook unchanged). Django's `<uuid:image_id>` URL converter
    hands the client a `uuid.UUID`, not a `str`; a first version of this change rejected them and the Django suite
    caught it (every served image would have been a 404), so there is now a regression test for it.

### Verified

- 460 tests pass (47 new) against PostgreSQL 16, MariaDB 10.11 and **MySQL 8.0.46**, and the 26 django-zerobucket tests
  pass. Run against the 0.25.1 code, 19 of the new tests fail (the Postgres behaviour and the hook cases on every
  backend); the other new tests pass on both, which is the intent (SQLite/MySQL were already correct).
- The new tests cover 8 kinds of malformed id across `get`, `metadata`, `get_stream`, `stream_to`, `exists`, `delete`,
  `get_many` and `delete_many` on Postgres, Postgres dedup, SQLite and MySQL; the async Postgres client; tiering; and a
  realistic hook that casts the id to a uuid in SQL.

## [0.25.1] - 2026-10-18

Bug-fix release: the Python half of the "fix both sides" pass that began while building the npm package. Every item
below was reproduced with a failing test first and checked to pass after the fix (and, for the S3 and lock-ordering
fixes, to fail again with the fix removed).

### Fixed

- **Data loss: `delete(connection=...)` / `delete_many(connection=...)` removed the object-storage copy of a tiered image
  before the caller's transaction committed.** If the caller then rolled back, the row came back but its object was gone,
  so `get()` failed permanently. With `connection=` the object is now left in place (the caller owns the transaction, so
  only the caller knows the outcome); remove it yourself after committing with `ObjectStorage.delete(key)`. Without
  `connection=` nothing changes: the row delete commits first, then the object is removed. Fixed in the PostgreSQL,
  MySQL and SQLite backends. This mirrors the npm package.
- **Dedup batches could deadlock on PostgreSQL.** `put_many` and `delete_many` took blob row locks in the caller's order, so
  two overlapping batches in opposite orders deadlocked. Reproduced with retry disabled (2 threads, 150 shared blobs,
  fails 3 of 3 runs without the fix, passes 3 of 3 with it). Blob upserts and decrements now run in sorted checksum order
  in the PostgreSQL and MySQL backends; returned ids still follow the caller's order. (An earlier note here said this was
  unreproduced for Python; that was an inference about MySQL, and PostgreSQL does deadlock.)
- **`migrate_classic_to_dedup`**: re-running it failed with a duplicate-key error and rolled everything back; it now skips
  ids already migrated and does not double-count any blob's `ref_count`. Tiered rows (NULL `data`) made it fail on the NOT
  NULL blob column; they are now skipped and reported as `tiered_rows_skipped`, and stay untouched in the classic table.
  It also loaded the whole table into memory; it now streams from a server-side cursor in batches (`batch_size=200`). The
  summary gains `already_migrated_skipped` and `tiered_rows_skipped`; existing keys are unchanged.
- **CLI `verify` crashed on tiered rows** (`TypeError` from `bytes(None)`). Tiered rows are now skipped and counted in the
  output; rows stored in the database are still checked.
- **MySQL/MariaDB startup could stall all traffic.** Startup ran `ALTER TABLE ... MODIFY data LONGBLOB NULL` every time.
  Even a no-op ALTER waits behind any open transaction that has touched the table and blocks every other statement on it
  meanwhile. It now runs only when `data` is still NOT NULL, so a current schema issues no DDL. Sync and async; the
  regression test holds an open transaction and fails (blocks) with the old code. This is the same issue found in the
  npm adapter.

### Changed

- The `tier_to_object_storage()` docstring wrongly said a concurrent `get()` blocks. Measured on PostgreSQL: a `get()`
  returned in about 1 ms while the row was locked; a concurrent `delete()` or `tier_to_object_storage()` on the same id
  does wait.

### Tests

- The test suite now probes PostgreSQL once, directly (3 s limit), and prints the result in the pytest header. If
  the login fails, every test that needs Postgres is skipped immediately with the reason, instead of each one waiting out
  a 10 s pool timeout. Before, `test_access_control.py` and six other modules built `ZeroBucket` directly and bypassed the
  skip guard, so a wrong password meant minutes of slow failures.

### Not changed

- The author email in `pyproject.toml` (this package and `django-zerobucket`) is still the `your-email@example.com`
  placeholder; it needs the real address.
- The `UTC`-on-3.10 and CI-service fixes from 0.21.1 are unaffected; Python 3.10 and 3.11 were not available to run here.

### Verified

- 413 tests pass (14 new) against PostgreSQL 16, MariaDB 10.11 and a moto S3 server.

## [0.25.0] - 2026-09-29

### Added -- MySQL/MariaDB on_operation metrics and automatic retry/backoff

- `MySQLBackend` (sync only -- see below) now supports `on_operation`,
  `max_retries`, and `retry_base_delay`, same names and defaults
  (`None`/3/0.1) as `PostgresBackend`. Same restriction, stated in the
  class docstring: retry and the metrics hook apply only to
  ZeroBucket's own internally-pooled connections; a call made with
  your own `connection=` is never retried automatically, so it can't
  silently interfere with a transaction you're managing yourself.
- **Retry classification is simpler than Postgres's, for a genuine
  driver-design reason, not laziness.** Postgres needs two checks
  (`OperationalError` for connection loss, plus a SQLSTATE set for
  deadlock/serialization failure, which psycopg raises as separate
  exception classes). PyMySQL bundles connection loss, lock-wait
  -timeout (1205), AND deadlock (1213) all under the single
  `OperationalError` class -- confirmed empirically against a real
  MariaDB instance (a genuine two-transaction deadlock, and a genuine
  lock-wait-timeout via a held `SELECT ... FOR UPDATE`), not assumed
  from documentation. One `isinstance` check is correct and
  sufficient.
- Retry happens at the whole-`work()`-closure boundary, not
  statement-by-statement -- a retried attempt re-runs a multi-statement
  operation (dedup `put()`, `tier_to_object_storage()`) from scratch on
  a fresh connection after a full rollback, never assuming partial
  progress survived. Worth being explicit about since it looks
  superficially similar to, but is fundamentally different from, the
  DBUtils failover hazard this adapter disabled last release
  (`_never_fail_over()`) -- that hazard replayed a single statement
  assuming the rest of the transaction was intact elsewhere; this
  retry always restarts the whole logical operation.
- Migration is now routed through `_run()` (previously a one-off
  connect/commit) specifically so it gets the same retry treatment as
  every other operation, matching `PostgresBackend.migrate()`'s own
  choice, and emits an `operation="migrate"` event when `on_operation`
  is set at construction.
- Dedup-mode operations report the SAME operation name as their
  classic-mode counterpart (`put`, not `put_dedup`) -- verified
  directly with a test asserting the exact set of names seen, not just
  that events fire.
- 12 new tests, all against real MariaDB 10.11: the retry
  classification itself (lock-wait-timeout and deadlock both
  `OperationalError`, `IntegrityError`/`ProgrammingError` are not),
  recovery from an injected transient error, exhaustion after
  `max_retries`, non-retryable errors never retried, `connection=`
  never retried, success/failure event shape, callback-exception
  isolation (a broken `on_operation` callback must never break the
  real operation), the migrate event, dedup naming, and
  `get_stream()` emitting one event per chunk plus the metadata
  lookup. **Plus one real, end-to-end (not synthetic) test**: a
  genuine InnoDB lock-wait-timeout forced by holding a row lock from a
  separate connection longer than the retried attempt's own session
  timeout, confirming the retry actually recovers once the lock
  clears -- not just that an injected exception gets retried. The full
  MySQL suite (74 tests) and this specific timing-sensitive test were
  each run multiple times back to back with no flakiness observed.
  SQLite sync/async and CLI suites re-verified alongside this, lint
  clean.
- Verified from a fresh venv install of the built wheel: real
  `on_operation` events collected from a genuine
  `put`/`get`/`delete`/`migrate` sequence against real MariaDB, plus a
  real retry-loop exercise against the actual pooled connection
  showing `retry_count == 2` on the returned event.
- **Deliberately NOT added to `AsyncMySQLBackend`.** Matches
  `AsyncPostgresBackend`'s own scope decision exactly, stated in its
  docstring as "no automatic retry ... and no on_operation metrics
  hook in this first pass" -- MySQL's async adapter has consistently
  matched `AsyncPostgresBackend`'s scope rather than sync MySQL's
  fuller one throughout this whole effort (dedup, tiering-as-a
  -caller-facing-feature, and now retry/metrics), and this round
  keeps that consistent rather than making MySQL's async adapter the
  first to diverge from it.
- This closes the gap between `MySQLBackend` and `PostgresBackend`:
  the two things Postgres had that MySQL didn't (connection pooling,
  retry/metrics) are both done as of this release and last.

## [0.24.0] - 2026-09-28

### Added -- MySQL/MariaDB connection pooling (sync and async)

- `MySQLBackend` and `AsyncMySQLBackend` now pool connections, with
  the same three knobs, names and defaults as `PostgresBackend`:
  `pool_min_size=1`, `pool_max_size=5`, `pool_timeout=10`. Before this,
  every operation opened and closed its own connection. Verified
  against the server's own connection counter, not just that calls
  succeed: 40 operations through a 2-slot pool open at most 2
  connections. Pool creation connects eagerly, so a bad address fails
  at construction with `StorageError`, same as Postgres.
- **Where the pool comes from differs by side.** PyMySQL ships no pool
  (psycopg does), so the sync backend uses **DBUtils' `PooledDB`**, now
  part of the `zerobucket[mysql]` extra (pure Python, no dependencies
  of its own). aiomysql ships its own (`aiomysql.create_pool`), so
  `AsyncMySQLBackend` needs nothing new. Pooling is default behavior
  here, not opt-in, like Postgres.
- **`pool_timeout` is this library's own code on both sides**, because
  neither pool has an acquire timeout. Confirmed by reading DBUtils'
  source: `blocking=True` waits forever, `blocking=False` raises
  immediately, nothing in between. Sync: a bounded retry loop with
  capped exponential backoff around `blocking=False`. Async:
  `asyncio.wait_for()` around `pool.acquire()`. Both raise a clear
  `StorageError` after roughly `pool_timeout` seconds, and both are
  tested in both directions (times out when exhausted; a waiter is
  served promptly when a slot frees).
- **Two real problems in DBUtils, found by running the tests, not by
  reading its docs:**
  1. **It silently re-runs failed statements.** The existing
     row-lock test (`test_tier_row_lock_blocks_writes...`) started
     failing with "DID NOT RAISE" once the pool was in. DBUtils treats
     any `OperationalError` from `execute()` as "the connection broke"
     and, unless told a transaction is open (only through its own
     `begin()`, which this code never calls), reconnects and replays
     that one statement. MySQL reports lock-wait timeouts (1205) and
     deadlocks (1213) as `OperationalError`, so the blocked UPDATE was
     retried on a new connection until the lock cleared. Beyond the
     test, this is a correctness hazard: dedup `put()` runs two
     statements in one transaction, and replaying only the second on a
     fresh connection would silently half-apply it. Fixed by passing
     `isfatal=_never_fail_over` so the original error always
     propagates and `_run()` rolls back. Stale idle connections are
     still detected at checkout (`ping=1`), which is the case pooling
     actually needs. A dedicated regression test now guards this.
  2. **`PooledDB.close()` leaves the pool usable.** A new test
     asserting that a closed backend raises failed: DBUtils only drops
     idle connections and keeps handing out new ones (psycopg_pool
     raises instead). My first draft of the `close()` docstring claimed
     the opposite. Fixed with an explicit `_closed` flag; `close()` is
     idempotent.
- One real difference from DBUtils on the async side: aiomysql's pool
  needs an explicit `pool.release(conn)`; `conn.close()` would
  disconnect. `_run()` releases in a `finally`, so a failed operation
  (which rolls back) never loses its slot; covered by a single-slot
  pool test.
- 14 new tests (88 for the MySQL adapters now), all against real
  MariaDB 10.11: reuse counted at the server, exhaustion timeout,
  waiter served on release, 30 threads / 30 tasks through a 3-slot
  pool, failed operation not poisoning the pool, no statement replay
  after an `OperationalError`, unreachable server, close semantics.
  The whole MySQL suite was run three times back to back to check for
  flakiness (88 passed each time). Also re-verified: SQLite sync/async
  and CLI suites, lint clean.
- Verified from three fresh venvs of the built wheel: no extra
  (import works, `MySQLBackend` raises a clear `StorageError` naming
  PyMySQL and DBUtils); `[mysql]` (DBUtils installed, PyMySQL resolves
  to the latest 1.2.3, 20 threads through a 3-slot pool all
  round-trip); `[mysql,mysql-async]` (PyMySQL pinned to 1.1.3 by the
  async extra, 20 tasks through a 3-slot pool all round-trip).
- Not done, still explicit follow-up: `on_operation` metrics and
  retry/backoff for the MySQL adapters (Postgres has both). Note that
  the retry decision now has a real reason to be deliberate: a naive
  "retry on OperationalError" is exactly the hazard described above.

## [0.23.0] - 2026-09-27

### Added -- MySQL/MariaDB adapter, Phase 4 (async support) -- closes the MySQL effort

- `AsyncMySQLBackend` (`zerobucket.adapters.mysql_async`). Scope
  matches `AsyncPostgresBackend`/`AsyncSQLiteBackend` exactly, not by
  accident: core CRUD + streaming, classic mode only -- no
  `dedup=True`, no `tier_to_object_storage()` as a caller-facing
  operation, no `connection=`, no `on_operation`/retry-backoff.
  Consistency across all three async adapters was judged more valuable
  than matching sync MySQL's fuller (Phase 1-3) feature set.
- **Driver choice, stated directly: `aiomysql`, not `asyncmy`.**
  asyncmy is faster (Cython-accelerated) but ships as a compiled
  extension -- that would break this project's consistent
  "no-compiled-dependency" choice for every optional extra so far
  (PyMySQL itself was chosen over mysqlclient for exactly this
  reason). aiomysql is pure Python, built directly on PyMySQL's own
  protocol implementation -- confirmed via `pip show aiomysql`: its
  only dependency is PyMySQL, already required by the sync adapter, so
  zero new transitive dependencies. Installed via the new
  `zerobucket[mysql-async]` optional extra, never required by the sync
  `MySQLBackend`.
- **A real, verified version-compatibility bug, hit twice while
  building this, not assumed safe from aiomysql's description**:
  aiomysql 0.3.2 (effectively unmaintained since 2023) imports
  `escape_dict`/`escape_bytes_prefixed` directly from
  `pymysql.converters` -- internal names PyMySQL has been actively
  removing. PyMySQL 1.2.1 removed `escape_dict` outright (aiomysql
  fails immediately with `ImportError` on `import aiomysql`); PyMySQL
  1.2.2+ replaced it with a loud poison-pill string, `escape_dict =
escape_bytes_prefixed = "DO NOT IMPORT THIS!!!"` (aiomysql then fails
  later, on the first `bytes`-binding query, with `TypeError: 'str'
object is not callable`). Both failure modes were hit directly: the
  first real test run against PyMySQL 1.2.3 hit the `TypeError`;
  tightening the pin to the seemingly-obvious `<1.2.2` boundary then
  resolved to 1.2.1 in a fresh install and hit the _different_
  `ImportError` instead. Root-caused by inspecting
  `pymysql.converters` directly across PyMySQL 1.1.1 through 1.2.3 to
  find exactly where each name disappeared, not guessed at from either
  error message alone. Fix: `zerobucket[mysql-async]` pins
  `PyMySQL<1.2.0` explicitly (aiomysql itself declares no useful upper
  bound) -- `pip install "zerobucket[mysql,mysql-async]"` together
  resolves to a PyMySQL version satisfying both `>=1.1` and `<1.2.0`, a
  real, stable, previous minor release.
- **A second real bug, unrelated to the above**: aiomysql's
  `connect()` takes `db=`, not `database=` -- a genuine difference
  from both PyMySQL's own `connect()` (which accepts `database=` as an
  alias) and from this adapter's connection kwargs, reused as-is from
  sync `MySQLBackend`'s URL parser. Caught immediately by actually
  running it, not assumed compatible just because aiomysql wraps
  PyMySQL's wire protocol; fixed with a one-key remap in `_connect()`.
- **A real, inherited, documented limitation, not new to this
  adapter**: `get()`/`get_many()` reuse sync `MySQLBackend`'s
  tiering-aware `_SELECT_FULL` query, the same thing
  `AsyncPostgresBackend` does for Postgres's equivalent. Fetching a
  row that was tiered via the SYNC client through this async adapter
  will fail with an unhelpful `bytes(None)`-shaped error rather than a
  clean message -- this adapter has no `ObjectStorage` to resolve
  tiered bytes with. Deliberately not special-cased away in this pass
  (would make MySQL's async adapter diverge from the other two for no
  caller-visible benefit); `get_stream()` DOES check explicitly and
  raises a clear, specific `StorageError` for this case, since its
  metadata lookup already reads `storage_backend` for the not-found
  check anyway.
- `_ensure_ready()` applies BOTH the base schema and the tiering
  migration (same two steps sync `MySQLBackend.__init__` runs), so a
  table this adapter creates/migrates is immediately
  schema-compatible with the sync backend on the same database --
  verified directly with a dedicated test, not assumed from the code
  reusing the same migration logic.
- 20 new tests, all against a real MariaDB 10.11 instance -- full
  round-trip and batch-operation coverage matching the SQLite/Postgres
  async suites' own scope, the concurrent-delete-mid-stream behavior
  (matches `AsyncPostgresBackend`, not sync SQLite's WAL-survives-it
  exception), lazy migrate-once-under-concurrency (20 concurrent first
  calls), the sync/async schema-compatibility guarantee above, and the
  tiered-row error-clarity guarantee for `get_stream()`.
- Verified from **two separate, genuinely fresh venv installs of the
  actual built wheel**: one with only `[mysql]` confirming
  `AsyncMySQLBackend` is importable but `aiomysql` stays completely
  absent (and the constructor raises a clear `StorageError`, not an
  `ImportError`, if used without it), one with `[mysql,mysql-async]`
  confirming PyMySQL resolves to the pinned-compatible 1.1.3 and a
  full `put -> get -> stream -> delete` round trip works for real
  against real MariaDB. Full existing suite re-verified alongside
  this: 143 passed (74 MySQL sync+async + all SQLite sync/async +
  CLI), lint clean.
- **This closes the entire MySQL/MariaDB adapter effort** (roadmap
  item #1's second half) -- `MySQLBackend`/`AsyncMySQLBackend` now
  cover core CRUD, streaming, tiering, dedup mode, and async, matching
  `SQLiteBackend`/`AsyncSQLiteBackend`'s own scope. Connection pooling
  for both sync and async MySQL remains explicit follow-up work,
  tracked the same way in both places.

## [0.22.0] - 2026-09-25

### Added -- MySQL/MariaDB adapter, Phase 3 (dedup mode)

- `MySQLBackend(dedup=True)` -- content-addressed storage with
  reference counting, mirroring the Postgres/SQLite adapters' dedup
  schema exactly in shape: a `zerobucket_blobs` table keyed by
  `checksum_sha256` with a `ref_count`, and a `zerobucket_image_refs`
  table mapping ids to blobs. Every existing method
  (`put`/`put_many`/`get`/`get_many`/`get_stream`/`delete`/
  `delete_many`/`exists`/`metadata`) now branches correctly between
  classic and dedup mode. Same `dedup=True` + `object_storage=`
  rejection (raises `ValueError` immediately at construction) as
  Postgres/SQLite -- dedup mode has no tiering path in this adapter at
  all, not even a schema for it.
- **MySQL's UPSERT syntax is genuinely different from Postgres's/
  SQLite's, not just a different way of writing the same thing**:
  `INSERT ... ON DUPLICATE KEY UPDATE ref_count = ref_count + 1`
  instead of `ON CONFLICT ... DO UPDATE`. Verified this gives the
  identical atomicity guarantee, not just assumed from the syntax: 20
  concurrent threads (each its own connection, its own transaction)
  upserting the SAME checksum produced `ref_count == 20` exactly, not
  less -- InnoDB handling the increment at the row level, not this
  code's own logic. See the dedicated concurrency test.
- No `RETURNING` (see Phase 1/2 entries for the general reasoning)
  means the ref-count decrement on delete can't be one atomic
  statement here the way Postgres's `UPDATE ... RETURNING ref_count`
  is: `delete()`/`delete_many()` instead `SELECT ref_count ... FOR
UPDATE`, compute the new value in Python, then `UPDATE` -- all
  inside the row lock, closing the same race a RETURNING-based atomic
  decrement would close. `delete_many()`'s batch case aggregates how
  many refs each distinct checksum lost (via `collections.Counter`,
  same approach the SQLite adapter uses) and applies each checksum's
  decrement exactly once, not once per ref -- covered by a test with
  30 refs all sharing one blob deleted in a single call.
- **A real bug caught by actually running the migration, not assumed
  safe from the SQL being valid**: the dedup schema's two `CREATE
TABLE` statements were originally one string, same shape as every
  other adapter's schema constant -- but PyMySQL's `cursor.execute()`
  only accepts ONE statement per call by default (no
  `CLIENT.MULTI_STATEMENTS` flag set on the connection). The first
  attempt at `test_dedup_schema_created` failed immediately with a SQL
  syntax error pointing at the SECOND `CREATE TABLE`, not a passing
  test giving false confidence. Fixed by splitting into two separate
  constants (`_DEDUP_SCHEMA_BLOBS`, `_DEDUP_SCHEMA_REFS`) and two
  `execute()` calls.
- 19 new tests (54 total for the MySQL adapter now), all against a
  real MariaDB 10.11 instance -- shared-blob round-trip correctness,
  the within-one-batch ref-count accumulation claim verified directly
  (3 identical `put_many()` items -> `ref_count == 3`, checked against
  the DB, not just that the calls succeeded), correct decrement math
  when `delete_many()` removes some-but-not-all refs to a shared blob,
  blob cleanup happening exactly at `ref_count == 0` (confirmed both
  that it happens and that a still-referenced blob survives), two
  independent ids sharing one blob each streaming their own correct,
  full content, `before_get` hook compatibility, a dedup-specific
  `tier_to_object_storage()` rejection message, and the concurrency
  test above.
- Verified from a **genuinely fresh venv install of the actual built
  wheel** (`zerobucket[mysql]`): a full
  put -> put (identical content, shares the blob) -> get (both) ->
  stream -> delete one ref (other survives) -> delete the other
  (blob now gone) path, against real MariaDB. Full existing suite
  re-verified alongside this: 123 passed (54 MySQL + all SQLite
  sync/async + CLI), lint clean.

## [0.21.1] - 2026-09-24

### Fixed -- Python 3.10 compatibility bug breaking CI (and any real 3.10 install)

- `from datetime import UTC` was used in three files -- `SQLiteBackend`,
  `AsyncSQLiteBackend`, and `MySQLBackend`'s `_now()` helpers. `UTC` as
  a top-level `datetime` module attribute was added in **Python
  3.11** -- this package declares `requires-python = ">=3.10"` and
  CI's matrix tests 3.10/3.11/3.12, so importing any of these three
  adapters on a real Python 3.10 install raised `ImportError: cannot
import name 'UTC' from 'datetime'` immediately at import time, before
  a single test could even be collected.
- **This bug is OLDER than this round's MySQL work**, stated directly
  rather than glossed over: `SQLiteBackend` has had it since v0.16.0,
  `AsyncSQLiteBackend` since v0.19.0. `MySQLBackend` (v0.20.0) just
  repeated the same mistake a third time rather than introducing a new
  one. Root-caused by reading the actual CI failure (`test (3.10)`
  failed and cancelled the 3.11/3.12 jobs via fail-fast, while 3.11
  and 3.12 themselves showed no error of their own -- consistent with
  a 3.10-only import failure, not a real test failure) and confirming
  directly against Python's own changelog/reference which version
  added `datetime.UTC`, rather than guessing from the symptom alone.
- Fix: `from datetime import UTC, datetime` -> `from datetime import
datetime, timezone`, and `datetime.now(UTC)` -> `datetime.now(timezone.utc)`
  in all three files. `timezone.utc` has been available since Python
  3.2 -- identical value, just the older, universally-compatible
  spelling. Searched the entire `src/` tree (both packages) afterward
  to confirm no other occurrence of `datetime.UTC` or Python
  3.11+-only constructs (`typing.Self`, `except*`, `tomllib`) remained
  anywhere.
- Could not run the actual Python 3.10 interpreter in this sandbox to
  confirm directly (Ubuntu 24.04's default archives no longer ship a
  `python3.10` package, and this sandbox's network allowlist doesn't
  include a source with one) -- stated plainly rather than silently
  assumed fixed. Confidence here rests on `timezone.utc` being
  unambiguous, longstanding stdlib API (Python 3.2+, well before this
  project's 3.10 floor) rather than on having reproduced the failure
  locally; the real confirmation is the next CI run actually going
  green on all three matrix versions.
- No functional/behavioral change -- `datetime.now(timezone.utc)` and
  `datetime.now(UTC)` produce identical `datetime` objects; this is a
  compatibility-only fix. Full suite re-verified: 104 passed (35 MySQL
  - all SQLite sync/async + CLI), lint clean.

## [0.21.0] - 2026-09-23

### Added -- MySQL/MariaDB adapter, Phase 2 (streaming reads + object-storage tiering)

- `MySQLBackend.get_stream()` -- ranged `SUBSTRING(data FROM ... FOR
...)` queries, the same SQL-standard form Postgres's `substring()`
  -based streaming uses, confirmed to behave identically on
  MySQL/MariaDB (1-indexed, clamps at the value's end) rather than
  assumed just because the syntax is spelled the same. For a TIERED
  row, delegates to `ObjectStorage.download_stream()` instead -- real
  S3 byte-Range requests.
- `MySQLBackend.tier_to_object_storage()` and `object_storage=` on the
  constructor. Same safety guarantee as every other adapter: the
  object-storage upload happens INSIDE the same transaction as the row
  lock/update, so a failed upload rolls back the whole transaction and
  leaves the row completely untouched -- verified with a test that
  injects a failing upload and confirms the row is byte-for-byte
  unchanged afterward, not just that an exception fired.
- **A genuine, verified improvement over SQLite's equivalent**: MySQL/
  MariaDB's InnoDB storage engine has real per-row locking via `SELECT
... FOR UPDATE` -- unlike SQLite (no row-level locking at all,
  falls back to locking the WHOLE database file via `BEGIN IMMEDIATE`
  for the same safety guarantee), tiering one image on this backend
  never blocks writes to any other row, matching Postgres exactly.
  Confirmed with a dedicated, deterministic test (short
  `innodb_lock_wait_timeout` + a deliberately slowed-down upload): a
  concurrent write to a DIFFERENT row succeeds immediately while
  tiering is in flight, while a concurrent write to the SAME row
  blocks and times out. First attempt at this test used a lock timeout
  longer than the simulated upload delay and silently passed for the
  wrong reason (the second write just waited then succeeded, never
  hit the timeout) -- caught by an isolated debug script showing the
  real wait time, not assumed correct from the first green run;
  widened the gap between the two durations to fix it for real.
- Additive, idempotent migration (`_migrate_tiering()`) adds
  `storage_backend`/`object_storage_bucket`/`object_storage_key` to an
  existing Phase 1 table and a CHECK constraint enforcing "exactly one
  of MySQL-resident or tiered, never both, never neither" -- checked
  via `information_schema` directly rather than relying on `ADD COLUMN
IF NOT EXISTS`, since this project would rather not depend on a
  specific minimum MySQL/MariaDB version being confirmed correct for
  every reader's deployment. Existing rows are untouched (satisfy the
  constraint via the column default). Stated directly: the CHECK
  constraint itself requires MySQL 8.0.16+/MariaDB 10.2.1+ to be
  enforced (both silently ignore it before those versions) -- a
  minimum-version requirement for tiering specifically, not silently
  assumed to work everywhere.
- `delete()`/`delete_many()` now also clean up the tiered object (if
  any) after the MySQL row is gone -- same deliberate ordering as
  every other adapter (row-gone-first, S3-cleanup-best-effort-after):
  a failed S3 delete leaves a harmless orphan, not a data-integrity
  problem.
- 12 new tests (35 total for the MySQL adapter now), all against a
  real MariaDB 10.11 instance plus moto's in-process S3 emulator --
  streaming round-trip correctness, small-chunk exactness, a
  concurrent-delete-mid-stream test confirming this backend raises
  (matching Postgres, NOT sync SQLite's WAL-survives-it behavior --
  each chunk is its own round trip with no held snapshot), tiering
  idempotency, not-found, the row-lock isolation test above, and the
  failed-upload-leaves-row-untouched safety guarantee.
- Verified from a **genuinely fresh venv install of the actual built
  wheel** (`zerobucket[mysql,s3]`): the full
  put -> stream -> tier -> get (now transparently from S3) ->
  stream (now transparently from S3) -> delete (cleans up both sides)
  path, against real MariaDB and mocked S3, not just against the
  source tree. Full existing suite re-verified alongside this: 104
  passed (35 MySQL + all SQLite sync/async + CLI), lint clean.

## [0.20.0] - 2026-09-23

### Added -- MySQL/MariaDB adapter, Phase 1 of a multi-phase build (see roadmap item #1)

- `MySQLBackend` (`zerobucket.adapters.mysql`), the first of the two
  remaining databases from the original roadmap. This phase ships
  **classic-mode core CRUD only**: `put`, `put_many`, `get`,
  `get_many`, `get_metadata`, `delete`, `delete_many`, `exists`. NOT
  yet implemented, tracked as explicit follow-up phases rather than a
  silent gap: `get_stream()` (raises `NotImplementedError` with a
  clear message), object-storage tiering, dedup mode, async support,
  and connection pooling. Same phased approach that shipped the SQLite
  adapter (v0.16.0 -> v0.19.0).
- Uses **PyMySQL** (pure-Python, no compiled extension), installed via
  the new `zerobucket[mysql]` optional extra -- confirmed via two
  separate fresh-venv installs from the actual built wheel that plain
  `import zerobucket` works with PyMySQL completely absent (and raises
  a clear `StorageError`, not an `ImportError`, if you try to construct
  a `MySQLBackend` without it), and that the full put/get/delete round
  trip works for real against a real MariaDB instance once
  `zerobucket[mysql]` is installed.
- Three genuine, verified MySQL/MariaDB-specific design divergences
  from the Postgres and SQLite adapters, documented directly in the
  module rather than left to be discovered:
  - **No `RETURNING`.** MariaDB 10.5+ has it, but real MySQL 8.0 does
    not, on any statement -- confirmed against MySQL's own reference
    docs rather than assumed from the MariaDB instance this was tested
    against. `put()`/`put_many()` don't need it (the id is generated
    in Python before the `INSERT`, same as SQLite). `delete_many()`
    instead uses `SELECT ... FOR UPDATE` immediately before the
    `DELETE`, inside one transaction -- the row lock closes the same
    concurrent-delete race a `RETURNING`-based statement would close,
    just as two statements instead of one. Covered by a dedicated test
    that mixes real and fake ids and confirms only the real ones come
    back as deleted.
  - **Indexes are declared inline inside `CREATE TABLE IF NOT EXISTS`**
    (`INDEX name (col)`), not via a separate `CREATE INDEX IF NOT
EXISTS` the way the Postgres/SQLite adapters both do it. Real MySQL
    8.0 does not support `IF NOT EXISTS` on `CREATE INDEX` at all
    (MariaDB does, since 10.1.4) -- inline index declarations sidestep
    the incompatibility entirely since both engines support the whole
    idempotent `CREATE TABLE IF NOT EXISTS` uniformly.
  - **No connection pool in this phase**, unlike Postgres. Unlike
    SQLite (a local file, where "no pool" is a deliberate, permanent
    design choice), MySQL is a genuinely networked database where
    connection setup has a real cost -- this is stated as a Phase 1
    scope decision to keep, not a judgment that it's the right
    long-term design. `pool_min_size`/`pool_max_size`/`pool_timeout`
    (matching `PostgresBackend`'s own knobs) are explicit follow-up
    work.
- 23 new tests, all against a **real MariaDB 10.11 instance** (this
  project's sandbox) -- round-trip correctness, a large (>100KB, random
  -noise-pixel so PNG compression can't defeat the point) blob, batch
  put/get/delete including the dynamically-sized `IN (%s, %s, ...)`
  placeholder list at 25 ids, `auto_migrate=False`, migration
  idempotency, `connection=` participation in a caller-managed
  transaction, and `get_stream()` raising `NotImplementedError`
  cleanly rather than failing some other way.
- Full existing suite re-verified alongside this: 92 passed (23 new
  MySQL + all SQLite sync/async + CLI), Postgres-dependent tests
  cleanly skipped in this sandbox pass (no reachable Postgres instance
  this round -- the same "environment reset between rounds" situation
  as earlier in this project's history, not a MySQL-adapter-caused
  regression; nothing in `base.py`/`client.py`/the Postgres adapter
  itself was touched this round). Lint clean. `mypy` shows the same
  pre-existing "missing stubs for an optional third-party dependency"
  category already present for `boto3` -- now also for `pymysql`, not
  a new class of issue.

## [0.19.0] - 2026-09-17

### Fixed -- before this reached anyone, caught on TWO real Windows test runs, not one

- Both `SQLiteBackend` and `AsyncSQLiteBackend` now set an explicit
  SQLite busy timeout (10s, at two layers: `timeout=` on connect plus
  an explicit `PRAGMA busy_timeout`) on every connection they open, AND
  set WAL mode (`PRAGMA journal_mode=WAL`) exactly ONCE per backend
  instance rather than on every connection.
- **This took two attempts to actually fix, not one -- both attempts
  driven by real Windows test runs, not assumed correct from reasoning
  alone.** `test_concurrent_first_calls_only_migrate_once` (20
  concurrent connections against a fresh SQLite file) failed on
  Windows with `sqlite3.OperationalError: database is locked`. Neither
  failure reproduced in this project's own Linux-based development
  sandbox -- exactly why testing on the platform it'll actually run on
  matters, the same lesson as v0.13.0's Windows event-loop issue.
  - **First attempt**: added the busy-timeout settings above. This was
    a real, worthwhile fix on its own (Python's `sqlite3` already
    defaults `timeout=` to 5.0s, but that was an implicit, unexamined
    default rather than an explicit, generous, documented one) -- but
    it was NOT sufficient. A second Windows run showed the identical
    failure, and the overall suite ran noticeably slower (114s -> 169s)
    -- the tell that connections were now waiting out most of the
    timeout and still failing, not failing instantly, which pointed at
    a deeper problem the timeout alone couldn't paper over.
  - **Second, actual fix**: the traceback showed the failure happening
    specifically on `PRAGMA journal_mode=WAL` -- a pragma that was
    being re-issued on EVERY connection, when WAL mode is actually a
    durable, file-level setting that only needs to be set once, ever.
    20 connections all racing to perform that conversion simultaneously
    against a brand-new file is a far worse contention pattern than
    ordinary reads/writes, and no amount of busy-timeout patience
    reliably resolves a race in the conversion itself. Moved WAL-mode
    setup to run exactly once per backend instance (inside the same
    lock-guarded readiness/migration step that already existed for
    async, and behind a one-time flag for sync), and removed it
    entirely from the per-operation `_connect()` path in both adapters
    and from `tier_to_object_storage()`'s standalone connection.
- Verified in this sandbox: full suite green, 10 repeated runs of the
  previously-flaky test, and a harsher synthetic stress test (50
  concurrent connections x 10 cycles = 500 total) against a fresh file
  each time, all clean -- plus a direct check that `tier_to_object_storage()`
  still sets WAL mode correctly even when it's the very first operation
  ever performed on an instance (`auto_migrate=False`). None of this
  proves the Windows fix works -- only a third Windows run does -- but
  it does confirm the fix introduces no regressions and the "set once"
  logic itself is correct.

### Added -- closes the last SQLite gap: async support

- `AsyncSQLiteBackend` (`adapters/sqlite_async.py`), built on
  `aiosqlite`. SQLite now has both a sync and an async backend, same as
  Postgres.
- `aiosqlite` added as a new optional extra (`pip install
zerobucket[sqlite-async]`), NOT a hard dependency -- the import is
  deferred into `AsyncSQLiteBackend.__init__` the same way boto3's is
  deferred in `ObjectStorage.__init__`. Verified directly: plain
  `import zerobucket` (and the export of `AsyncSQLiteBackend` itself)
  works with `aiosqlite` completely absent; only actually
  _constructing_ an `AsyncSQLiteBackend` requires it, and does so with
  a clear `ImportError` (install instructions included) rather than a
  raw traceback.

### Scope: matches AsyncPostgresBackend's scope exactly, not by accident

Core CRUD + streaming, classic mode only -- no `dedup=True`, no
`tier_to_object_storage()`, no `on_operation`/retry machinery. This was
a deliberate choice to keep the two async adapters consistent with each
other, rather than let SQLite's async support drift wider than
Postgres's (which was itself deliberately scoped narrower than sync
SQLite/Postgres back in v0.13.0).

### A real, verified driver constraint that shaped this file's design

`aiosqlite.Connection` does not expose `blobopen()` at all -- confirmed
by inspecting its actual method list directly, not assumed absent
because it seemed plausible. Sync `SQLiteBackend.get_stream()` is built
entirely on `blobopen()`'s incremental-BLOB-I/O API; that approach was
simply unavailable here. `AsyncSQLiteBackend.get_stream()` instead uses
SQLite's `substr()` function in repeated ranged queries -- the same
strategy `AsyncPostgresBackend.get_stream()` already uses via
Postgres's `substring()` -- verified to behave correctly (1-indexed,
clamps at the value's actual end) before relying on it.

### A real, verified consequence of that constraint: three backends, two different behaviors for one scenario

This is the one worth understanding before assuming SQLite's two
backends behave identically to each other: sync `SQLiteBackend.get_stream()`
holds one connection/blob handle open for the whole stream and, thanks
to WAL-mode snapshot isolation, SURVIVES a concurrent delete mid-stream
(see v0.17.0's entry). `AsyncSQLiteBackend.get_stream()` issues a
SEPARATE query per chunk instead (no `blobopen()` to hold a snapshot
open with), so a concurrent delete mid-stream IS observed and DOES
raise `StorageError` -- matching `AsyncPostgresBackend`'s behavior, not
sync `SQLiteBackend`'s. Confirmed directly with a dedicated test for
each backend rather than assumed consistent just because both happen to
be "SQLite."

### A real bug caught by actually running it, not assumed away

`put_many()`'s per-row `INSERT ... RETURNING` statements need their
result explicitly drained (`await cur.fetchone()`) before the
transaction can commit under `aiosqlite` -- omitting that raised
`cannot commit transaction - SQL statements in progress`. The SYNC
`sqlite3` driver does not enforce this the same way (the sync adapter's
own `put_many()` never fetches the RETURNING result and works fine) --
a genuine, verified difference in driver behavior, not a copy-paste
mistake carried over from the sync version. Found immediately by
running a real smoke test against a real file before writing any formal
tests, exactly the failure mode this project's "prove it by hand first"
habit exists to catch.

### Files delivered

- New: `adapters/sqlite_async.py`, `tests/test_sqlite_async_adapter.py`
  (16 new tests)
- Changed: `__init__.py` (export `AsyncSQLiteBackend`),
  `pyproject.toml` (version, new `sqlite-async` optional extra,
  `aiosqlite` added to dev dependencies)

299/299 tests pass (16 new), lint clean, mypy shows only the same
pre-existing categories of findings every other adapter file in this
project already carries (confirmed directly against `sqlite.py` itself
for comparison, not assumed). Manually smoke-tested against a real
SQLite file before writing the formal suite -- full CRUD, streaming,
batch operations, the concurrent-delete-mid-stream behavior difference,
and concurrent first-call migration safety, the same "prove it by hand,
then encode the proof as a test" approach used throughout this project.

With this release, `SQLiteBackend`/`AsyncSQLiteBackend` are at real
feature parity with `PostgresBackend`/`AsyncPostgresBackend` (same
scope boundaries on both sides -- async is narrower than sync for both
databases, by the same deliberate design choice each time). MySQL
remains entirely unbuilt.

## [0.18.0] - 2026-09-17

### Added -- SQLite dedup mode, closing the last SQLite gap besides async support

- `SQLiteBackend(dedup=True)` -- content-addressed storage with
  reference counting, mirroring `PostgresBackend`'s dedup schema and
  behavior exactly in shape: separate `zerobucket_blobs`/
  `zerobucket_image_refs` tables, a checksum-keyed blob shared by many
  ids, `ref_count` incremented on each new reference and decremented on
  delete, the blob itself removed once `ref_count` hits zero.
- Every existing SQLite operation (`put`, `put_many`, `get`, `get_many`,
  `get_metadata`, `get_stream`, `delete`, `delete_many`, `exists`) now
  branches correctly between classic and dedup mode -- not a separate
  parallel implementation bolted on, the same methods handle both.
- Same restriction as `PostgresBackend`: `dedup=True` combined with
  `object_storage=` raises `ValueError` immediately at construction.
  Combining content-addressed storage (one blob, many ids) with tiering
  (a specific blob's bytes living in one place or the other) remains
  out of scope for both adapters, not just Postgres.

### What's still explicitly not done for SQLite

Async support (`aiosqlite`) and the `on_operation`/retry-backoff
machinery `PostgresBackend` has. Tracked in the module's own docstring.
MySQL: still nothing built.

### Verified guarantees, not just implemented -- confirmed with real assertions, not only "it runs without error"

- **Within-one-batch ref-count accumulation.** Three identical images in
  one `put_many()` call produce `ref_count == 3` on the shared blob, not
  `1` -- checked directly against the database, the same specific claim
  the Postgres adapter's own dedup implementation verified empirically
  for its `executemany()`-based version.
- **Correct decrement for `delete_many()` across ids sharing one
  checksum.** Deleting 2 of 3 refs to the same blob in a single
  `delete_many()` call leaves `ref_count == 1`, not silently wrong from
  only decrementing once per distinct checksum in the batch.
- **Blob cleanup exactly at zero, not before or after.** Confirmed the
  underlying blob row is actually gone from `zerobucket_blobs` after
  the last referencing id is deleted, and confirmed a shared blob
  survives when only one of its two referencing ids is deleted.
- **Streaming a dedup'd blob through two different ids sharing it both
  deliver correct, independent, full content** -- not just that dedup
  streaming works once.

### Files delivered

- Changed: `adapters/sqlite.py` (dedup schema, all dedup query
  constants, `dedup=True` constructor param plus the
  `dedup`+`object_storage` construction guard, every CRUD/streaming
  method updated to branch on `self._dedup`), `tests/test_sqlite_adapter.py`
  (15 new dedup tests), `pyproject.toml` (version only)

283/283 tests pass (15 new), lint clean. Manually smoke-tested against
a real SQLite file before writing the formal suite (put/get/metadata/
exists/stream, partial-ref deletion, batch operations, blob cleanup at
zero) -- same "prove it works by hand first, then encode that proof as
a test" approach used throughout this project.

## [0.17.0] - 2026-09-17

### Added -- PHASE 2 OF 4, STILL NOT A COMPLETE FEATURE

- `SQLiteBackend.get_stream()` -- built on `sqlite3.Connection.blobopen()`
  (Python >= 3.11), a genuine incremental-BLOB-I/O API. Arguably a more
  natural fit for streaming than the Postgres adapter's own
  `substring()`-based approach, not a lesser one.
- `SQLiteBackend.tier_to_object_storage()` -- same return-value contract
  as the Postgres adapter (None = not found, False = already tiered,
  True = tiered just now), same "upload fails -> row completely
  untouched" safety guarantee, achieved with a different locking
  primitive (see below). `get()`/`get_many()`/`delete()`/`delete_many()`
  updated to handle tiered rows transparently, matching Postgres parity.
- `SQLiteBackend.__init__` now accepts `object_storage=`, same as
  `PostgresBackend`.

### Still explicitly NOT done -- dedup mode, async (aiosqlite), and all of MySQL

Tracked in the module's own docstring, not just here.

### The one real, honestly-documented cost of matching Postgres's tiering safety guarantee on SQLite

SQLite has no per-row locking at all -- it's fundamentally a single-
writer database. `tier_to_object_storage()` uses `BEGIN IMMEDIATE`
instead of `SELECT ... FOR UPDATE`, which preserves the actual safety
property (a failed upload leaves the row completely untouched, no
window where bytes exist in neither location) -- but `BEGIN IMMEDIATE`
locks the ENTIRE database file for writes, not just the one row being
tiered, for the full duration of the upload. On Postgres, tiering one
image doesn't block writes to any other row. On SQLite, it blocks
writes to every other row too (reads are unaffected -- WAL mode allows
concurrent readers alongside a writer). Stated plainly in the code and
here, not glossed over as equivalent to Postgres's behavior, because it
isn't. Verified with a dedicated test using a deterministic technique
(a second connection with a short `busy_timeout` that must fail with
`sqlite3.OperationalError: database is locked` while tiering is in
progress) rather than a fragile timing measurement -- the first version
of this test used timing deltas and gave a false negative; rewritten
after confirming the real locking behavior in isolation first, outside
any project code, before trusting the more complex test built on top of
it.

### A second real, verified-not-assumed behavioral difference from Postgres

Concurrent deletion mid-stream behaves differently between the two
backends, and this was actually discovered by a test failing, not
predicted in advance. On Postgres, each `get_stream()` chunk is a
separate round trip; a row deleted by another connection mid-stream
causes the next chunk fetch to see nothing and raise `StorageError`.
On SQLite, this backend holds ONE connection open for the whole stream,
and `blobopen()`'s underlying read transaction gives it a consistent
snapshot (in WAL mode) of the row as it was when streaming began -- a
concurrent `DELETE` from another connection does NOT interrupt an
in-progress SQLite stream; it completes successfully with the full,
correct original bytes. Confirmed in a minimal isolated script first
(bare `blobopen()`, no project code) before updating the real test and
the method's docstring to describe the verified behavior instead of an
assumed one carried over from the Postgres implementation.

### Files delivered

- Changed: `adapters/sqlite.py` (`get_stream`, `tier_to_object_storage`,
  `object_storage=` constructor param, `get`/`get_many`/`delete`/
  `delete_many` updated for tiered rows), `tests/test_sqlite_adapter.py`
  (12 new tests, including two that were rewritten after their first
  version caught real, verified-not-assumed behavioral differences
  rather than confirming an assumption), `pyproject.toml` (version only)

268/268 tests pass (34 total for the SQLite adapter across both
phases), lint clean. Both real infrastructure pieces exercised for
real: a real SQLite file on disk throughout, and a real boto3 client
against `moto`'s S3 emulator for every tiering test (same approach used
for the Postgres adapter's own v0.14.0 tiering tests).

## [0.16.0] - 2026-09-17

### Added -- PHASE 1 OF 4, NOT A COMPLETE FEATURE YET

- `SQLiteBackend` (`adapters/sqlite.py`), the first of the roadmap's
  last remaining item ("SQLite and MySQL adapters"). Implements
  classic-mode core CRUD only: `put`, `put_many`, `get`, `get_many`,
  `get_metadata`, `delete`, `delete_many`, `exists`, `close`. Use it via
  the existing `backend=` constructor override:
  `ZeroBucket(backend=SQLiteBackend("path/to.db"))` -- no dedicated
  `sqlite://` connection-string auto-detection in `client.py` yet.
- Confirms the `StorageBackend` abstraction genuinely is backend-
  agnostic, not just in theory: image validation, checksumming, and the
  `before_get`/`before_put` access-control hooks all work identically
  against `SQLiteBackend` with zero changes to `client.py` -- verified
  directly with dedicated tests, not assumed because it works for
  Postgres.

### Explicitly NOT done yet -- stated in the module's own docstring, not just here

- `get_stream()` raises `NotImplementedError` with a message pointing
  back at this gap -- not silently missing, not a confusing low-level
  error.
- No dedup mode, no `tier_to_object_storage()`, no async support
  (`aiosqlite`) for SQLite yet.
- No MySQL/MariaDB adapter code at all yet (a real MariaDB instance was
  set up and confirmed reachable via `pymysql`/`asyncmy` during this
  round, in preparation -- no adapter built on top of it yet).

### Two real, honestly-documented design differences from the Postgres adapter

- **No connection pool.** Unlike a networked database, opening a SQLite
  connection is cheap (no network round trip, no auth handshake) --
  this backend opens a fresh connection per operation rather than
  maintaining a pool. Stated in the module docstring as a deliberate
  choice specific to SQLite's local-file nature, not a pattern to copy
  into a hypothetical future networked adapter without re-deriving
  whether it still makes sense there.
- **WAL mode enabled on every connection** (`PRAGMA journal_mode=WAL`).
  SQLite's default rollback-journal mode serializes all readers behind
  a writer; WAL mode allows concurrent readers alongside a single
  writer -- relevant even for a single local file used by more than one
  process/thread.

### A real bug caught by actually running it, not assumed away

- SQLite's `sqlite3.Connection.execute()` rejects multi-statement SQL
  scripts outright (`sqlite3.ProgrammingError: You can only execute one
statement at a time`) -- unlike psycopg, which runs the Postgres
  adapter's multi-statement schema string without complaint. Fixed by
  using `executescript()` for schema migration specifically. Found
  immediately by running the adapter against a real `.db` file before
  writing any tests, not discovered later.

### Files delivered

- New: `adapters/sqlite.py`, `tests/test_sqlite_adapter.py` (22 new
  tests, run against a real SQLite file on disk via `tempfile`, not an
  in-memory mock)
- Changed: `__init__.py` (export `SQLiteBackend`), `pyproject.toml`
  (version only)

256/256 tests pass (22 new), lint clean. No fresh-venv install
verification for this specific phase yet (SQLite ships in Python's
standard library, so there's no new dependency to verify pulls in
correctly the way boto3/Django did for prior features) -- full
build/install verification will happen once this feature is complete
enough to be a rounded release, not mid-phase.

## [django-zerobucket 0.1.0] - 2026-09-04

### Added

- `django-zerobucket`, a new, SEPARATE package (not a module inside the
  core `zerobucket` package -- see "Packaging" below for why) providing
  a Django `Storage` backend adapter: `ZeroBucketStorage`, plugging
  ZeroBucket into Django's existing `FileField`/`ImageField` via the
  `STORAGES` setting. No new model field type to learn -- works with
  existing forms, admin, and migrations the same way `django-storages`'
  S3/GCS backends do for their targets.
- `ServeImageView`, a built-in class-based view streaming stored images
  back over HTTP via ZeroBucket's own `get_stream()` -- what
  `ZeroBucketStorage.url()` reverses to by default. Override-able (see
  below) for anyone who wants images served some other way.
- Three management commands (`zerobucket_info`, `zerobucket_verify`,
  `zerobucket_tier`) -- thin wrappers around the core package's already-
  tested `cmd_info`/`cmd_verify`/`cmd_tier` CLI functions, not
  reimplementations, reading `ZEROBUCKET_DATABASE_URL` from Django
  settings instead of requiring `--database-url` by hand.

### Scope decisions -- decided deliberately for this first pass, not defaulted into

Three real architectural forks were raised as explicit options before
any code was written (how Django should use ZeroBucket at all, how
served images reach HTTP, and how this should be packaged), with the
final call on each delegated back and made explicitly rather than left
implicit:

- **Storage API adapter, not a custom model field.** Judged the higher-
  leverage, more idiomatic choice for Django -- it composes with
  existing `FileField`/`ImageField`, forms, and admin, rather than every
  adopting project having to learn a new field type. A custom field
  remains a possible future addition, not ruled out, just not built.
- **A built-in serving view, override-able.** `Storage.url()` needs a
  usable default or the "drop-in" pitch of choosing the Storage-adapter
  approach over a custom field falls apart (`{{ instance.photo.url }}`
  wouldn't work out of the box). `ServeImageView` is that default,
  designed to be subclassed/replaced (e.g. pointing at a CDN in front of
  tiered S3 objects, or adding auth) rather than hardcoded as the only
  option.
- **Separate PyPI package**, matching how `django-storages` and similar
  Django integrations are conventionally distributed -- NOT bundled
  into the core `zerobucket` package. This keeps Django (a genuinely
  optional, heavy dependency most `zerobucket` users don't have) out of
  the core library's dependency footprint entirely, the same "keep the
  core small" philosophy already behind boto3 being an optional extra
  rather than a hard dependency.

### The one deliberate, honestly-documented difference from typical Django Storage backends

**The `name` a `FileField`/`ImageField` stores is the ZeroBucket image
id (a UUID), not a filesystem-style path.** Every other Django Storage
backend builds a path from `upload_to=` plus the uploaded filename;
ZeroBucket is id-addressed, not path-addressed, so `upload_to=` is
required by Django's field API but effectively ignored here. This is
invisible for normal usage (`.url`, `.read()`, `.open()`, template
`{{ }}` access all work identically) -- it only matters for code that
inspects the raw `name` string expecting something path-shaped. The
original upload filename is NOT lost, though: it's preserved in
ZeroBucket's own metadata (`filename=` passed through to `put()`) and
retrievable via the core client's `metadata()`, even though Django's
own `name` field won't show it. Confirmed with a dedicated test, not
just asserted in the docstring.

A second, smaller deliberate override: `get_available_name()` skips
Django's default collision-avoidance loop (which normally calls
`exists()` repeatedly, appending suffixes until a free name is found)
entirely -- meaningless here, since `_save()` always gets a fresh id
from `put()` regardless of what name was suggested, so the loop would
just be a wasted round trip. Confirmed with a test that it's a genuine
no-op passthrough, not merely documented as one.

### No built-in access control on served images -- stated, not hidden

`ServeImageView` has no authentication/permission checks of its own.
ZeroBucket's core `before_get`/`before_put` hooks exist for exactly
this, but wiring a `context=` through Django's request/auth system into
those hooks is a real design question of its own (whose context -- the
request? the user? something else?) that was judged out of scope for
this first pass rather than answered by guessing. The README documents
the straightforward workaround: wrap the view with Django's own
`login_required` (or similar) the normal way.

### Real infrastructure risk found and fixed during this round, not assumed away

- Partway through, `zerobucket` was discovered installed as a stale,
  non-live copy in site-packages (`hatchling`'s editable-install mode
  had, at some point in this project's session history, materialized as
  a one-time file copy rather than a live-reflecting link) -- meaning
  test runs could silently have been exercising an outdated snapshot of
  the core package rather than its current source. Caught by comparing
  file content and modification timestamps directly between the
  installed copy and the source tree (they matched -- this round's
  testing was NOT actually affected), then fixed by reinstalling and
  confirming, via `zerobucket.__file__`, that the installed package now
  resolves directly to the live source tree. Flagged here as a reminder
  for future rounds, not just fixed silently.

### Testing

Uses `pytest-django` against a REAL PostgreSQL instance, deliberately
in two distinct roles at once (see `tests/django_settings.py`'s module
docstring): Django's own `DATABASES` (its internal tables, plus this
suite's dummy `Product` test model) and `ZEROBUCKET_DATABASE_URL`
(where ZeroBucket actually stores image bytes) -- kept conceptually
separate even though this test setup happens to point both at the same
physical server. Coverage includes the full real-world path, not just
the Storage class in isolation: a genuine Django model with an
`ImageField(storage=ZeroBucketStorage)`, saved and reloaded through the
actual ORM; `ZeroBucketStorage.url()` resolved and then actually
fetched through Django's real HTTP test client and URL resolver;
`zerobucket_tier` exercised via `call_command()` against a real boto3
client (`moto`'s S3 emulator, same approach as the core package's own
v0.14.0/v0.15.0 tiering tests).

### Files delivered

- New package: `packages/django-zerobucket/` -- `src/django_zerobucket/`
  (`storage.py`, `views.py`, `urls.py`, `apps.py`,
  `management/commands/zerobucket_{info,verify,tier}.py`),
  `tests/` (`test_storage.py`, `test_views.py`,
  `test_management_commands.py`, Django settings/urlconf/test-app
  scaffolding), `pyproject.toml`, `README.md`
- Changed (root project): `README.md` (roadmap checkbox, Installation
  section pointer, Project structure diagram)

26/26 tests pass, lint clean. Built, `twine check`ed, and functionally
verified end-to-end from a genuinely fresh venv install of the built
wheel (both `django-zerobucket` and the core `zerobucket` wheel
together) against a real, separately-constructed Django project
directory (not the test suite's own scaffolding) -- confirmed
`save()`/`exists()`/`open()`/`size()`/`url()`/`delete()` and a real
HTTP request through Django's test client all work correctly, and
confirmed boto3 is genuinely absent from a fresh install unless
explicitly requested via `zerobucket[s3]`.

## [0.15.0] - 2026-09-04

### Added

- `zerobucket tier` CLI command -- closes a real gap left by v0.14.0's
  object-storage tiering: `tier_to_object_storage()` had no CLI
  equivalent, even though the sibling `migrate_classic_to_dedup()`
  feature it was explicitly modeled after already had one (`zerobucket
migrate`). Caught while scoping the next round of work, not reported
  by a user -- flagged and fixed before it became one.

### Two forms, one command

- **Single id**: `zerobucket tier IMAGE_ID --bucket my-bucket` -- a thin
  wrapper around exactly what `ZeroBucket.tier_to_object_storage()` does
  from Python, so tiering one image doesn't require writing a script
  just to supply a bucket and credentials.
- **Bulk**: `zerobucket tier --all|--min-size N|--older-than DAYS
[--limit N] [--dry-run] --bucket my-bucket` -- the reference
  implementation of the "backfill script" v0.14.0's docs said callers
  would have to write themselves. This does NOT reverse that release's
  stated scope decision that `put()` never auto-tiers based on size --
  tiering is still only ever triggered explicitly, by something calling
  `tier_to_object_storage()`; this just means the selection-query-plus-
  loop boilerplate doesn't have to be hand-written anymore. Only ever
  selects rows not already tiered -- confirmed with a dedicated test
  that an already-tiered row isn't even a candidate for `--all`, not
  merely re-processed as a no-op.

### Small but deliberate design choices

- `--dry-run` lists exactly what a bulk run would tier without doing
  it -- tiering is consequential (real data movement, real object-
  storage cost, a held Postgres row lock per image for the duration of
  each upload -- see v0.14.0's entry), so previewing a bulk selection
  before committing to it felt worth the small extra surface area.
- Requesting both a single `IMAGE_ID` and a bulk filter (`--all`/
  `--min-size`/`--older-than`) in the same invocation is a usage error
  (exit code 2), not "the id wins" or "the filter wins" silently.
  Same for requesting neither.
- Exits with status 1 if anything failed to tier (not-found ids,
  upload failures), same convention `verify` already uses -- usable in
  a cron job or CI check, not just interactively.
- `tier` is the one CLI command that needs `boto3` (`pip install
zerobucket[s3]`) -- every other command still needs nothing beyond
  the base install, unchanged from before. Running `tier` without
  boto3 installed surfaces `ObjectStorage`'s own clear `ImportError`
  message (with the install instructions in it), not a raw traceback --
  verified with a test that simulates the import failing.

### Files delivered

- Changed: `cli.py` (`cmd_tier`, `_select_tier_candidates`, `tier`
  subparser), `tests/test_cli.py` (11 new tests), `pyproject.toml`
  (version only), both READMEs (CLI section, and the "Object-storage
  tiering" section's wording updated now that a backfill reference
  implementation actually exists)

234/234 tests pass (11 new), lint clean. Verified directly against real
Postgres and a real boto3 client (via `moto`'s S3 emulator, same
approach as v0.14.0) before writing formal tests, then again via the
formal test suite: single-id tiering, idempotent re-tiering, not-found
handling, all three bulk filters (individually confirmed to actually
filter, not just accept the flag), `--limit`, `--dry-run` genuinely not
mutating anything, both usage-error combinations, and the no-boto3
error path.

## [0.14.0] - 2026-09-03

### Added

- Object-storage tiering, the second item on Stage 5's roadmap. New
  `ObjectStorage` class (`object_storage.py`), a new `object_storage=`
  parameter on `ZeroBucket`/`PostgresBackend`, and a new
  `tier_to_object_storage(image_id)` method.

### Scope decisions -- confirmed with the requester before writing code, not assumed

Three real design decisions were raised as explicit options before any
implementation started (trigger mechanism, storage target, read-path
transparency), because guessing wrong on any of them would have meant
redoing real work, not adjusting a detail:

- **Trigger: explicit only**, not automatic size-based tiering at
  `put()` time. New images always land in Postgres, unchanged from
  today; `tier_to_object_storage(image_id)` is the only thing that
  moves bytes out, called deliberately (by you, or a script you write).
  Mirrors the existing `migrate_classic_to_dedup()` pattern. No built-in
  bulk/backfill command yet -- you write that loop yourself over
  whatever selection criteria fit your data.
- **Storage target: S3-compatible only, via `boto3`**, added as an
  OPTIONAL dependency (`pip install zerobucket[s3]`) -- not a generic
  pluggable backend interface, and no local-filesystem tiering. Covers
  AWS S3 plus anything speaking the same API (R2, MinIO, B2,
  DigitalOcean Spaces) through one client. `zerobucket.object_storage`
  defers its `import boto3` to `ObjectStorage.__init__` specifically so
  plain `import zerobucket` never requires boto3 at all -- confirmed
  directly: a fresh venv install without the `[s3]` extra has no boto3
  in `pip freeze`, and `import zerobucket` still succeeds.
- **Read path: fully transparent.** `get()`, `get_many()`,
  `get_stream()`, `stream_to()`, `metadata()`, `exists()` all work
  identically regardless of where a given image's bytes actually live.
  `delete()` additionally cleans up the object-storage copy for tiered
  images.

Not available with `dedup=True` in this first pass -- combining
content-addressed storage (one blob shared by many ids) with tiering
was judged a meaningfully bigger, riskier problem than tiering classic-
mode rows. `ZeroBucket(dedup=True, object_storage=...)` raises
`ValueError` immediately at construction.

### The transactional-safety guarantee, and what it costs

`tier_to_object_storage()` uploads to object storage INSIDE the same
Postgres transaction as the row lock (`SELECT ... FOR UPDATE`) and the
subsequent `UPDATE` that flips `storage_backend`. If the upload fails
for any reason, the exception propagates, the whole transaction rolls
back, and the row is left completely untouched -- still fully in
Postgres, exactly as if tiering had never been attempted. There is no
window where an image's bytes exist in neither location, and no window
where a row claims to be tiered but the upload never completed.
Verified with a dedicated test that injects a failing upload and
confirms the row is byte-for-byte unchanged afterward, not just that an
exception was raised.

The cost, stated directly rather than left implicit: this holds a
Postgres row-level lock for the entire duration of the upload -- a real
network call, potentially slow for a large image. A concurrent
`get()`/`delete()`/`tier_to_object_storage()` call on that SAME
`image_id` blocks until tiering finishes; every other row is completely
unaffected. Accepted as a deliberate simplicity/safety tradeoff for
what's expected to be an infrequent, explicitly-triggered maintenance
operation, not a hot request path.

On retry (no caller-supplied `connection=`, a transient mid-operation
failure): the whole operation, including the object-storage upload,
gets replayed. This is safe specifically because the upload key is
deterministic (`str(image_id)`) and S3's `PutObject` overwrites
silently -- a retried upload to the same key is a harmless no-op, not a
correctness risk.

### Schema change -- additive and idempotent, safe against existing data

```sql
ALTER TABLE zerobucket_images ALTER COLUMN data DROP NOT NULL;
ALTER TABLE zerobucket_images ADD COLUMN IF NOT EXISTS storage_backend TEXT NOT NULL DEFAULT 'postgres';
ALTER TABLE zerobucket_images ADD COLUMN IF NOT EXISTS object_storage_bucket TEXT;
ALTER TABLE zerobucket_images ADD COLUMN IF NOT EXISTS object_storage_key TEXT;
-- plus a CHECK constraint (added only if not already present) enforcing:
-- exactly one of (postgres row with data) or (tiered row with a
-- pointer) is ever true, never both, never neither.
```

Runs automatically via the existing `auto_migrate=True` path, same as
every prior schema change in this project. Every row that existed
before this release already satisfies the new `CHECK` constraint
without being touched, via the `storage_backend` column's default —
verified by running this migration against a database with existing
classic-mode rows already in it, not just against a fresh empty schema.

### A genuine capability upgrade, not just parity

`get_stream()` on a tiered image delegates to `ObjectStorage.
download_stream()`, which uses REAL HTTP byte-Range requests against
S3 -- strictly better than the Postgres-backed path's `substring()`-
based approach (see v0.11.0's entry), which still transfers the full
value every time regardless of chunking. Worth stating plainly: tiered
images get a genuinely different, more capable streaming
implementation, not the same one pointed at a different byte source.

### A real bug caught during development, not assumed away

- The first implementation attempt tried testing `ObjectStorage`
  against a standalone `moto_server` subprocess (a real running
  S3-compatible HTTP server) for the most realistic possible test, the
  same philosophy as using real Postgres instead of mocks throughout
  this project. It proved unreliable in this project's sandbox
  specifically: backgrounded server processes did not consistently
  survive between separate tool invocations, and the subprocess itself
  intermittently hung the calling shell entirely (traced to a `pkill`
  invocation stalling with no matching processes present, and separately
  to `moto_server`'s own forking/reload behavior holding output pipes
  open). Switched to `moto.mock_aws()`, an in-process context manager
  that patches botocore's HTTP layer directly -- the standard, widely-
  used way most boto3-based projects test against AWS APIs, not a
  compromise invented only for this environment. Both `object_storage.py`
  itself and the full `tier_to_object_storage()` round trip were
  re-verified against it before proceeding, so this pivot cost a false
  start but not any actual test coverage.
- A copy-paste-derived relative-import bug (`from ..exceptions import
StorageError` inside `object_storage.py`, one directory level too
  deep -- the pattern was copied from `adapters/postgres.py`, which
  really is one level deeper) was caught immediately by actually
  importing the new module, before it ever reached the test suite.

### Files delivered

- New: `object_storage.py`, `tests/test_tiering.py` (16 new tests)
- Changed: `adapters/postgres.py` (schema, `_SELECT_FULL`/`get`/
  `get_many`/`get_stream`/`delete`/`delete_many` updated for tiered
  rows, new `tier_to_object_storage()`, `object_storage=` constructor
  param, `dedup=True` + `object_storage=` rejected at construction),
  `client.py` (`object_storage=` param, `tier_to_object_storage()`
  client method), `__init__.py` (export `ObjectStorage`, version),
  `pyproject.toml` (version, new `s3` optional extra, `boto3`/`moto[s3]`
  added to dev dependencies), `tests/conftest.py` (new `s3_bucket`/
  `object_store`/`tiered_images` fixtures), both READMEs (new
  "Object-storage tiering" section, updated Limitations/quick-reference/
  roadmap checkbox)

223/223 tests pass (16 new), lint clean, mypy shows the same
pre-existing categories of findings as prior releases plus one new,
deliberate, explicitly-commented `type: ignore[attr-defined]`
(`tier_to_object_storage()` is intentionally NOT part of the generic
`StorageBackend` interface -- see client.py's comment for why). Built,
`twine check`ed, and functionally verified end-to-end from a genuinely
fresh venv install of the built wheel TWICE: once without the `[s3]`
extra (confirming `import zerobucket` still works and boto3 is absent
from `pip freeze`, and that constructing `ObjectStorage` without boto3
installed raises a clear `ImportError` with the install instructions),
and once with `[s3]` installed (confirming the full tier → transparent-
read → delete round trip, idempotent re-tiering, and the clear-error
behavior for a second `ZeroBucket` instance without `object_storage=`
encountering an already-tiered row).

## [0.13.0] - 2026-09-02

### Added

- `AsyncZeroBucket`, an async client for the first item on Stage 5's
  remaining roadmap ("async client support"). Built on **psycopg3's own
  native async mode** (`AsyncConnection`/`AsyncConnectionPool`) -- NOT
  the third-party `asyncpg` package the roadmap had named. Verified
  directly from a fresh venv install: `pip freeze` shows no `asyncpg`
  dependency. See "Technical correction" below for why.
- `AsyncPostgresBackend` (`adapters/postgres_async.py`) and
  `AsyncStorageBackend` (`adapters/base_async.py`), the async
  counterparts to `PostgresBackend`/`StorageBackend`. Reuse the exact
  same SQL query strings and schema DDL as the sync adapter (imported,
  not copy-pasted) -- one schema, two ways of executing the same
  queries.
- `AsyncZeroBucket` methods: `put`, `put_many`, `get`, `get_many`,
  `get_stream`, `stream_to`, `metadata`, `exists`, `delete`,
  `delete_many`, `close`, plus `async with` support (`__aenter__`/
  `__aexit__`).

### Technical correction, stated directly rather than silently substituted

- The roadmap said `asyncpg`. This library is built on psycopg3, which
  already ships a real async driver mode using the exact same SQL,
  schema, and connection string as the sync adapter. Adding the literal
  `asyncpg` package on top would have meant maintaining two SQL layers
  against two different drivers for the same feature, for zero benefit
  to an async FastAPI/Django-async caller -- they get the same
  `await zb.get(id)` either way. This was caught and corrected before
  writing any code, not discovered partway through.

### Scope: first pass, not full parity -- stated plainly, not implied

`AsyncZeroBucket` covers core operations + streaming reads, classic mode
only. Deliberately NOT included in this pass (all present on the sync
`ZeroBucket`, none architecturally blocked from reaching async later):

- `dedup=True` (content-addressed storage).
- `before_get`/`before_put` access-control hooks.
- `on_operation` observability hook.
- `optimize=True` (resize/re-encode pipeline) and custom `validator=`.
- `connection=` transaction participation.
- Automatic retry/backoff on transient errors.

This was a scope decision confirmed with the requester up front (options
ranged from "core only" to "full parity with the sync client"), not a
default that emerged from running out of time partway through.

### Two implementation decisions worth being explicit about

- **Image validation and file reading run via `asyncio.to_thread()`.**
  Pillow has no async API; offloading this work to a thread keeps the
  event loop responsive while it runs, at the cost of consuming a
  thread from Python's default executor. A direct, verified benefit:
  `put_many()`'s per-item validation now runs CONCURRENTLY via
  `asyncio.gather`, not serially in a Python loop like the sync
  client's does -- confirmed with a timing test (5 items with an
  artificial 0.2s validation delay each complete well under the ~1.0s a
  serial implementation would take), not just asserted as a property.
- **`get_stream()` is a coroutine that RETURNS an async iterator, not an
  async generator function itself.** `stream = await
images.get_stream(id)` raises `ImageNotFoundError` immediately on
  await, matching the sync client's eager-raise behavior; if this were
  an async generator instead, Python would defer running any of its
  code -- including the not-found check -- until the first `async for`
  iteration, which would silently change when the error surfaces
  compared to every other method in this library. Verified directly: a
  test asserts `get_stream(id)`'s return value from calling it is a
  bare coroutine object before being awaited.

### Bug caught during development, not assumed away

- **Windows: the async test suite failed outright on first real-world
  testing** (24 failures/errors, all one root cause) -- psycopg3's
  async mode cannot run under Windows' default `ProactorEventLoop`,
  only a `SelectorEventLoop`. Confirmed directly against psycopg's own
  installed source (`connection_async.py`): psycopg itself DOES raise a
  clear, specific `InterfaceError` for this -- but `psycopg_pool.
AsyncConnectionPool`'s background connect worker catches that error,
  logs a WARNING per retry attempt, and keeps retrying silently until
  the whole pool times out ~10+ seconds later with a generic
  `PoolTimeout` that buries the real, actionable cause underneath.
  Fixed two ways: (1) `AsyncPostgresBackend._ensure_ready()` now checks
  for this exact condition itself, before calling `pool.open()`, and
  raises a clear, immediate `StorageError` with version-appropriate fix
  guidance instead of waiting through the masked timeout; (2)
  `tests/conftest.py` now sets `WindowsSelectorEventLoopPolicy` at
  import time on `win32`, so the test suite itself actually runs on
  Windows dev machines rather than every async test failing at fixture
  setup. Documented in both READMEs' Async support sections, including
  the exact `asyncio.run()` incantation for Python 3.12+ vs earlier.
  Caught by the person testing this on a real Windows machine before
  deploying -- not found in this sandbox, which is Linux-only and could
  not have surfaced it.
- `psycopg.AsyncCursor.nextset()` and `.rowcount` are NOT awaitable,
  even on the async cursor class -- verified by actually running
  `put_many()` against real Postgres and hitting
  `TypeError: object bool can't be used in 'await' expression`, not
  discovered by reading documentation alone. Fixed before this was
  committed; covered by `put_many`'s existing round-trip tests, which
  would fail immediately if this regressed.

### Lazy initialization, and why

- `AsyncPostgresBackend.__init__` cannot be a coroutine (Python has no
  `async __init__`), so the connection pool is constructed unopened and
  opened -- along with running the schema migration, if
  `auto_migrate=True` -- on the FIRST actual async call, guarded by an
  `asyncio.Lock` so concurrent first-callers can't race to open/migrate
  twice. Verified with a dedicated test: 20 concurrent `exists()` calls
  as the very first thing done with a fresh instance all succeed and
  return consistent results.

### Files delivered

- New: `adapters/base_async.py`, `adapters/postgres_async.py`,
  `async_client.py`, `tests/test_async_client.py` (27 new tests)
- Changed: `__init__.py` (export `AsyncZeroBucket`,
  `AsyncPostgresBackend`), `pyproject.toml` (version, new
  `pytest-asyncio` dev dependency, `asyncio_mode = "auto"`),
  `tests/conftest.py` (new `async_images` fixture), both READMEs (new
  "Async support" section), root `README.md`'s roadmap checkbox

207/207 tests pass (29 new), lint clean, mypy shows only the same
pre-existing categories of findings the sync codebase already carries
(no new categories introduced). Built, `twine check`ed, and functionally
verified end-to-end (put/get, streaming, batch ops, not-found,
concurrent first-call init, context manager) from a genuinely fresh venv
install of the built wheel, not just the source tree -- and confirmed
`pip freeze` on that fresh install shows no `asyncpg` dependency.

Stated honestly: all of the above verification, including the Windows
fix's effect on the test suite, was run in this project's Linux sandbox
-- there is no Windows machine available here. The Windows fix was
derived from reading psycopg's actual installed source directly (not
guessed), and the Linux/macOS suite passing confirms the `sys.platform
== "win32"` guards don't affect non-Windows behavior at all, but the
Windows-specific code paths themselves (both the conftest.py policy
fix and the fast-fail error) still need confirmation on a real Windows
run before this is considered fully verified there.

## [0.12.0] - 2026-09-02

### Added

- `before_get(image_id, context) -> bool` and `before_put(context) -> bool`
  authorization hooks, passed to the `ZeroBucket` constructor. Denying a
  call raises the new `AccessDeniedError` (exported from the package
  root) and never reaches the database.
- `AccessDeniedError(ZeroBucketError)`, with `.operation` and
  `.image_id` (the latter `None` for `before_put` denials).
- `context: dict | None = None` parameter added to `get()`, `get_many()`,
  `get_stream()`, `stream_to()`, `metadata()`, `put()`, and `put_many()`
  -- passed straight through to whichever hook is configured, unused if
  neither is. `ZeroBucket` never inspects `context` itself.

### Scope decisions, stated directly rather than left implicit

- **`before_get` gates**: `get()`, `get_many()` (evaluated once per id,
  independently -- a batch can mix ids from different owners),
  `get_stream()`/`stream_to()` (evaluated once per call, not once per
  chunk -- chunks are an implementation detail of one already-authorized
  read, not separate reads), and `metadata()` (still per-image
  information tied to a specific id).
- **`before_get` does NOT gate `exists()`.** A bare existence check
  returns no image data or metadata; gating it wasn't part of the
  original ask and would double the round-trip cost of what's meant to
  be a cheap check. Callers who need that can gate it themselves at the
  call site -- documented as a stated limitation, not a silent gap.
- **`before_put` gates `put()` and `put_many()`, but `put_many()`
  evaluates it exactly ONCE for the whole call**, not once per item.
  `context` represents who's making the call, not per-item data, so one
  evaluation covers the batch; a denial marks every item's result as
  `error="access denied"` without touching any of them, rather than
  partially processing the batch. Verified with a call-counting test,
  not just asserted in a docstring.
- **A hook that raises fails closed, not open.** If `before_get`/
  `before_put` raise instead of returning a bool, that exception
  propagates directly (single-item calls) or is captured per-item /
  reported for the whole batch (`get_many()`/`put_many()`) -- it is
  NEVER caught and treated as an implicit allow. This is the opposite of
  `on_operation`'s existing behavior (fire-and-forget metrics, where
  swallowing exceptions is the safe default) -- these are security
  decisions, where swallowing would be a real hole. Covered by dedicated
  tests using a hook that deliberately raises, for both single-item and
  batch call shapes.
- **Denied calls never reach the database.** The hook runs before any
  backend/DB call is made (for `get_many()`, denied ids are filtered out
  before the underlying batched query is even issued), so a denial
  produces no `on_operation` event and, for `put()`, does no wasted
  validation/checksum work. Verified directly: one test swaps in a
  backend method that raises `AssertionError` if called, to prove a
  denied `get()` never reaches it, not just that the right exception
  came back.

### Files delivered

- Changed: `exceptions.py` (`AccessDeniedError`), `client.py`
  (`before_get`/`before_put` constructor params, `_check_before_get`/
  `_check_before_put` helpers, `context=` on all seven gated methods),
  `__init__.py` (export `AccessDeniedError`), `pyproject.toml` (version
  only), both READMEs (new "Access control" section, quick-reference
  table, roadmap checkbox)
- New: `tests/test_access_control.py` (27 new tests)

178/178 tests pass (27 new), lint clean.

## [0.11.0] - 2026-09-01

### Added

- `get_stream(image_id, chunk_size=1MB, connection=None)`: retrieve an
  image as an iterator of chunks instead of one complete `bytes` object.
  Implemented via repeated `substring(data FROM offset FOR length)`
  queries -- never materializes the full value in Python memory at once.
  Works identically in classic and dedup mode.
- `stream_to(image_id, destination, chunk_size=1MB, connection=None)`:
  convenience wrapper that loops over `get_stream()` and writes each
  chunk to `destination` (an open file, an HTTP response object,
  anything with `.write(bytes)`), returning the total byte count.
- `DEFAULT_STREAM_CHUNK_SIZE` (1 MiB), exported from the package root.
- `put()`/`put_many()` now read file-like input (an open file, a
  framework upload object) in bounded chunks and reject an oversized
  upload as soon as they've read one byte past `max_bytes`, instead of
  first buffering the entire stream into memory and only then checking
  the size. Peak memory for a rejected oversized upload is now bounded
  by `max_bytes`, not by the (potentially much larger, even unbounded)
  size of the input stream.

### Why this is "streaming reads/writes," specifically, and not more than that

- This does NOT make BYTEA-in-Postgres support arbitrary-size streaming
  ingestion. Checksum computation and image validation (Pillow decode)
  both require the complete byte content -- there is no way to validate
  "is this an undamaged JPEG" from a prefix of the bytes, so a `put()`
  of anything under `max_bytes` still ends up fully in memory here, same
  as before. What changed is bounded, fail-fast rejection of oversized
  input -- a real, if narrower, improvement, not the "streaming writes of
  arbitrarily large files" a bucket-store name might suggest.
- `get_stream()` reduces PYTHON-side memory pressure per read. It does
  NOT reduce POSTGRES-side memory/IO cost -- the server still handles
  the full stored value the same way it always has for a BYTEA column
  (TOAST detoast, etc). It is also not an HTTP range/partial-content
  feature: the full image is still transferred, just paced out in
  pieces, not a subset of it. Both limitations are stated directly in
  `get_stream()`'s docstring and the README, not glossed over.
- Without `connection=` spanning the whole read, each chunk of
  `get_stream()` is its own round trip with no snapshot isolation across
  chunks. A concurrent `delete()` between chunks raises `StorageError`
  rather than silently returning a short/truncated stream -- a truncated
  image passed off as complete would be a much worse failure mode than
  a loud one. Covered by a dedicated test that deletes the row mid-
  stream via a separate connection and confirms the raise, not just
  documented as a claim.

### Verified before being built, not assumed

- `substring()` is 1-indexed and clamps `length` at the value's actual
  end in Postgres, so the final chunk of a stream naturally comes back
  shorter with no special-casing needed -- exercised directly by a test
  using a chunk_size that doesn't evenly divide the image size.
- The bounded-read write path was verified with a counting file-like
  wrapper that a 5MB oversized upload against a 200-byte cap is rejected
  having read only a small, bounded amount -- not the full 5MB -- rather
  than just asserting the exception type.
- `bytes`/path input (already fully in memory, or a single
  `read_bytes()` call) is unaffected: `ImageTooLargeError.size_bytes`
  stays the true exact size there. Only file-like input's reported
  `size_bytes`, when rejected, is a lower bound (wherever reading
  stopped) rather than the stream's true total size -- finding the true
  size would mean reading all of it, which is exactly the cost this
  feature avoids. Both behaviors are covered by dedicated tests.

### Files delivered

- Changed: `adapters/base.py` (new `get_stream` abstract method),
  `adapters/postgres.py` (`get_stream` implementation, chunk-select
  queries, `DEFAULT_STREAM_CHUNK_SIZE`), `client.py` (`get_stream`,
  `stream_to`, bounded `_read_image_input` for file-like input),
  `__init__.py` (export `DEFAULT_STREAM_CHUNK_SIZE`), `pyproject.toml`
  (version only), both READMEs (new streaming section, updated
  Limitations/quick-reference/`on_operation` operation list), root
  `README.md`'s roadmap checkbox
- New: `tests/test_streaming.py` (15 new tests)

151/151 tests pass (15 new), lint clean.

## [0.10.0] - 2026-08-31

### Added

- `pool_min_size`/`pool_max_size`/`pool_timeout` on `ZeroBucket(...)` --
  previously hardcoded (1/5/10) connection pool settings are now
  configurable. Defaults unchanged, so this is purely additive.
- `on_operation` callback: fires after every storage operation (`put`,
  `put_many`, `get`, `get_many`, `get_metadata`, `delete`,
  `delete_many`, `exists`, `migrate`) with an `OperationEvent` (timing,
  success/failure, error, retry count). Wire it to your own metrics
  backend -- ZeroBucket does not ship a specific integration.
- `OperationEvent`, exported from the package root.

### Design notes

- Dedup-mode operations report the SAME operation names as their
  classic-mode counterparts -- logically the same operation from a
  metrics perspective, regardless of storage mode underneath.
- `get()` on a missing id reports `success=True` in its event (the
  database query correctly found no row) even though `get()` itself
  then raises `ImageNotFoundError` to the caller -- the event measures
  the storage operation, not the application-level outcome. Documented
  explicitly and covered by a dedicated test, since this boundary is
  easy to get wrong or leave ambiguous.
- Exceptions raised inside `on_operation` are caught and silently
  ignored -- verified by a dedicated test that a deliberately broken
  callback cannot prevent a real `put()`/`get()`/`delete()` from
  succeeding.
- `connection=` calls always report `retry_count=0` in their event,
  consistent with the existing rule that automatic retry never applies
  on that path (see v0.7.0).

## [0.9.0] - 2026-08-30

### Added

- Opt-in deduplication (`ZeroBucket(dedup=True)`): content-addressed
  storage with reference counting. Byte-identical uploads share one
  stored copy; bytes are only actually deleted when the last
  referencing id is deleted.
- Uses SEPARATE tables from classic mode (`zerobucket_blobs` /
  `zerobucket_image_refs`, not `zerobucket_images`) -- a deliberate
  safety decision so enabling dedup can never collide with or
  misinterpret existing classic-mode data. The two modes can safely
  coexist against the same database (tested directly, not just claimed).
- `migrate_classic_to_dedup()`: a non-destructive, explicit migration
  path for existing classic-mode data -- preserves every original id
  exactly, correctly deduplicates content found along the way, and does
  not modify or delete the source table.
- `put_many()`/`get_many()`/`delete_many()` all work correctly in dedup
  mode, including the tricky cases: repeated identical content within
  one batch correctly accumulates the reference count, and batch deletes
  correctly handle a mix of shared and unique checksums in one call.
- `connection=` (transactional atomicity) works correctly in dedup mode
  too, including the two-table case (a rollback undoes both the blob
  insert and the reference insert together, not just one).

### Verified before being built, not assumed

- The core `INSERT ... ON CONFLICT DO UPDATE` upsert pattern was
  stress-tested under 20 real concurrent threads incrementing the same
  counter, BEFORE any application code was written on top of it --
  confirmed zero lost updates. A further test exercises this through
  the real `ZeroBucket` client with 15 concurrent `put()` calls for
  identical content and confirms the exact reference count.
- Repeated identical checksums within a single `put_many()` batch were
  verified (via raw `executemany` testing first, then through the real
  client) to correctly accumulate the reference count rather than only
  registering the first occurrence.

### Fixed (test infrastructure, not the library)

- Corrected a test-fixture bug where truncating the two dedup tables in
  separate statements failed under Postgres's foreign-key constraints --
  they must be truncated together in one statement.

## [0.8.0] - 2026-08-29

### Added

- Pluggable content validators: `put(validator=...)` and
  `put_many(validator=...)` accept a `ContentValidator` to store content
  types ZeroBucket doesn't natively validate as an image (PDFs, or
  anything else you write a validator for).
- `zerobucket.validators.pdf.PDFValidator`: a complete, real reference
  implementation -- content-sniffed (`%PDF-` magic bytes), configurable
  size ceiling, with an explicit security-scope note (it does not parse
  PDF internals or detect embedded JavaScript/forms -- stated plainly,
  not glossed over).
- `ContentValidator` (ABC) and `ValidatedContent` (result type), exported
  from the package root for writing your own validators.
- `ContentValidationError`, a new base exception. `ImageValidationError`
  now subclasses it instead of `ZeroBucketError` directly -- fully
  backward compatible (verified by a dedicated test): any existing
  `except ImageValidationError` or `except ZeroBucketError` still catches
  exactly what it always did.

### Why a pluggable hook instead of native PDF support

- A PDF is a categorically richer, more dangerous format to fully secure
  than a raster image (embeddable JavaScript, forms, launch actions).
  Absorbing that directly into ZeroBucket's core would mean either
  under-securing it or expanding what "database-native image storage"
  promises to guarantee. The pluggable hook lets adopters opt into that
  tradeoff explicitly, for the specific content type they need.

### Design notes (verified before building, not assumed)

- `width`/`height` were already nullable in both the database schema and
  the `Image`/`ImageMetadata` types before this feature existed --
  confirmed by inspection, not assumed. This meant the entire read path
  (`get`, `get_many`, `exists`, `delete`, `metadata`) needed ZERO changes
  to support non-image content; only the write path (`put`, `put_many`)
  needed the new hook.
- `optimize=True` is incompatible with `validator=` and raises
  immediately with a clear message, rather than letting Pillow fail
  confusingly against bytes that were never claimed to be an image.

## [0.7.0] - 2026-08-28

### Added

- Automatic retry with exponential backoff (+ jitter, capped at 2s) for
  transient database errors -- connection drops, deadlocks,
  serialization failures. Configurable via `max_retries` (default 3) and
  `retry_base_delay` (default 0.1s) on `ZeroBucket(...)`. Set
  `max_retries=0` to disable entirely.
- Classification (`_is_retryable`) is SQLSTATE-based for server-returned
  errors and `OperationalError`-based for connection-level failures --
  verified against real psycopg exception attributes during development
  (`exc.sqlstate`, confirmed empirically rather than assumed), not
  guessed at.

### Important safety rule

- Automatic retry applies ONLY to ZeroBucket's own internally-pooled
  connections. Calls that pass their own `connection=` (see the
  Transactions feature from 0.4.0) are retried **zero** times,
  regardless of `max_retries` -- retrying a statement on a connection
  the caller is managing themselves could silently corrupt their
  transaction's semantics. This interaction is tested directly, not
  just documented.

### Honest limitation

- The retry loop's own logic (does it retry, how many times, does
  connection= correctly bypass it) is tested via controlled failure
  injection at the `_run()` level, not by triggering a genuine live
  network partition or concurrent-transaction deadlock -- those are
  inherently flaky to reproduce deterministically in CI. Classification
  logic (`_is_retryable`) IS tested against real psycopg exception
  instances.

## [0.6.0] - 2026-08-27

### Added

- `put_many()`, `get_many()`, `delete_many()` batch operations.
  Best-effort semantics (one bad item doesn't abort the rest of the
  batch) -- results carry per-item `.success`/`.error`, not a single
  all-or-nothing outcome.
- `get_many()`/`delete_many()` are genuine single-query batch operations
  (`WHERE id = ANY(...)`), not a loop of individual calls.
- `put_many()` still validates/optimizes each image individually in
  Python (inherent per-image work), but batches the actual database
  writes via `executemany(returning=True)` -- verified empirically that
  this preserves input-to-output order correctly (architectural
  guarantee, not an assumption), which is what makes it safe to
  correlate results back to input positions.
- `BatchPutResult`, `BatchGetResult`, `BatchDeleteResult` types,
  exported from the package root.

## [0.5.0] - 2026-08-27

### Added

- `zerobucket` CLI, installed as a real console script
  (`pip install zerobucket` gives you the `zerobucket` command directly):
  - `init` -- create the schema if it doesn't exist
  - `migrate` -- currently identical to `init`; kept as a stable command
    name for when real versioned migrations exist (there's only ever
    been one schema shape so far, so there's nothing to migrate yet --
    documented honestly rather than implying more than exists)
  - `info` -- image count, total size, on-disk size (including TOAST),
    breakdown by format
  - `verify` -- re-checksums every stored image against its recorded
    SHA-256 to detect corruption; streams one image at a time rather
    than loading the whole table into memory, exits non-zero on any
    mismatch (usable in cron/CI), supports `--sample N` for large tables

## [0.4.0] - 2026-08-27

### Added

- `connection=` parameter on `put()`, `get()`, `metadata()`, `exists()`,
  and `delete()` -- pass your own open `psycopg` connection to make an
  operation participate in your application's own transaction (commits
  or rolls back together with the rest of your writes), instead of
  ZeroBucket's default of committing independently on its own internal
  connection pool.
- `docs/OPERATIONS.md`: backup guidance (splitting `pg_dump` so routine
  app backups don't slow down as image data grows) and autovacuum tuning
  notes for the BYTEA-heavy table.

### Important finding

- **Verified by direct experiment, not assumed:** without `connection=`,
  `put()` was shown to commit independently even when a concurrent
  application transaction on a separate connection rolled back -- i.e.
  the "atomic write, no orphaned uploads" guarantee some database-native
  storage designs imply is NOT automatic here. It's real now, but only
  when `connection=` is actually used. See the README's "Transactions"
  section for the full explanation and a worked example.

## [0.3.0] - 2026-08-26

### Added

- HEIC/HEIF format support (iPhone photos), via the optional
  `pip install zerobucket[heic]` extra (`pillow-heif`). Not in the base
  install, since it pulls in a native library and not everyone needs it.
- `put()` accepts HEIC input directly; `optimize=True, format="jpeg"` (or
  `"webp"`) converts it, which matters because most browsers still can't
  display HEIC natively.
- `format="heic"` (or `"heif"`) also works as an `optimize=True` output
  target, for symmetry -- though the primary real-world need is HEIC-in,
  not HEIC-out.
- Uploading a HEIC file without the optional dependency installed now
  raises a clear, actionable error (magic-byte sniffed) instead of a
  confusing "corrupted image" message.

### Notes

- `DEFAULT_HEIC_QUALITY` is a reasonable starting default, _not_ verified
  with the same SSIM measurement process as the JPEG/WebP defaults --
  flagged explicitly in the source rather than implied to be
  equally rigorous.

## [0.2.0] - 2026-08-25

### Added

- `put(optimize=True, max_width=, format=, quality=)`: opt-in image
  optimization -- metadata stripping (EXIF/GPS/ICC), resizing (LANCZOS),
  and quality-based JPEG/WebP re-encoding.
- Quality defaults (JPEG=90, WebP=88) are backed by measured SSIM data
  across multiple content types, not guessed -- see
  `benchmarks/COMPRESSION_RESULTS.md`.
- `OptimizationResult` type, exported from the package root.

### Findings worth knowing about

- Re-encoding flat/graphic content (screenshots, logos) as JPEG can make
  it _larger_, not smaller -- confirmed by measurement, documented in
  `COMPRESSION_RESULTS.md`. Use PNG or WebP for that content instead.
- "Visually lossless" is content-dependent, not just quality-setting
  dependent: dense fine-texture images (foliage, fabric) have a lower
  achievable SSIM ceiling than smooth photos, regardless of quality.

## [0.1.1] - 2026-08-24

### Fixed

- `PostgresBackend` now closes its connection pool cleanly when setup
  fails (e.g. bad credentials), instead of leaking background worker
  threads.
- Connection acquisition timeout reduced from 30s to 10s, so
  misconfiguration surfaces faster.

### Changed

- Expanded PyPI package README with full API reference and usage
  examples (previously a placeholder).

## [0.1.0] - 2026-08-23

### Added

- Initial release: `put`, `get`, `metadata`, `exists`, `delete`.
- PostgreSQL storage adapter (BYTEA-backed).
- Content-based image validation: format sniffing, size limits,
  decompression-bomb protection, corruption detection.
- Test suite (30 tests) covering validation, client behavior, and error
  handling against a real PostgreSQL instance.
