"""0.4.0: the import paths 1.0.0 freezes, each with an explicit `__all__`.

Anything not listed here is internal, even if it can be imported. These tests fail the moment a
documented name is renamed, moved or dropped by accident.
"""

from __future__ import annotations

import importlib

import pytest

import django_zerobucket

PUBLIC = {
    "django_zerobucket": ["ZeroBucketStorage"],
    "django_zerobucket.storage": ["ZeroBucketStorage", "aclose_async_clients"],
    "django_zerobucket.views": ["ServeImageView", "AsyncServeImageView"],
    "django_zerobucket.admin": ["tier_selected_images"],
    "django_zerobucket.signals": ["connect_cleanup", "disconnect_cleanup"],
    "django_zerobucket.apps": ["DjangoZerobucketConfig"],
}


@pytest.mark.parametrize("module", sorted(PUBLIC))
def test_the_documented_names_are_exactly_what_the_module_declares_public(module):
    mod = importlib.import_module(module)
    assert sorted(mod.__all__) == sorted(PUBLIC[module])
    assert [n for n in mod.__all__ if not hasattr(mod, n)] == []


@pytest.mark.parametrize("module", ["django_zerobucket.urls", "django_zerobucket.urls_async"])
def test_both_url_modules_expose_the_namespace_the_storage_reverses(module):
    mod = importlib.import_module(module)
    assert mod.app_name == "django_zerobucket"
    assert mod.urlpatterns


def test_the_version_is_a_plain_string():
    assert django_zerobucket.__version__ == "1.0.0rc1"
