"""Opt-in cleanup of stored images when a model instance is deleted or its image is replaced.

Django never deletes a storage file for you (not for any Storage backend), so by default an image
outlives the row that pointed at it. Turn cleanup on, per model, from your app's `ready()`:

    # myapp/apps.py
    class MyAppConfig(AppConfig):
        def ready(self):
            from django_zerobucket.signals import connect_cleanup
            from .models import Product
            connect_cleanup(Product)

By default it manages every ZeroBucket-backed FileField/ImageField of the model, and does two
things:

  * delete:  when an instance is deleted (instance.delete(), a QuerySet.delete(), a cascade), its
             images are deleted from ZeroBucket (and from object storage too, if they were tiered).
  * replace: when you save an instance with a different image in a field, the previous image is
             deleted. This costs one extra query per save (it has to read the old value).

Deliberate safety choices, because this deletes data:

  * Nothing is deleted until the database transaction commits (transaction.on_commit), so a rolled
    back delete or save never loses an image whose row still exists.
  * An image that another row of the same model still points at is kept (two rows can share one
    image, for example a copied instance). That check is on the same model and field only: if you
    point other models at the same image id, do not enable cleanup, or the other model loses it.
  * Only fields on a ZeroBucketStorage are ever touched, never a field on another storage.
  * A failed deletion is logged (logger "django_zerobucket") and never raises: by then the database
    change has been committed, and an orphaned image is better than an error that hides that.

What signals cannot see: QuerySet.update(), bulk_update() and raw SQL change rows without sending
save signals, so replacing an image that way leaves the old one behind. Deleting via
QuerySet.delete() does work, because Django sends the signal per instance once a listener exists.
"""

from __future__ import annotations

import logging
from functools import partial

from django.db import models, transaction
from django.db.models.signals import post_delete, post_save, pre_save

from ._fields import field_file_name, zerobucket_file_fields

logger = logging.getLogger("django_zerobucket")

_OLD_ATTR = "_zerobucket_cleanup_old_files"


def _uid(model: type[models.Model], kind: str) -> str:
    return f"django_zerobucket.cleanup.{model._meta.label_lower}.{kind}"


def _delete_now(
    model, field, name: str, using: str | None, check_references: bool
) -> None:
    """Runs after commit. Never raises."""
    try:
        if check_references and (
            model._default_manager.using(using).filter(**{field.name: name}).exists()
        ):
            return
        field.storage.delete(name)
    except Exception:  # noqa: BLE001 -- see the module docstring
        logger.exception(
            "django_zerobucket cleanup could not delete image %r of %s.%s",
            name,
            model._meta.label,
            field.name,
        )


def _schedule(
    model, field, name: str, using: str | None, check_references: bool
) -> None:
    transaction.on_commit(
        partial(_delete_now, model, field, name, using, check_references), using=using
    )


def connect_cleanup(
    model: type[models.Model],
    fields=None,
    *,
    delete: bool = True,
    replace: bool = True,
    check_references: bool = True,
) -> None:
    """Turns on image cleanup for `model` (see the module docstring).

    fields: names of the FileField/ImageField fields to manage, or None for every ZeroBucket-backed
        one. Naming a field that does not exist or is not on a ZeroBucketStorage raises
        ImproperlyConfigured. Fields are looked up when this is called, so call it from `ready()`
        after your models are loaded.
    delete / replace: switch either half off. With both off nothing is connected.
    check_references: keep an image that another row of this model still uses (default). Turning it
        off saves one query per image but deletes shared images out from under the other rows.

    Calling it again for the same model replaces the earlier connection, it does not stack.
    """
    disconnect_cleanup(model)
    managed = zerobucket_file_fields(model, fields)
    if not managed:
        return

    if delete:

        def on_post_delete(sender, instance, using=None, **kwargs):
            for field in managed:
                name = field_file_name(instance, field)
                if name:
                    _schedule(model, field, name, using, check_references)

        post_delete.connect(
            on_post_delete, sender=model, weak=False, dispatch_uid=_uid(model, "delete")
        )

    if replace:

        def on_pre_save(
            sender, instance, raw=False, using=None, update_fields=None, **kwargs
        ):
            instance.__dict__.pop(_OLD_ATTR, None)
            if raw or instance._state.adding or instance.pk is None:
                return
            watched = [
                f
                for f in managed
                if update_fields is None
                or f.name in update_fields
                or f.attname in update_fields
            ]
            if not watched:
                return
            row = (
                model._default_manager.using(using)
                .filter(pk=instance.pk)
                .values_list(*[f.name for f in watched])
                .first()
            )
            if row is not None:
                instance.__dict__[_OLD_ATTR] = {
                    f.name: old for f, old in zip(watched, row, strict=True)
                }

        def on_post_save(sender, instance, created=False, using=None, **kwargs):
            old = instance.__dict__.pop(_OLD_ATTR, None)
            if not old:
                return
            for field in managed:
                old_name = old.get(field.name)
                if old_name and old_name != field_file_name(instance, field):
                    _schedule(model, field, old_name, using, check_references)

        pre_save.connect(
            on_pre_save, sender=model, weak=False, dispatch_uid=_uid(model, "pre_save")
        )
        post_save.connect(
            on_post_save,
            sender=model,
            weak=False,
            dispatch_uid=_uid(model, "post_save"),
        )


def disconnect_cleanup(model: type[models.Model]) -> None:
    """Undoes connect_cleanup() for `model`. Safe to call when nothing is connected."""
    post_delete.disconnect(sender=model, dispatch_uid=_uid(model, "delete"))
    pre_save.disconnect(sender=model, dispatch_uid=_uid(model, "pre_save"))
    post_save.disconnect(sender=model, dispatch_uid=_uid(model, "post_save"))
