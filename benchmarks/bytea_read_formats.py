"""How fast is reading image bytes from PostgreSQL, and in which result format?

Three modes (see RESULTS.md, "Reading bytea: text, base64 or binary", for the numbers and caveats):

  latency   (default)  raw psycopg: read one bytea three ways, interleaved in one process
                         text/hex  what the Python package did before 0.36.0
                         base64    encode(data, 'base64') + b64decode (the trick that helped the npm package)
                         binary    psycopg binary result format (what 0.36.0 uses)
  library              ZeroBucket.get() / get_stream() / AsyncZeroBucket.get(), new behaviour against the
                       old one, interleaved (the old one is emulated by dropping binary=True)
  memory               peak RSS of reading one 25 MB bytea, text against binary, each in a fresh process
                       (idle = connected but not reading, for reference)

Usage:
    ZEROBUCKET_TEST_DATABASE_URL=postgresql://... python3 benchmarks/bytea_read_formats.py [latency|library|memory] [iterations]

Uses its own scratch table (zb_bench_bytea) and removes it again; in `library` mode it truncates
zerobucket_images in the database you point it at, so use a scratch database.
"""

from __future__ import annotations

import asyncio
import base64
import io
import os
import resource
import statistics
import subprocess
import sys
import time

import psycopg

sys.path.insert(
    0, os.path.join(os.path.dirname(__file__), "..", "packages", "python", "src")
)

URL = os.environ.get(
    "ZEROBUCKET_TEST_DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/zerobucket_test",
)
TABLE = "zb_bench_bytea"
SIZES = [
    ("100 KB", 100_000),
    ("1 MB", 1_000_000),
    ("5 MB", 5_000_000),
    ("10 MB", 10_000_000),
    ("25 MB", 25_000_000),
]


def _read_text(cur, i):
    cur.execute(f"SELECT data FROM {TABLE} WHERE id = %s", (i,))
    return bytes(cur.fetchone()[0])


def _read_base64(cur, i):
    cur.execute(f"SELECT encode(data, 'base64') FROM {TABLE} WHERE id = %s", (i,))
    return base64.b64decode(cur.fetchone()[0])


def _read_binary(cur, i):
    cur.execute(f"SELECT data FROM {TABLE} WHERE id = %s", (i,), binary=True)
    return bytes(cur.fetchone()[0])


METHODS = [
    ("text/hex (before)", _read_text),
    ("base64", _read_base64),
    ("binary (0.36.0)", _read_binary),
]


def latency(iterations: int) -> None:
    with psycopg.connect(URL, autocommit=True) as conn:
        print(
            f"psycopg {psycopg.__version__} ({psycopg.pq.__impl__}) | server {conn.info.server_version}"
        )
        conn.execute(f"DROP TABLE IF EXISTS {TABLE}")
        conn.execute(f"CREATE TABLE {TABLE} (id int primary key, data bytea)")
        try:
            for n, (_label, size) in enumerate(SIZES):
                conn.execute(
                    f"INSERT INTO {TABLE} VALUES (%s, %s)", (n, os.urandom(size))
                )
            cur = conn.cursor()
            print(
                f"median of {iterations} reads, formats interleaved, rotating who goes first"
            )
            print(
                f"{'size':>7} | "
                + " | ".join(f"{name:>20}" for name, _ in METHODS)
                + " | relative to before"
            )
            for n, (label, _size) in enumerate(SIZES):
                expected = _read_text(cur, n)
                for name, fn in METHODS:
                    assert fn(cur, n) == expected, (
                        f"{name} returned different bytes for {label}"
                    )
                times = {name: [] for name, _ in METHODS}
                for it in range(iterations):
                    order = METHODS[it % 3 :] + METHODS[: it % 3]
                    for name, fn in order:
                        t = time.perf_counter()
                        fn(cur, n)
                        times[name].append((time.perf_counter() - t) * 1000)
                med = {k: statistics.median(v) for k, v in times.items()}
                base = med[METHODS[0][0]]
                print(
                    f"{label:>7} | "
                    + " | ".join(f"{med[name]:>17.2f} ms" for name, _ in METHODS)
                    + " | "
                    + ", ".join(
                        f"{name.split(' ')[0].split('/')[0]} {med[name] / base:.2f}x"
                        for name, _ in METHODS[1:]
                    )
                )
        finally:
            conn.execute(f"DROP TABLE IF EXISTS {TABLE}")


