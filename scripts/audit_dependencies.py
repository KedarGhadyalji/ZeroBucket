#!/usr/bin/env python3
"""Dependency audit helpers for .github/workflows/audit.yml (also runnable by hand).

The question this answers is the one a dependency *range* hides: not only "is what a fresh install
gets today clean" but "is the OLDEST version our ranges still allow clean". A user can install
`Pillow>=13.0.0` at 13.0.0, so that is the version that has to be free of published advisories.

    python scripts/audit_dependencies.py pypi-floors            # pinned oldest allowed versions -> stdout
    python scripts/audit_dependencies.py pypi-latest REPORT     # what a fresh install resolves -> stdout
    python scripts/audit_dependencies.py npm-floors             # audits the oldest allowed peer versions
    python scripts/audit_dependencies.py npm-latest             # audits the newest peer versions

The two pypi-* modes print `name==version` lines for `pip-audit -r FILE --no-deps --disable-pip`;
the npm-* modes run `npm audit` themselves and exit non-zero on any finding. Standard library only,
except `packaging`, which pip-audit installs.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY_PACKAGES = ["python", "django-zerobucket"]
# On Windows npm is npm.cmd, which subprocess cannot start by the bare name `npm`; which() finds the real file.
NPM = shutil.which("npm") or "npm"
OWN = {
    "zerobucket",
    "django-zerobucket",
}  # built from this repository, not audited as dependencies

# Floors that are deliberately NOT audited, with the reason. A finding at a floor here is the
# application's to fix by upgrading, not the library's to forbid.
FLOOR_NOT_AUDITED = {
    "django": "the floor is a release line (5.2), and Django's security patch levels are for the "
    "application to keep up with; the latest resolved Django is still audited"
}


def _get_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310 (fixed https URL)
        return json.load(response)


def _normalise(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _py_requirements() -> list[tuple[str, str, str]]:
    """(name, specifier, where) for every runtime requirement and optional extra except `dev`."""
    found = []
    for pkg in PY_PACKAGES:
        project = tomllib.loads(
            (ROOT / "packages" / pkg / "pyproject.toml").read_text("utf-8")
        )["project"]
        reqs = [(r, "required") for r in project.get("dependencies", [])]
        for extra, items in project.get("optional-dependencies", {}).items():
            if extra != "dev":
                reqs += [(r, f"extra {extra}") for r in items]
        for req, where in reqs:
            m = re.match(r"^\s*([A-Za-z0-9_.\-]+)\s*(\[[^\]]*\])?\s*([^;]*)", req)
            found.append((_normalise(m.group(1)), m.group(3).strip(), f"{pkg} {where}"))
    return found


def pypi_floors() -> int:
    from packaging.version import InvalidVersion, Version

    floors: dict[str, Version] = {}
    for name, spec, where in _py_requirements():
        if name in OWN:
            continue
        if name in FLOOR_NOT_AUDITED:
            print(
                f"# not auditing the {name} floor: {FLOOR_NOT_AUDITED[name]}",
                file=sys.stderr,
            )
            continue
        m = re.search(r">=\s*([0-9][^,\s;]*)", spec)
        if not m:
            print(
                f"::error::{name} ({where}) has no lower bound, so its oldest version is unbounded",
                file=sys.stderr,
            )
            return 1
        floors[name] = max(floors.get(name, Version("0")), Version(m.group(1)))
    for name, floor in sorted(floors.items()):
        # The floor may name a version that was never published (3.1.0): audit the first real one.
        releases = _get_json(f"https://pypi.org/pypi/{name}/json")["releases"]
        usable = []
        for v, files in releases.items():
            try:
                parsed = Version(v)
            except InvalidVersion:
                continue
            if (
                files
                and not parsed.is_prerelease
                and parsed >= floor
                and not all(f.get("yanked") for f in files)
            ):
                usable.append(parsed)
        print(f"{name}=={min(usable)}")
    return 0


def pypi_latest(report_path: str) -> int:
    report = json.loads(Path(report_path).read_text("utf-8"))
    pins = {}
    for item in report["install"]:
        meta = item["metadata"]
        if _normalise(meta["name"]) not in OWN:
            pins[_normalise(meta["name"])] = meta["version"]
    for name, version in sorted(pins.items()):
        print(f"{name}=={version}")
    return 0


def _npm_peer_floors() -> dict[str, str]:
    peers = json.loads((ROOT / "packages/typescript/package.json").read_text("utf-8"))[
        "peerDependencies"
    ]
    floors = {}
    for name, rng in peers.items():
        m = re.fullmatch(r">=\s*(\d+\.\d+\.\d+)", rng.strip())
        if not m:
            raise SystemExit(
                f"::error::peer range {name}@{rng} is not a plain >=X.Y.Z, so its oldest version is unclear"
            )
        floors[name] = m.group(1)
    return floors


def _vkey(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


def _lowest_published(name: str, floor: str) -> str:
    versions = json.loads(
        subprocess.run(
            [NPM, "view", name, "versions", "--json"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    )
    stable = [
        v
        for v in versions
        if re.fullmatch(r"\d+\.\d+\.\d+", v) and _vkey(v) >= _vkey(floor)
    ]
    return min(stable, key=_vkey)


def _npm_audit(label: str, deps: dict[str, str]) -> int:
    print(f"== npm audit of {label}: {json.dumps(deps)}")
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "package.json").write_text(
            json.dumps(
                {
                    "name": "audit-probe",
                    "version": "0.0.0",
                    "private": True,
                    "dependencies": deps,
                }
            )
        )
        flags = [
            "--package-lock-only",
            "--ignore-scripts",
            "--legacy-peer-deps",
            "--no-audit",
            "--no-fund",
        ]
        subprocess.run([NPM, "install", *flags], cwd=tmp, check=True)
        return subprocess.run(
            [NPM, "audit", "--omit=dev", "--audit-level=low"], cwd=tmp
        ).returncode


def npm_floors() -> int:
    deps = {
        name: _lowest_published(name, floor)
        for name, floor in _npm_peer_floors().items()
    }
    return _npm_audit("the OLDEST peer versions the ranges allow", deps)


def npm_latest() -> int:
    return _npm_audit(
        "the NEWEST peer versions", {name: "latest" for name in _npm_peer_floors()}
    )


def main(argv: list[str]) -> int:
    modes = {
        "pypi-floors": lambda: pypi_floors(),
        "npm-floors": npm_floors,
        "npm-latest": npm_latest,
    }
    if len(argv) == 3 and argv[1] == "pypi-latest":
        return pypi_latest(argv[2])
    if len(argv) == 2 and argv[1] in modes:
        return modes[argv[1]]()
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
