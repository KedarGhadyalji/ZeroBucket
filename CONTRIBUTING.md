# Contributing to ZeroBucket

Thanks for considering a contribution. This project intentionally stays
small -- please read the scope notes below before proposing a large
feature.

## Scope

ZeroBucket targets small applications, prototypes, and internal tools
that want to avoid standing up a separate object-storage service. It
deliberately does **not** try to compete with S3 for large-scale media
infrastructure. Features that only make sense at that scale (streaming,
CDN integration, multi-region replication) are out of scope.

## Development setup

```bash
git clone https://github.com/zerobucket/zerobucket
cd zerobucket/packages/python
pip install -e ".[dev]"
```

Integration tests need a real PostgreSQL database:

```bash
createdb zerobucket_test
export ZEROBUCKET_TEST_DATABASE_URL=postgresql://localhost/zerobucket_test
pytest
```

Unit tests (`tests/test_validation.py`, `tests/test_errors.py`) run
without a database and are skipped-safe if one isn't configured.

### npm package (`packages/typescript`)

```bash
cd packages/typescript
npm ci --ignore-scripts      # or: npm install
npm test
```

Create a `.env` at the repo root from `.env.example` and put your real database URLs in it. `npm test` reads it
automatically (and `.env.local`, and the same two files inside `packages/typescript/`), so there is nothing to `set` or
`export` in each new terminal. Things to know:

- A value in `.env` **wins over a variable already set in your shell**, because a stale one left by an old `set`/`setx` is the
  usual cause of "password authentication failed" after you change a password. The run prints what it used, with passwords
  hidden, and says when it replaced a different shell value. For one run with the shell in charge, set
  `ZEROBUCKET_IGNORE_DOTENV=1`.
- A backend whose variable is not set is **skipped, not failed**, so check the skipped count in the summary. A green run that
  skipped everything proves nothing.
- Only `ZEROBUCKET_*` and `AWS_*` keys are read. CI has no `.env` and passes its settings through the workflow environment.
- **If a test fails with an authentication error, or is skipped when it should not be, run `npm run test:env`** (in
  `packages/typescript`). It lists which `.env` files it found and how they were decoded, shows every setting with passwords
  hidden, and then really connects to PostgreSQL, MySQL/MariaDB and the S3 endpoint and prints what each one answered. Paste its
  output when asking for help.
- On Windows, create `.env` in an editor and save it as UTF-8. The loader also reads UTF-16, which PowerShell's `echo ... > .env`
  writes, and it warns if the file is really called `.env.txt` (Notepad adds that silently; turn on "File name extensions" in
  Explorer to see it).
- The Python and Django tests read the same `.env` (the `ZEROBUCKET_*` keys only; a value in `.env` wins over one set in your
  shell, as for npm). Run `pytest` without `-q` and its first lines say which keys were read (never their values). Nothing needs to be `set`
  per terminal window any more.

## Before submitting a PR

- `pytest` passes, including integration tests against a real Postgres
- `ruff check src/ tests/` is clean
- `ruff format --check src/ tests/` is clean (run `ruff format src/ tests/` to fix it; the Python packages pin ruff to one
  minor version in their `dev` extra, so run `pip install -e ".[dev]"` after pulling if the formatter disagrees with CI)
- New behavior has a test; bug fixes have a regression test
- No claims of performance or storage savings without numbers in
  `benchmarks/RESULTS.md` to back them

## Dependency audit

A dependency range sets the OLDEST version a user can install, so that is the version that has to be free of published
advisories (a user can install `Pillow>=13.0.0` at exactly 13.0.0). The `Dependency audit` workflow checks that every week, and
whenever a range changes on main: for the Python packages and the npm peer dependencies it audits both the oldest versions the
ranges allow, with their own dependencies, and the newest, and it audits the npm development tree for moderate findings and up.
It is not part of the pull-request checks on purpose, so a new advisory never turns an unrelated PR red. To run a part by hand:

```bash
python scripts/audit_dependencies.py npm-floors      # also npm-latest; needs npm
python scripts/audit_dependencies.py pypi-floors     # prints the oldest allowed pins; pip-audit does the rest (see audit.yml)
```

When it fails because an old version has gained an advisory, raise the floor in `pyproject.toml` or `package.json` to the first
version that is clean, and say so in the CHANGELOG: do not ignore the finding. The one floor it skips on purpose is Django's,
because Django's security patch levels are for the application to keep up with.

## Reporting security issues

See [SECURITY.md](SECURITY.md) -- please do not open a public issue for
a security vulnerability.
