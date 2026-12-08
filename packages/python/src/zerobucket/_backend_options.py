"""The options ZeroBucket / AsyncZeroBucket only use to BUILD a backend from `database_url`.

With `backend=` the client uses the backend it was given and builds nothing, so these options had
no effect and were silently dropped: `ZeroBucket(backend=b, dedup=True)` looked like it turned
dedup on and did not. From 0.39.0 that is an error instead, so a misplaced option is noticed the
first time the code runs and not the first time it matters.

An option still at its default is fine (it asks for nothing); one set to anything else is rejected.
`max_bytes`, `max_pixels`, `allowed_formats`, `before_get` and `before_put` are not here: the
client itself applies those, with any backend.
"""

from __future__ import annotations

# name -> the constructor default. Keep in step with both clients' signatures; a test compares them.
BACKEND_OPTION_DEFAULTS: dict[str, object] = {
    "max_retries": 3,
    "retry_base_delay": 0.1,
    "dedup": False,
    "pool_min_size": 1,
    "pool_max_size": 5,
    "pool_timeout": 10,
    "auto_migrate": True,
    "on_operation": None,
    "object_storage": None,
}


def reject_options_given_with_a_backend(
    client: str, database_url: str | None, **options: object
) -> None:
    """Raise ValueError when `backend=` was given together with `database_url` or with an option
    that only configures a backend built from `database_url`."""
    if database_url is not None:
        raise ValueError(
            f"{client} was given both database_url and backend=. They are two ways to choose the "
            "storage backend: pass one of them."
        )
    ignored = [name for name, value in options.items() if value != BACKEND_OPTION_DEFAULTS[name]]
    if ignored:
        raise ValueError(
            f"{client} was given backend=, so {', '.join(sorted(ignored))} would have no effect: "
            "they only configure the backend that is built from database_url. Pass them to the "
            "backend's own constructor instead, for example SQLiteBackend(path, dedup=True)."
        )
