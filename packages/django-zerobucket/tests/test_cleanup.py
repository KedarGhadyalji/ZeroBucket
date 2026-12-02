"""Tests for django_zerobucket.signals: connect_cleanup() / disconnect_cleanup().

Cleanup runs through transaction.on_commit, so most tests collect the callbacks with pytest-django's
`django_capture_on_commit_callbacks` and say explicitly whether they are executed.
"""

from __future__ import annotations

import io
import json
import logging

import pytest
from django.core import serializers
from django.core.exceptions import ImproperlyConfigured
from django.core.files.base import ContentFile
from django.db import transaction
from moto import mock_aws
from PIL import Image as PILImage
from zerobucket import ObjectStorage

from django_zerobucket.signals import connect_cleanup, disconnect_cleanup
from django_zerobucket.storage import ZeroBucketStorage
from tests.django_settings import ZEROBUCKET_DATABASE_URL
from tests.testapp.models import Album, Product

pytestmark = pytest.mark.django_db


def _jpeg(color=(30, 60, 90)) -> bytes:
    buf = io.BytesIO()
    PILImage.new("RGB", (60, 40), color=color).save(buf, format="JPEG")
    return buf.getvalue()


@pytest.fixture
def cleanup():
    """Cleanup connected for both test models; disconnected afterwards (signals are global)."""
    connect_cleanup(Product)
    connect_cleanup(Album)
    yield
    disconnect_cleanup(Product)
    disconnect_cleanup(Album)


def _product(name="p", color=(30, 60, 90)) -> Product:
    p = Product(name=name, photo=ContentFile(_jpeg(color), name=f"{name}.jpg"))
    p.save()
    return p


# ---- delete -----------------------------------------------------------------


def test_deleting_an_instance_deletes_its_image_after_commit(
    cleanup, zb_client, django_capture_on_commit_callbacks
):
    p = _product()
    image_id = p.photo.name
    assert zb_client.exists(image_id)
    with django_capture_on_commit_callbacks(execute=True):
        p.delete()
    assert not zb_client.exists(image_id)


def test_nothing_is_deleted_until_the_transaction_commits(
    cleanup, zb_client, django_capture_on_commit_callbacks
):
    p = _product()
    image_id = p.photo.name
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        p.delete()
    assert len(callbacks) == 1
    assert zb_client.exists(image_id)  # the row is gone, the image waits for the commit
    callbacks[0]()
    assert not zb_client.exists(image_id)


def test_a_rolled_back_delete_keeps_the_image(
    cleanup, zb_client, django_capture_on_commit_callbacks
):
    p = _product()
    image_id, pk = p.photo.name, p.pk  # delete() sets p.pk to None

    class Boom(Exception):
        pass

    with django_capture_on_commit_callbacks(execute=True) as callbacks:
        with pytest.raises(Boom), transaction.atomic():
            p.delete()
            raise Boom
    assert callbacks == []
    assert zb_client.exists(image_id)
    assert Product.objects.filter(pk=pk).exists()


def test_queryset_delete_cleans_up_every_instance(
    cleanup, zb_client, django_capture_on_commit_callbacks
):
    ids = [_product(f"p{i}", (i * 20, 50, 90)).photo.name for i in range(3)]
    with django_capture_on_commit_callbacks(execute=True):
        Product.objects.all().delete()
    assert not any(zb_client.exists(i) for i in ids)


def test_a_cascade_delete_cleans_up_the_related_instances_images(
    cleanup, zb_client, django_capture_on_commit_callbacks
):
    """Deleting a Product cascades to its Albums: their images go too, and the Product's own."""
    product = _product()
    album = Album(
        title="a",
        product=product,
        cover=ContentFile(_jpeg((1, 2, 3)), name="c.jpg"),
        banner=ContentFile(_jpeg((9, 8, 7)), name="b.jpg"),
    )
    album.save()
    ids = [product.photo.name, album.cover.name, album.banner.name]
    assert all(zb_client.exists(i) for i in ids)
    with django_capture_on_commit_callbacks(execute=True):
        product.delete()
    assert not Album.objects.filter(pk=album.pk).exists()
    assert not any(zb_client.exists(i) for i in ids)


