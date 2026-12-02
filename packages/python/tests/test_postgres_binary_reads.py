"""Postgres reads of image bytes use psycopg's BINARY result format (0.36.0), and return exactly
what the text format returned.

Two kinds of test. The "which queries" tests spy on psycopg's cursors to prove `binary=True` is
passed on the three read paths that return bytes (get, get_many, the chunk queries behind
get_stream) and is NOT passed on queries that return no bytes. The "same values" tests check that
binary decoding gives the same Python values as before for the awkward cases: a filename with a
quote and non-ASCII characters, no filename, NULL width and height (a PDF), a tiered image whose
`data` column is NULL, and stream chunk sizes on and around the size of the data.
"""

from __future__ import annotations

import io

import psycopg
import pytest
from PIL import Image as PILImage

from zerobucket.validators.pdf import PDFValidator

from .conftest import TEST_DATABASE_URL


def _png(side=120, seed=1) -> bytes:
    import random

    r = random.Random(seed)
    img = PILImage.frombytes(
        "RGB", (side, side), bytes(r.randrange(256) for _ in range(side * side * 3))
    )
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class _Spy:
    """Records (sql, binary flag) for every cursor.execute while installed."""

    def __init__(self):
        self.calls: list[tuple[str, bool | None]] = []

    def binary_for(self, fragment: str) -> list[bool | None]:
        return [flag for sql, flag in self.calls if fragment in sql]


@pytest.fixture
def spy(monkeypatch):
    spy = _Spy()
    real = psycopg.Cursor.execute
    real_async = psycopg.AsyncCursor.execute

    def execute(self, query, params=None, **kwargs):
        spy.calls.append((str(query), kwargs.get("binary")))
        return real(self, query, params, **kwargs)

    async def aexecute(self, query, params=None, **kwargs):
        spy.calls.append((str(query), kwargs.get("binary")))
        return await real_async(self, query, params, **kwargs)

    monkeypatch.setattr(psycopg.Cursor, "execute", execute)
    monkeypatch.setattr(psycopg.AsyncCursor, "execute", aexecute)
    return spy


# ---- which queries are binary ----------------------------------------------------------------


def test_get_get_many_and_stream_chunks_ask_for_binary_results(images, spy):
    image_id = images.put(_png())
    spy.calls.clear()

    images.get(image_id)
    assert spy.binary_for("SELECT id, data, mime_type") == [True]

    spy.calls.clear()
    images.get_many([image_id])
    assert spy.binary_for("SELECT id, data, mime_type") == [True]

    spy.calls.clear()
    list(images.get_stream(image_id, chunk_size=1000))
    chunk_flags = spy.binary_for("substring(data FROM")
    assert len(chunk_flags) > 1 and all(flag is True for flag in chunk_flags)


def test_queries_that_return_no_image_bytes_stay_in_text_format(images, spy):
    image_id = images.put(_png())
    spy.calls.clear()

    images.metadata(image_id)
    images.exists(image_id)
    stream = images.get_stream(image_id)
    del stream  # the size lookup runs when the stream is created, before any chunk is read

    non_chunk = [
        (sql, flag) for sql, flag in spy.calls if "data" not in sql.replace("storage_backend", "")
    ]
    assert non_chunk, "expected the metadata, exists and stream-info queries to have run"
    assert all(flag is not True for _sql, flag in non_chunk)


def test_dedup_reads_ask_for_binary_results_too(dedup_images, spy):
    image_id = dedup_images.put(_png())
    spy.calls.clear()

    dedup_images.get(image_id)
    assert spy.binary_for("SELECT r.id, b.data") == [True]

    spy.calls.clear()
    dedup_images.get_many([image_id])
    assert spy.binary_for("SELECT r.id, b.data") == [True]

    spy.calls.clear()
    list(dedup_images.get_stream(image_id, chunk_size=1000))
    chunk_flags = spy.binary_for("substring(b.data FROM")
    assert len(chunk_flags) > 1 and all(flag is True for flag in chunk_flags)


async def test_async_reads_ask_for_binary_results(async_images, spy):
    image_id = await async_images.put(_png())
    spy.calls.clear()

    await async_images.get(image_id)
    assert spy.binary_for("SELECT id, data, mime_type") == [True]

    spy.calls.clear()
    await async_images.get_many([image_id])
    assert spy.binary_for("SELECT id, data, mime_type") == [True]

    spy.calls.clear()
    parts = [chunk async for chunk in await async_images.get_stream(image_id, chunk_size=1000)]
    assert len(parts) > 1
    chunk_flags = spy.binary_for("substring(data FROM")
    assert len(chunk_flags) > 1 and all(flag is True for flag in chunk_flags)


