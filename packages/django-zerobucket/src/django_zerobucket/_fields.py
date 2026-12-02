"""Which model fields are backed by ZeroBucket. Shared by the cleanup signals (signals.py) and the
admin action (admin.py), so both agree on exactly which fields they may touch."""

from __future__ import annotations

from django.core.exceptions import FieldDoesNotExist, ImproperlyConfigured
from django.db import models

from .storage import ZeroBucketStorage


def zerobucket_file_fields(
    model: type[models.Model], names=None
) -> list[models.FileField]:
    """The FileFields (ImageField included) of `model` whose storage is a ZeroBucketStorage.

    `names=None` finds all of them. With `names`, each must exist on the model and use a
    ZeroBucketStorage, otherwise ImproperlyConfigured is raised: a typo or a field on another
    storage fails loudly when you configure it, instead of silently doing nothing (or, worse,
    being asked to delete files that ZeroBucket does not own)."""
    if names is None:
        return [
            f
            for f in model._meta.get_fields()
            if isinstance(f, models.FileField)
            and isinstance(f.storage, ZeroBucketStorage)
        ]
    found = []
    for name in names:
        try:
            field = model._meta.get_field(name)
        except FieldDoesNotExist:
            raise ImproperlyConfigured(
                f"{model._meta.label} has no field named {name!r}."
            ) from None
        if not isinstance(field, models.FileField):
            raise ImproperlyConfigured(
                f"{model._meta.label}.{name} is not a FileField or ImageField."
            )
        if not isinstance(field.storage, ZeroBucketStorage):
            raise ImproperlyConfigured(
                f"{model._meta.label}.{name} does not use ZeroBucketStorage, so django_zerobucket "
                "will not manage its files."
            )
        found.append(field)
    return found


def field_file_name(instance: models.Model, field: models.FileField) -> str | None:
    """The stored image id a field holds on `instance` (None when the field is empty)."""
    value = getattr(instance, field.name)
    return value.name if value else None
