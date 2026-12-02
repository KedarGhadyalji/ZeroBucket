"""A real Django model, used to prove ZeroBucketStorage works through
Django's actual ORM/FileField machinery -- not just called directly.
"""

from __future__ import annotations

from django.db import models

from django_zerobucket.storage import ZeroBucketStorage


class Product(models.Model):
    name = models.CharField(max_length=100)
    photo = models.ImageField(storage=ZeroBucketStorage, upload_to="ignored")

    class Meta:
        app_label = "testapp"


def attachment_storage():
    """A storage that is NOT ZeroBucket, to prove cleanup and the admin action never touch it."""
    import tempfile

    from django.core.files.storage import FileSystemStorage

    return FileSystemStorage(
        location=tempfile.gettempdir() + "/zerobucket-django-test-attachments"
    )


class Album(models.Model):
    """Two optional ZeroBucket image fields and one file on another storage."""

    title = models.CharField(max_length=100)
    product = models.ForeignKey(
        Product, null=True, blank=True, on_delete=models.CASCADE, related_name="albums"
    )
    cover = models.ImageField(
        storage=ZeroBucketStorage, upload_to="ignored", blank=True
    )
    banner = models.ImageField(
        storage=ZeroBucketStorage, upload_to="ignored", blank=True
    )
    attachment = models.FileField(storage=attachment_storage, upload_to="a", blank=True)

    class Meta:
        app_label = "testapp"