def library(iterations: int) -> None:
    from PIL import Image
    from zerobucket import AsyncZeroBucket, ZeroBucket

    real, real_async = psycopg.Cursor.execute, psycopg.AsyncCursor.execute
    mode = {"binary": True}

    def execute(self, query, params=None, **kw):
        if not mode["binary"]:
            kw.pop("binary", None)
        return real(self, query, params, **kw)

    async def aexecute(self, query, params=None, **kw):
        if not mode["binary"]:
            kw.pop("binary", None)
        return await real_async(self, query, params, **kw)

    psycopg.Cursor.execute, psycopg.AsyncCursor.execute = execute, aexecute

    def png(side):
        buf = io.BytesIO()
        Image.frombytes("RGB", (side, side), os.urandom(side * side * 3)).save(
            buf, "PNG", compress_level=0
        )
        return buf.getvalue()

    def compare(label, call):
        t = {True: [], False: []}
        for i in range(iterations):
            for m in (True, False) if i % 2 else (False, True):
                mode["binary"] = m
                start = time.perf_counter()
                call()
                t[m].append((time.perf_counter() - start) * 1000)
        old, new = statistics.median(t[False]), statistics.median(t[True])
        print(
            f"  {label:<34} before {old:8.2f} ms   now {new:8.2f} ms   ({new / old:.2f}x)"
        )

    sizes = [("~100 KB", 130), ("~1 MB", 600), ("~10 MB", 1830)]
    zb = ZeroBucket(database_url=URL, max_pixels=50_000_000, max_bytes=60_000_000)
    ids = {label: zb.put(png(side)) for label, side in sizes}
    print(f"ZeroBucket (median of {iterations} reads, before/now interleaved)")
    for label, _ in sizes:
        compare(f"get()  {label}", lambda label=label: zb.get(ids[label]))
    for label, _ in sizes[1:]:
        compare(
            f"get_stream() {label}",
            lambda label=label: b"".join(zb.get_stream(ids[label])),
        )
    zb.close()

    async def run_async():
        azb = AsyncZeroBucket(
            database_url=URL, max_pixels=50_000_000, max_bytes=60_000_000
        )
        print("AsyncZeroBucket")
        for label, _ in sizes:
            t = {True: [], False: []}
            for i in range(iterations):
                for m in (True, False) if i % 2 else (False, True):
                    mode["binary"] = m
                    start = time.perf_counter()
                    await azb.get(ids[label])
                    t[m].append((time.perf_counter() - start) * 1000)
            old, new = statistics.median(t[False]), statistics.median(t[True])
            print(
                f"  {'get()  ' + label:<34} before {old:8.2f} ms   now {new:8.2f} ms   ({new / old:.2f}x)"
            )
        await azb.close()

    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(run_async())
    with psycopg.connect(URL, autocommit=True) as conn:
        conn.execute("TRUNCATE zerobucket_images CASCADE")


def _memory_child(mode: str) -> None:
    """Runs in a fresh process: connect, optionally read the 25 MB row four times, print peak RSS."""
    conn = psycopg.connect(URL, autocommit=True)
    cur = conn.cursor()
    if mode != "idle":
        for _ in range(4):
            if mode == "binary":
                cur.execute(f"SELECT data FROM {TABLE} WHERE id = 0", binary=True)
            else:
                cur.execute(f"SELECT data FROM {TABLE} WHERE id = 0")
            bytes(cur.fetchone()[0])
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    print(f"{mode:>7}: peak RSS {peak:6.1f} MB")


def memory() -> None:
    # The row is built inside PostgreSQL (1,562,500 md5 values x 16 bytes = 25,000,000 bytes) so this
    # parent process stays small: on Linux a process keeps the peak memory of the process it replaced
    # when it execs, so a parent that held 25 MB would hide the child's own peak.
    with psycopg.connect(URL, autocommit=True) as conn:
        conn.execute(f"DROP TABLE IF EXISTS {TABLE}")
        conn.execute(f"CREATE TABLE {TABLE} (id int primary key, data bytea)")
        conn.execute(
            f"INSERT INTO {TABLE} SELECT 0, decode(string_agg(md5(g::text), ''), 'hex') "
            "FROM generate_series(1, 1562500) g"
        )
    try:
        print("each run is a fresh process (resource.ru_maxrss); the row is 25 MB:")
        for mode in ("idle", "text", "binary", "text", "binary"):
            out = subprocess.run(
                [sys.executable, __file__, "_child", mode],
                capture_output=True,
                text=True,
                check=True,
            )
            print(out.stdout.strip())
    finally:
        with psycopg.connect(URL, autocommit=True) as conn:
            conn.execute(f"DROP TABLE IF EXISTS {TABLE}")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "latency"
    if which == "_child":
        _memory_child(sys.argv[2])
    elif which == "memory":
        memory()
    elif which == "library":
        library(int(sys.argv[2]) if len(sys.argv) > 2 else 30)
    elif which == "latency":
        latency(int(sys.argv[2]) if len(sys.argv) > 2 else 40)
    else:
        sys.exit(__doc__)
