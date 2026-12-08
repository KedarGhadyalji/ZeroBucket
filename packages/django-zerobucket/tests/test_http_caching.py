"""0.5.0: ETag, 304, Cache-Control and nosniff on ServeImageView and AsyncServeImageView.

The point of the 304 tests is not only the status code: a revalidating browser must cost one small
metadata query and no image bytes, so they fail if `get_stream()` is reached.
"""

from __future__ import annotations

import pytest
from django.core.files.base import ContentFile
from django.test import AsyncRequestFactory, Client, RequestFactory
from zerobucket import AsyncZeroBucket, ZeroBucket

from django_zerobucket.storage import ZeroBucketStorage
from django_zerobucket.views import AsyncServeImageView, ServeImageView
from tests.django_settings import ZEROBUCKET_DATABASE_URL

MISSING = "00000000-0000-0000-0000-000000000000"


def _storage() -> ZeroBucketStorage:
    return ZeroBucketStorage(database_url=ZEROBUCKET_DATABASE_URL)


def _save(data: bytes) -> tuple[str, str]:
    """Store an image; return its id and the ETag the views must send for it."""
    storage = _storage()
    name = storage.save("x.jpg", ContentFile(data))
    checksum = storage._client.metadata(name).checksum_sha256  # noqa: SLF001
    return name, f'"{checksum}"'


@pytest.fixture
def no_bytes_read(monkeypatch):
    """Make any attempt to read the image's bytes fail the test."""

    def boom(*args, **kwargs):
        raise AssertionError("the image bytes were read for a request that needed none")

    async def aboom(*args, **kwargs):
        raise AssertionError("the image bytes were read for a request that needed none")

    monkeypatch.setattr(ZeroBucket, "get_stream", boom)
    monkeypatch.setattr(AsyncZeroBucket, "get_stream", aboom)


async def _body(response) -> bytes:
    return b"".join([chunk async for chunk in response.streaming_content])


# ---- sync view -------------------------------------------------------------


def test_a_200_carries_etag_cache_control_and_nosniff(zb_client, jpeg_bytes):
    name, etag = _save(jpeg_bytes)
    response = Client().get(f"/zerobucket-images/{name}/")
    assert response.status_code == 200
    assert response["ETag"] == etag
    assert response["Cache-Control"] == "private, no-cache"
    assert response["X-Content-Type-Options"] == "nosniff"
    assert b"".join(response.streaming_content) == jpeg_bytes


def test_a_matching_if_none_match_is_a_304_that_reads_no_bytes(
    zb_client, jpeg_bytes, no_bytes_read
):
    name, etag = _save(jpeg_bytes)
    response = Client().get(f"/zerobucket-images/{name}/", headers={"If-None-Match": etag})
    assert response.status_code == 304
    assert response.content == b""
    assert response["ETag"] == etag
    assert response["Cache-Control"] == "private, no-cache"


@pytest.mark.parametrize(
    "build_header",
    [lambda etag: "*", lambda etag: f"W/{etag}", lambda etag: f'"nope", {etag}'],
    ids=["star", "weak", "in a list"],
)
def test_the_other_forms_of_a_matching_if_none_match(
    zb_client, jpeg_bytes, no_bytes_read, build_header
):
    name, etag = _save(jpeg_bytes)
    response = Client().get(
        f"/zerobucket-images/{name}/", headers={"If-None-Match": build_header(etag)}
    )
    assert response.status_code == 304


def test_a_different_etag_gets_the_image(zb_client, jpeg_bytes):
    name, _ = _save(jpeg_bytes)
    response = Client().get(f"/zerobucket-images/{name}/", headers={"If-None-Match": '"stale"'})
    assert response.status_code == 200
    assert b"".join(response.streaming_content) == jpeg_bytes


def test_a_failed_if_match_is_a_412(zb_client, jpeg_bytes, no_bytes_read):
    name, _ = _save(jpeg_bytes)
    response = Client().get(f"/zerobucket-images/{name}/", headers={"If-Match": '"stale"'})
    assert response.status_code == 412


def test_a_range_request_gets_the_whole_image_with_a_200(zb_client, jpeg_bytes):
    """Byte ranges are not supported, and HTTP lets a server ignore Range."""
    name, _ = _save(jpeg_bytes)
    response = Client().get(f"/zerobucket-images/{name}/", headers={"Range": "bytes=0-9"})
    assert response.status_code == 200
    assert "Content-Range" not in response
    assert b"".join(response.streaming_content) == jpeg_bytes


def test_a_missing_image_is_still_a_404_with_no_etag(zb_client):
    response = Client().get(f"/zerobucket-images/{MISSING}/", headers={"If-None-Match": "*"})
    assert response.status_code == 404
    assert "ETag" not in response


def test_cache_control_can_be_changed_or_switched_off(zb_client, jpeg_bytes):
    name, etag = _save(jpeg_bytes)
    request = RequestFactory().get(f"/zerobucket-images/{name}/")
    response = ServeImageView.as_view(cache_control="public, max-age=3600")(request, image_id=name)
    assert response["Cache-Control"] == "public, max-age=3600"
    response = ServeImageView.as_view(cache_control="")(request, image_id=name)
    assert "Cache-Control" not in response
    assert response["ETag"] == etag


# ---- async view, under ASGI and under WSGI ------------------------------------


async def test_the_async_view_sends_the_same_headers_over_asgi(zb_client, jpeg_bytes):
    name, etag = _save(jpeg_bytes)
    try:
        request = AsyncRequestFactory().get(f"/zerobucket-images/{name}/")
        response = await AsyncServeImageView.as_view()(request, image_id=name)
        assert response.status_code == 200
        assert response["ETag"] == etag
        assert response["Cache-Control"] == "private, no-cache"
        assert response["X-Content-Type-Options"] == "nosniff"
        assert await _body(response) == jpeg_bytes
    finally:
        await _storage().aclose()


async def test_the_async_view_answers_a_matching_etag_with_304_and_reads_no_bytes(
    zb_client, jpeg_bytes, no_bytes_read
):
    name, etag = _save(jpeg_bytes)
    try:
        request = AsyncRequestFactory().get(
            f"/zerobucket-images/{name}/", headers={"If-None-Match": etag}
        )
        response = await AsyncServeImageView.as_view(cache_control="public, max-age=60")(
            request, image_id=name
        )
        assert response.status_code == 304
        assert response.content == b""
        assert response["ETag"] == etag
        assert response["Cache-Control"] == "public, max-age=60"
    finally:
        await _storage().aclose()


async def test_the_wsgi_fallback_of_the_async_view_keeps_the_same_cache_control(
    zb_client, jpeg_bytes
):
    """Under WSGI the async view serves with the sync client; the setting must survive that."""
    name, etag = _save(jpeg_bytes)
    request = RequestFactory().get(f"/zerobucket-images/{name}/", headers={"If-None-Match": '"x"'})
    response = await AsyncServeImageView.as_view(cache_control="public, max-age=60")(
        request, image_id=name
    )
    assert response.status_code == 200
    assert response["ETag"] == etag
    assert response["Cache-Control"] == "public, max-age=60"
    assert b"".join(response.streaming_content) == jpeg_bytes
