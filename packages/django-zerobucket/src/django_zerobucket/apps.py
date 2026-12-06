from django.apps import AppConfig

__all__ = ["DjangoZerobucketConfig"]


class DjangoZerobucketConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "django_zerobucket"
    verbose_name = "ZeroBucket"
