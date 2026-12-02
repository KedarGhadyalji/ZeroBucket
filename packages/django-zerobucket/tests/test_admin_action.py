"""Tests for django_zerobucket.admin.tier_selected_images.

The action is called directly with a stand-in ModelAdmin that records the messages it is asked to
show, against a real PostgreSQL and a moto S3. One test runs it through a real ModelAdmin's action
machinery.
"""

from __future__ import annotations

import io

import pytest
from django.contrib import admin, messages
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from moto import mock_aws
from PIL import Image as PILImage
from zerobucket import ObjectStorage

from django_zerobucket.admin import tier_selected_images
from django_zerobucket.storage import ZeroBucketStorage
from tests.django_settings import ZEROBUCKET_DATABASE_URL
from tests.testapp.models import Album, Product

pytestmark = pytest.mark.django_db


class FakeAdmin:
    """Records message_user() calls instead of needing the messages framework."""

    def __init__(self, **attrs):
        self.sent: list[tuple[int, str]] = []
        for key, value in attrs.items():
            setattr(self, key, value)

    def message_user(self, request, message, level=messages.INFO, *args, **kwargs):
        self.sent.append((level, message))

    @property
    def last(self) -> tuple[int, str]:
        return self.sent[-1]


def _jpeg(color=(30, 60, 90)) -> bytes:
    buf = io.BytesIO()
    PILImage.new("RGB", (60, 40), color=color).save(buf, format="JPEG")
    return buf.getvalue()


def _product(name="p", color=(30, 60, 90)) -> Product:
    p = Product(name=name, photo=ContentFile(_jpeg(color), name=f"{name}.jpg"))
    p.save()
    return p


@pytest.fixture
def tiering(monkeypatch):
    """A ZeroBucketStorage with a moto-backed object_storage, on every ZeroBucket test field."""
    with mock_aws():
        import boto3

        bucket = "zerobucket-django-admin-test"
        boto3.client("s3", region_name="us-east-1").create_bucket(Bucket=bucket)
        object_storage = ObjectStorage(bucket, region_name="us-east-1")
        storage = ZeroBucketStorage(
            database_url=ZEROBUCKET_DATABASE_URL, object_storage=object_storage
        )
        for model, names in ((Product, ["photo"]), (Album, ["cover", "banner"])):
            for name in names:
                monkeypatch.setattr(model._meta.get_field(name), "storage", storage)
        yield storage, object_storage


# ---- the happy path ----------------------------------------------------------


def test_tiers_every_selected_image_and_reports_the_count(tiering, zb_client):
    storage, object_storage = tiering
    products = [_product(f"p{i}", (i * 30, 40, 90)) for i in range(3)]
    ma = FakeAdmin()
    tier_selected_images(ma, None, Product.objects.all())
    assert ma.last == (messages.SUCCESS, "Moved 3 image(s) to object storage.")
    for p in products:
        assert object_storage.exists(p.photo.name)
        assert storage.open(p.photo.name).read()  # still readable, transparently


def test_running_it_again_reports_them_as_already_tiered(tiering, zb_client):
    _product("a")
    _product("b", (9, 9, 9))
    tier_selected_images(FakeAdmin(), None, Product.objects.all())
    ma = FakeAdmin()
    tier_selected_images(ma, None, Product.objects.all())
    assert ma.last == (messages.SUCCESS, "2 already in object storage.")


def test_all_the_models_zerobucket_fields_are_tiered_and_other_storages_are_not(
    tiering, zb_client
):
    _storage, object_storage = tiering
    a = Album(
        title="a",
        cover=ContentFile(_jpeg((1, 2, 3)), name="c.jpg"),
        banner=ContentFile(_jpeg((9, 8, 7)), name="b.jpg"),
        attachment=ContentFile(b"hello", name="note.txt"),
    )
    a.save()
    ma = FakeAdmin()
    tier_selected_images(ma, None, Album.objects.all())
    assert ma.last == (messages.SUCCESS, "Moved 2 image(s) to object storage.")
    assert object_storage.exists(a.cover.name) and object_storage.exists(a.banner.name)
    assert not object_storage.exists(
        a.attachment.name
    )  # a plain file is none of our business


def test_zerobucket_fields_on_the_modeladmin_limits_which_fields_are_tiered(
    tiering, zb_client
):
    _storage, object_storage = tiering
    a = Album(
        title="a",
        cover=ContentFile(_jpeg((1, 2, 3)), name="c.jpg"),
        banner=ContentFile(_jpeg((9, 8, 7)), name="b.jpg"),
    )
    a.save()
    ma = FakeAdmin(zerobucket_fields=("cover",))
    tier_selected_images(ma, None, Album.objects.all())
    assert ma.last == (messages.SUCCESS, "Moved 1 image(s) to object storage.")
    assert object_storage.exists(a.cover.name)
    assert not object_storage.exists(a.banner.name)


def test_an_image_shared_by_two_rows_is_moved_once(tiering, zb_client):
    first = _product("first")
    Product.objects.create(name="copy", photo=first.photo.name)
    ma = FakeAdmin()
    tier_selected_images(ma, None, Product.objects.all())
    assert ma.last == (messages.SUCCESS, "Moved 1 image(s) to object storage.")


def test_objects_without_an_image_are_skipped(tiering, zb_client):
    Album.objects.create(title="no images")
    ma = FakeAdmin()
    tier_selected_images(ma, None, Album.objects.all())
    assert ma.last == (
        messages.INFO,
        "None of the selected objects has an image to move.",
    )


