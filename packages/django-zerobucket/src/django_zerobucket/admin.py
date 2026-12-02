"""Django admin action: move the selected objects' images into object storage.

    # myapp/admin.py
    from django.contrib import admin
    from django_zerobucket.admin import tier_selected_images

    @admin.register(Product)
    class ProductAdmin(admin.ModelAdmin):
        actions = [tier_selected_images]

The action finds the model's ZeroBucket-backed image fields by itself. To limit it to some of them,
set `zerobucket_fields = ("photo",)` on the ModelAdmin. It needs `object_storage=` in the storage's
OPTIONS (see the README); without it the action says so and changes nothing.

Each image is tiered in its own transaction by the core library (the upload happens inside the same
transaction as the row update, so a failed upload leaves that image untouched), and reads, urls and
deletes keep working afterwards. Only users with the change permission for the model see the action.

One click processes at most `ZEROBUCKET_ADMIN_TIER_LIMIT` objects (default 100; set it to None for
no limit), because an admin request that uploads hundreds of images can run for minutes and time
out. For a large backfill use `manage.py zerobucket_tier --all`, which is built for that.
"""

from __future__ import annotations

from django.conf import settings
from django.contrib import admin, messages
from django.core.exceptions import ImproperlyConfigured
from zerobucket import ImageNotFoundError, StorageError

from ._fields import field_file_name, zerobucket_file_fields

DEFAULT_LIMIT = 100


def _configured_for_tiering(storage) -> bool:
    options = storage._options  # noqa: SLF001 -- our own class
    # A custom `backend=` carries its own object_storage; trust it and let the call report problems.
    return "object_storage" in options or "backend" in options


@admin.action(
    description="Move selected images to object storage",
    permissions=["change"],
)
def tier_selected_images(modeladmin, request, queryset):
    model = queryset.model
    say = modeladmin.message_user
    try:
        fields = zerobucket_file_fields(
            model, getattr(modeladmin, "zerobucket_fields", None)
        )
    except ImproperlyConfigured as exc:
        say(request, str(exc), messages.ERROR)
        return
    if not fields:
        say(
            request,
            f"{model._meta.label} has no image fields stored in ZeroBucket.",
            messages.ERROR,
        )
        return
    for storage in {id(f.storage): f.storage for f in fields}.values():
        if not _configured_for_tiering(storage):
            say(
                request,
                "Tiering is not set up: this model's ZeroBucketStorage has no object_storage in "
                "its OPTIONS. Nothing was changed.",
                messages.ERROR,
            )
            return

    limit = getattr(settings, "ZEROBUCKET_ADMIN_TIER_LIMIT", DEFAULT_LIMIT)
    total = queryset.count()
    objects = queryset if limit is None else queryset[:limit]

    tiered = already = missing = looked_at = 0
    failures: list[str] = []
    seen: set[tuple[int, str]] = set()
    for obj in objects:
        for field in fields:
            name = field_file_name(obj, field)
            if not name or (id(field.storage), name) in seen:
                continue
            seen.add((id(field.storage), name))
            looked_at += 1
            try:
                if field.storage.tier_to_object_storage(name):
                    tiered += 1
                else:
                    already += 1
            except ImageNotFoundError:
                missing += 1
            except StorageError as exc:
                failures.append(str(exc))

    if looked_at == 0:
        say(
            request, "None of the selected objects has an image to move.", messages.INFO
        )
        return

    parts = []
    if tiered:
        parts.append(f"Moved {tiered} image(s) to object storage.")
    if already:
        parts.append(f"{already} already in object storage.")
    if missing:
        parts.append(f"{missing} not found in ZeroBucket.")
    if failures:
        parts.append(f"{len(failures)} failed (first error: {failures[0][:200]}).")
    if limit is not None and total > limit:
        parts.append(
            f"Only the first {limit} of {total} selected objects were processed "
            "(ZEROBUCKET_ADMIN_TIER_LIMIT); run it again for the rest, or use "
            "`manage.py zerobucket_tier --all` for a large backfill."
        )
    if failures and not (tiered or already):
        level = messages.ERROR
    elif failures or missing or (limit is not None and total > limit):
        level = messages.WARNING
    else:
        level = messages.SUCCESS
    say(request, " ".join(parts), level)