async def test_async_dedup_reads_ask_for_binary_results(_db_available, spy):
    from zerobucket import AsyncZeroBucket

    zb = AsyncZeroBucket(database_url=TEST_DATABASE_URL, dedup=True)
    try:
        image_id = await zb.put(_png(seed=7))
        spy.calls.clear()
        await zb.get(image_id)
        assert spy.binary_for("SELECT r.id, b.data") == [True]
        spy.calls.clear()
        [chunk async for chunk in await zb.get_stream(image_id, chunk_size=1000)]
        assert all(flag is True for flag in spy.binary_for("substring(b.data FROM"))
    finally:
        await zb.delete(image_id)
        await zb.close()


# ---- same values as the text format -------------------------------------------------------------


@pytest.mark.parametrize(
    "filename", ['café 写真 "quoted".png', None, "plain.png", "a" * 200 + ".png"]
)
def test_filenames_round_trip_exactly(images, filename):
    data = _png()
    image_id = images.put(data, filename=filename)
    image = images.get(image_id)
    assert image.data == data
    assert image.filename == filename
    assert images.get_many([image_id])[0].image.filename == filename


def test_null_width_and_height_round_trip_as_none(images):
    pdf = b"%PDF-1.4\n" + b"x" * 5000 + b"\n%%EOF"
    image_id = images.put(pdf, filename="report.pdf", validator=PDFValidator())
    image = images.get(image_id)
    assert image.data == pdf
    assert image.mime_type == "application/pdf"
    assert image.width is None and image.height is None
    again = images.get_many([image_id])[0].image
    assert again.width is None and again.height is None


def test_every_field_matches_what_was_stored(images):
    data = _png(90)
    image_id = images.put(data, filename="x.png")
    image = images.get(image_id)
    assert (image.mime_type, image.size_bytes, image.width, image.height) == (
        "image/png",
        len(data),
        90,
        90,
    )
    import hashlib

    assert image.checksum_sha256 == hashlib.sha256(data).hexdigest()


def test_stream_chunk_sizes_on_and_around_the_size_of_the_data(images):
    data = _png(100)
    n = len(data)
    image_id = images.put(data)
    for chunk_size in (1000, 4096, n // 3 + 1, n - 1, n, n + 1, 10 * n):
        parts = list(images.get_stream(image_id, chunk_size=chunk_size))
        assert b"".join(parts) == data, chunk_size
        assert all(0 < len(p) <= chunk_size for p in parts), chunk_size
        assert len(parts) == -(-n // chunk_size), chunk_size  # ceil(n / chunk_size)


def test_dedup_values_match(dedup_images):
    data = _png(80)
    first = dedup_images.put(data, filename="café.png")
    second = dedup_images.put(data, filename=None)
    assert dedup_images.get(first).filename == "café.png"
    assert dedup_images.get(second).filename is None
    assert dedup_images.get(first).data == dedup_images.get(second).data == data
    assert b"".join(dedup_images.get_stream(second, chunk_size=777)) == data


def test_a_tiered_image_whose_data_column_is_null_still_reads(tiered_images):
    data = _png(110)
    image_id = tiered_images.put(data, filename="tiered.png")
    assert tiered_images.tier_to_object_storage(image_id) is True
    image = tiered_images.get(image_id)
    assert image.data == data and image.filename == "tiered.png"
    assert tiered_images.get_many([image_id])[0].image.data == data
    assert b"".join(tiered_images.get_stream(image_id, chunk_size=999)) == data


async def test_async_values_match(async_images):
    data = _png(70)
    image_id = await async_images.put(data, filename='he said "hi" 你好.png')
    image = await async_images.get(image_id)
    assert image.data == data and image.filename == 'he said "hi" 你好.png'
    parts = [chunk async for chunk in await async_images.get_stream(image_id, chunk_size=1234)]
    assert b"".join(parts) == data
    many = await async_images.get_many([image_id, "00000000-0000-0000-0000-000000000000"])
    assert many[0].image.data == data and many[1].image is None


def test_a_caller_supplied_connection_gets_binary_reads_too(images, spy):
    data = _png()
    image_id = images.put(data)
    spy.calls.clear()
    with psycopg.connect(TEST_DATABASE_URL) as conn:
        image = images.get(image_id, connection=conn)
        assert image.data == data
    assert spy.binary_for("SELECT id, data, mime_type") == [True]
