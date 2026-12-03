# Security Policy

## Reporting a vulnerability

Please do not open a public GitHub issue for security vulnerabilities.
Instead, email the maintainers (address TBD once the repository is
published) with a description of the issue and reproduction steps.

## Scope

ZeroBucket treats all uploaded images as untrusted input. Areas of
particular interest for security review:

- Image parsing (decompression bombs, malformed files, parser
  vulnerabilities in Pillow itself)
- SQL query construction (all queries must remain parameterized --
  see `packages/python/src/zerobucket/adapters/postgres.py`)
- Size and pixel-count limits (`validation.py`)
- MIME/format trust (must be derived from content, never from filename
  or client-supplied headers)

## Supported versions

Pre-1.0: only the latest released version receives security fixes.
# Security Policy

## Reporting a vulnerability

Please do not open a public GitHub issue for a security vulnerability. Report it privately in either of these ways:

1. **GitHub private vulnerability reporting** (preferred): open the repository's **Security** tab and choose
   **Report a vulnerability**, or go straight to
   <https://github.com/KedarGhadyalji/ZeroBucket/security/advisories/new>.
2. **Email** [kedarghadyalji@gmail.com](mailto:kedarghadyalji@gmail.com) with a subject starting `ZeroBucket security:`.

Please include:

- which package is affected (`zerobucket` on PyPI, `zerobucket` on npm, or `django-zerobucket`) and its version
- what the problem is and what an attacker could do with it
- steps or a small program that reproduces it
- a suggested fix, if you have one

## What to expect

ZeroBucket is maintained by one person, so these are targets, not guarantees:

- an acknowledgement within 7 days
- an assessment (confirmed, needs more information, or not a vulnerability) within 14 days
- updates at least every 14 days until the issue is fixed

Fixes are released first, then disclosed. For a confirmed vulnerability the maintainer will publish a GitHub security advisory with the
affected and fixed versions, and request a CVE where one is warranted. You will be credited in the advisory unless you ask not to be.
Please keep the details private until the fix is out, and for no more than 90 days from your report.

## Scope

ZeroBucket treats all uploaded images as untrusted input. Areas of particular interest for security review:

- Image parsing (decompression bombs, malformed files, parser vulnerabilities in Pillow itself)
- SQL query construction (all queries must remain parameterized -- see `packages/python/src/zerobucket/adapters/postgres.py`)
- Size and pixel-count limits (`validation.py`)
- MIME/format trust (must be derived from content, never from filename or client-supplied headers)
- Anything that lets one caller read, change or delete another caller's images, including through the Django serving views

Generally out of scope:

- Vulnerabilities in a dependency (Pillow, sharp, libheif, a database driver, boto3 and so on) that ZeroBucket does not make worse.
  Please report those to the dependency. If ZeroBucket's use of it makes the problem reachable, do tell us.
- Problems that need an attacker who already controls your database, your server or your application code.
- Weaknesses in the sample code under `examples/`, which is for illustration. Reports are still welcome and will be fixed as bugs.

## Supported versions

Pre-1.0: only the latest released version of each package receives security fixes. After 1.0.0 the latest 1.x release will receive
them, and this section will say if older lines are supported too.
