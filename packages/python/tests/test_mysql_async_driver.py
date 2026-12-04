"""0.37.0: AsyncMySQLBackend uses asyncmy, not aiomysql.

aiomysql 0.3.2 is built on PyMySQL internals that PyMySQL 1.2 removed or replaced, so with
PyMySQL 1.2.x every query that sends bytes (every image upload) failed, and the async extra
had to pin `PyMySQL<1.2.0`. asyncmy implements the protocol itself, so none of that applies.

These tests need no database: they check the start-up message and that asyncmy really does
not depend on PyMySQL. The test that proves uploads work with a broken PyMySQL runs against a
real server and lives in test_mysql_async_adapter.py.
"""

from __future__ import annotations

import subprocess
import sys

import pytest

from zerobucket import StorageError
from zerobucket.adapters.mysql_async import AsyncMySQLBackend

URL = "mysql://nobody:nothing@127.0.0.1:1/never_connected"
NIL = "00000000-0000-0000-0000-000000000000"


async def test_a_missing_asyncmy_says_to_install_it(monkeypatch):
    monkeypatch.setitem(sys.modules, "asyncmy", None)  # makes `import asyncmy` raise ImportError
    backend = AsyncMySQLBackend(URL)
    with pytest.raises(StorageError, match="requires asyncmy") as caught:
        await backend.exists(NIL)
    assert "zerobucket[mysql-async]" in str(caught.value)


def test_asyncmy_does_not_import_pymysql():
    """The reason for the switch. In a fresh interpreter, so that another test importing PyMySQL
    cannot make this pass or fail by accident."""
    pytest.importorskip("asyncmy")
    code = "import sys, asyncmy; print('pymysql' in sys.modules)"
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == "False"
