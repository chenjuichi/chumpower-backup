"""Fail closed before pytest imports the application or database modules."""

import os
import sys

from sqlalchemy.engine import make_url


if "database.tables" in sys.modules:
    raise RuntimeError(
        "database.tables was imported before pytest database safety checks"
    )

if os.environ.get("CHUMPOWER_TEST_MODE") != "1":
    raise RuntimeError("CHUMPOWER_TEST_MODE must be 1 when running pytest")

test_database_url = os.environ.get("TEST_DATABASE_URL")
if not test_database_url or not test_database_url.strip():
    raise RuntimeError("TEST_DATABASE_URL is required")

try:
    parsed_url = make_url(test_database_url)
except Exception as exc:
    raise RuntimeError("TEST_DATABASE_URL is not a valid database URL") from exc

if parsed_url.database != "chumpower_test":
    raise RuntimeError("TEST_DATABASE_URL must point to chumpower_test")