def test_every_zerobucket_field_of_the_instance_is_deleted(
    cleanup, zb_client, django_capture_on_commit_callbacks
):
    a = Album(
        title="a",
        cover=ContentFile(_jpeg((1, 2, 3)), name="c.jpg"),
        banner=ContentFile(_jpeg((9, 8, 7)), name="b.jpg"),
    )
    a.save()
    cover_id, banner_id = a.cover.name, a.banner.name
    with django_capture_on_commit_callbacks(execute=True):
        a.delete()
    assert not zb_client.exists(cover_id)
    assert not zb_client.exists(banner_id)


def test_empty_fields_are_skipped(cleanup, django_capture_on_commit_callbacks):
    a = Album.objects.create(title="empty")
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        a.delete()
    assert callbacks == []


def test_an_image_another_row_still_uses_is_kept(
    cleanup, zb_client, django_capture_on_commit_callbacks
):
    first = _product("first")
    second = Product.objects.create(
        name="copy", photo=first.photo.name
    )  # same stored image
    image_id = first.photo.name
    with django_capture_on_commit_callbacks(execute=True):
        first.delete()
    assert zb_client.exists(image_id)  # still referenced by `second`
    with django_capture_on_commit_callbacks(execute=True):
        second.delete()
    assert not zb_client.exists(image_id)


def test_check_references_off_deletes_a_shared_image(
    zb_client, django_capture_on_commit_callbacks
):
    connect_cleanup(Product, check_references=False)
    try:
        first = _product("first")
        Product.objects.create(name="copy", photo=first.photo.name)
        with django_capture_on_commit_callbacks(execute=True):
            first.delete()
        assert not zb_client.exists(first.photo.name)
    finally:
        disconnect_cleanup(Product)


def test_a_failed_deletion_is_logged_and_never_raises(
    cleanup, zb_client, django_capture_on_commit_callbacks, monkeypatch, caplog
):
    p = _product()

    def broken(self, name):
        raise RuntimeError("storage is down")

    monkeypatch.setattr(ZeroBucketStorage, "delete", broken)
    with caplog.at_level(logging.ERROR, logger="django_zerobucket"):
        with django_capture_on_commit_callbacks(execute=True):
            p.delete()  # must not raise
    assert "could not delete image" in caplog.text
    assert "storage is down" in caplog.text
    assert not Product.objects.filter(pk=p.pk).exists()


def test_an_image_that_is_already_gone_from_zerobucket_is_not_an_error(
    cleanup, zb_client, django_capture_on_commit_callbacks
):
    p = _product()
    zb_client.delete(p.photo.name)
    with django_capture_on_commit_callbacks(execute=True):
        p.delete()  # nothing to delete, nothing to fail


# ---- replace ----------------------------------------------------------------


def test_replacing_the_image_deletes_the_old_one(
    cleanup, zb_client, django_capture_on_commit_callbacks
):
    p = _product(color=(10, 10, 10))
    old_id = p.photo.name
    p.photo = ContentFile(_jpeg((200, 200, 200)), name="new.jpg")
    with django_capture_on_commit_callbacks(execute=True):
        p.save()
    new_id = p.photo.name
    assert new_id != old_id
    assert not zb_client.exists(old_id)
    assert zb_client.exists(new_id)


def test_clearing_an_optional_image_deletes_it(
    cleanup, zb_client, django_capture_on_commit_callbacks
):
    a = Album(title="a", cover=ContentFile(_jpeg(), name="c.jpg"))
    a.save()
    old_id = a.cover.name
    a.cover = None
    with django_capture_on_commit_callbacks(execute=True):
        a.save()
    assert not zb_client.exists(old_id)