# ---- the per-click limit -----------------------------------------------------


def test_only_the_limit_is_processed_and_the_rest_is_explained(
    tiering, zb_client, settings
):
    settings.ZEROBUCKET_ADMIN_TIER_LIMIT = 2
    for i in range(5):
        _product(f"p{i}", (i * 20, 40, 90))
    ma = FakeAdmin()
    tier_selected_images(ma, None, Product.objects.order_by("pk"))
    level, text = ma.last
    assert level == messages.WARNING
    assert text.startswith("Moved 2 image(s) to object storage.")
    assert "Only the first 2 of 5 selected objects were processed" in text
    assert "zerobucket_tier --all" in text


def test_a_limit_of_none_processes_everything(tiering, zb_client, settings):
    settings.ZEROBUCKET_ADMIN_TIER_LIMIT = None
    for i in range(5):
        _product(f"p{i}", (i * 20, 40, 90))
    ma = FakeAdmin()
    tier_selected_images(ma, None, Product.objects.all())
    assert ma.last == (messages.SUCCESS, "Moved 5 image(s) to object storage.")


def test_without_the_setting_the_modules_default_limit_applies(
    tiering, zb_client, settings, monkeypatch
):
    if hasattr(settings, "ZEROBUCKET_ADMIN_TIER_LIMIT"):
        del settings.ZEROBUCKET_ADMIN_TIER_LIMIT
    from django_zerobucket import admin as admin_module

    assert admin_module.DEFAULT_LIMIT == 100
    monkeypatch.setattr(admin_module, "DEFAULT_LIMIT", 1)
    _product("a")
    _product("b", (9, 9, 9))
    ma = FakeAdmin()
    tier_selected_images(ma, None, Product.objects.order_by("pk"))
    assert "Only the first 1 of 2 selected objects were processed" in ma.last[1]


# ---- problems ------------------------------------------------------------------


def test_without_object_storage_configured_it_says_so_and_changes_nothing(zb_client):
    p = _product()  # Product's own storage has no object_storage in its OPTIONS
    ma = FakeAdmin()
    tier_selected_images(ma, None, Product.objects.all())
    level, text = ma.last
    assert level == messages.ERROR
    assert "no object_storage" in text and "Nothing was changed" in text
    assert zb_client.exists(p.photo.name)


def test_an_image_missing_from_zerobucket_is_counted_not_fatal(tiering, zb_client):
    _storage, object_storage = tiering
    gone = _product("gone", (5, 5, 5))
    kept = _product("kept", (200, 100, 50))
    zb_client.delete(gone.photo.name)
    ma = FakeAdmin()
    tier_selected_images(ma, None, Product.objects.all())
    level, text = ma.last
    assert level == messages.WARNING
    assert "Moved 1 image(s)" in text and "1 not found in ZeroBucket" in text
    assert object_storage.exists(kept.photo.name)


def test_failed_uploads_are_counted_with_the_first_error_and_the_rest_still_run(
    tiering, zb_client, monkeypatch
):
    _storage, object_storage = tiering
    bad = _product("bad", (1, 1, 1))
    good = _product("good", (250, 250, 250))
    real_upload = object_storage.upload

    def flaky(key, data, *, mime_type):
        if key == bad.photo.name:
            raise RuntimeError("s3 is down")
        return real_upload(key, data, mime_type=mime_type)

    monkeypatch.setattr(object_storage, "upload", flaky)
    ma = FakeAdmin()
    tier_selected_images(ma, None, Product.objects.all())
    level, text = ma.last
    assert level == messages.WARNING
    assert "Moved 1 image(s)" in text
    assert "1 failed (first error:" in text and "s3 is down" in text
    assert object_storage.exists(good.photo.name)


def test_when_everything_fails_the_message_is_an_error(tiering, zb_client, monkeypatch):
    _storage, object_storage = tiering
    _product()

    def broken(key, data, *, mime_type):
        raise RuntimeError("s3 is down")

    monkeypatch.setattr(object_storage, "upload", broken)
    ma = FakeAdmin()
    tier_selected_images(ma, None, Product.objects.all())
    assert ma.last[0] == messages.ERROR
    assert "1 failed" in ma.last[1]


def test_a_model_without_zerobucket_fields_is_refused(tiering):
    User.objects.create_user("someone")
    ma = FakeAdmin()
    tier_selected_images(ma, None, User.objects.all())
    assert ma.last[0] == messages.ERROR
    assert "has no image fields stored in ZeroBucket" in ma.last[1]


def test_a_bad_zerobucket_fields_setting_is_reported_not_raised(tiering):
    ma = FakeAdmin(zerobucket_fields=("attachment",))
    tier_selected_images(ma, None, Album.objects.all())
    assert ma.last[0] == messages.ERROR
    assert "does not use ZeroBucketStorage" in ma.last[1]


# ---- as a real admin action --------------------------------------------------------


def test_only_users_with_change_permission_are_offered_the_action(rf):
    class ProductAdmin(admin.ModelAdmin):
        actions = [tier_selected_images]

    model_admin = ProductAdmin(Product, admin.AdminSite())
    assert tier_selected_images.allowed_permissions == ["change"]

    superuser = User.objects.create_superuser("root", "r@example.com", "pw")
    plain = User.objects.create_user("plain")

    request = rf.get("/")
    request.user = superuser
    assert "tier_selected_images" in model_admin.get_actions(request)

    request = rf.get("/")
    request.user = plain
    assert "tier_selected_images" not in model_admin.get_actions(request)