def test_saving_without_changing_the_image_deletes_nothing(
    cleanup, zb_client, django_capture_on_commit_callbacks
):
    p = _product()
    image_id = p.photo.name
    p.name = "renamed"
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        p.save()
    assert callbacks == []
    assert zb_client.exists(image_id)


def test_creating_an_instance_schedules_nothing(
    cleanup, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        _product()
    assert callbacks == []


def test_update_fields_that_exclude_the_image_do_not_even_read_the_old_value(
    cleanup, zb_client, django_capture_on_commit_callbacks, django_assert_num_queries
):
    p = _product()
    p.name = "renamed"
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        with django_assert_num_queries(
            1
        ):  # just the UPDATE, no "what was the old image" SELECT
            p.save(update_fields=["name"])
    assert callbacks == []


def test_a_replaced_image_that_another_row_uses_is_kept(
    cleanup, zb_client, django_capture_on_commit_callbacks
):
    first = _product("first")
    shared_id = first.photo.name
    Product.objects.create(name="copy", photo=shared_id)
    first.photo = ContentFile(_jpeg((100, 100, 100)), name="new.jpg")
    with django_capture_on_commit_callbacks(execute=True):
        first.save()
    assert zb_client.exists(shared_id)


def test_loading_fixtures_raw_does_nothing(
    cleanup, zb_client, django_capture_on_commit_callbacks
):
    """A fixture whose image differs from the row in the database: loaddata is a raw save, and
    must not delete the image the row used to have."""
    p = _product()
    old_id = p.photo.name
    records = json.loads(serializers.serialize("json", [p]))
    records[0]["fields"]["photo"] = "some-other-image-id"
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        for obj in serializers.deserialize("json", json.dumps(records)):
            obj.save()  # raw=True
    assert callbacks == []
    assert zb_client.exists(old_id)
    p.refresh_from_db()
    assert p.photo.name == "some-other-image-id"  # the fixture did load


def test_a_raw_save_of_a_loaded_instance_does_nothing(
    cleanup, zb_client, django_capture_on_commit_callbacks
):
    """The raw flag on its own: an instance read from the database (so not 'adding') saved raw, as
    a deserializer or a data migration tool may do, must not trigger cleanup."""
    p = _product()
    old_id = p.photo.name
    loaded = Product.objects.get(pk=p.pk)
    loaded.photo = "some-other-image-id"
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        loaded.save_base(raw=True)
    assert callbacks == []
    assert zb_client.exists(old_id)


def test_a_rolled_back_replace_keeps_the_old_image(
    cleanup, zb_client, django_capture_on_commit_callbacks
):
    p = _product(color=(10, 10, 10))
    old_id = p.photo.name

    class Boom(Exception):
        pass

    p.photo = ContentFile(_jpeg((200, 200, 200)), name="new.jpg")
    with django_capture_on_commit_callbacks(execute=True) as callbacks:
        with pytest.raises(Boom), transaction.atomic():
            p.save()
            raise Boom
    assert callbacks == []
    assert zb_client.exists(old_id)


# ---- configuration -----------------------------------------------------------


def test_only_the_named_fields_are_managed(
    zb_client, django_capture_on_commit_callbacks
):
    connect_cleanup(Album, fields=["cover"])
    try:
        a = Album(
            title="a",
            cover=ContentFile(_jpeg((1, 2, 3)), name="c.jpg"),
            banner=ContentFile(_jpeg((9, 8, 7)), name="b.jpg"),
        )
        a.save()
        cover_id, banner_id = a.cover.name, a.banner.name
        with django_capture_on_commit_callbacks(execute=True):
            a.delete()
        assert not zb_client.exists(cover_id)
        assert zb_client.exists(banner_id)
    finally:
        disconnect_cleanup(Album)


def test_a_file_on_another_storage_is_never_touched(
    cleanup, zb_client, django_capture_on_commit_callbacks
):
    a = Album(title="a", attachment=ContentFile(b"hello", name="note.txt"))
    a.save()
    path = a.attachment.path
    with django_capture_on_commit_callbacks(execute=True):
        a.delete()
    with open(path, "rb") as f:  # still there
        assert f.read() == b"hello"


def test_naming_a_field_that_is_not_on_zerobucket_is_refused():
    with pytest.raises(ImproperlyConfigured, match="does not use ZeroBucketStorage"):
        connect_cleanup(Album, fields=["attachment"])


def test_naming_a_missing_field_or_a_non_file_field_is_refused():
    with pytest.raises(ImproperlyConfigured, match="no field named 'nope'"):
        connect_cleanup(Album, fields=["nope"])
    with pytest.raises(ImproperlyConfigured, match="not a FileField"):
        connect_cleanup(Album, fields=["title"])


def test_connecting_twice_does_not_stack(
    zb_client, django_capture_on_commit_callbacks, monkeypatch
):
    connect_cleanup(Product)
    connect_cleanup(Product)
    try:
        calls = []
        real = ZeroBucketStorage.delete
        monkeypatch.setattr(
            ZeroBucketStorage,
            "delete",
            lambda self, name: (calls.append(name), real(self, name))[1],
        )
        p = _product()
        with django_capture_on_commit_callbacks(execute=True):
            p.delete()
        assert calls == [p.photo.name]
    finally:
        disconnect_cleanup(Product)


def test_disconnect_stops_cleanup(zb_client, django_capture_on_commit_callbacks):
    connect_cleanup(Product)
    disconnect_cleanup(Product)
    disconnect_cleanup(Product)  # safe when nothing is connected
    p = _product()
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        p.delete()
    assert callbacks == []
    assert zb_client.exists(p.photo.name)


def test_the_two_halves_can_be_switched_off_separately(
    zb_client, django_capture_on_commit_callbacks
):
    connect_cleanup(Product, replace=False)
    try:
        p = _product(color=(10, 10, 10))
        old_id = p.photo.name
        p.photo = ContentFile(_jpeg((200, 200, 200)), name="new.jpg")
        with django_capture_on_commit_callbacks(execute=True):
            p.save()
        assert zb_client.exists(old_id)  # replace is off
        with django_capture_on_commit_callbacks(execute=True):
            p.delete()
        assert not zb_client.exists(p.photo.name)  # delete is on
    finally:
        disconnect_cleanup(Product)

    connect_cleanup(Product, delete=False)
    try:
        q = _product("q")
        with django_capture_on_commit_callbacks(execute=True):
            q.delete()
        assert zb_client.exists(q.photo.name)  # delete is off
    finally:
        disconnect_cleanup(Product)


# ---- tiered images --------------------------------------------------------------


def test_deleting_a_tiered_image_also_removes_its_object_storage_copy(
    zb_client, django_capture_on_commit_callbacks, monkeypatch
):
    with mock_aws():
        import boto3

        bucket = "zerobucket-django-cleanup-test"
        boto3.client("s3", region_name="us-east-1").create_bucket(Bucket=bucket)
        object_storage = ObjectStorage(bucket, region_name="us-east-1")
        storage = ZeroBucketStorage(
            database_url=ZEROBUCKET_DATABASE_URL, object_storage=object_storage
        )
        monkeypatch.setattr(Product._meta.get_field("photo"), "storage", storage)
        connect_cleanup(Product)
        try:
            p = _product()
            image_id = p.photo.name
            assert storage.tier_to_object_storage(image_id) is True
            assert object_storage.exists(image_id)
            with django_capture_on_commit_callbacks(execute=True):
                p.delete()
            assert not object_storage.exists(image_id)
            assert not storage.exists(image_id)
        finally:
            disconnect_cleanup(Product)
