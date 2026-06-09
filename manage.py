#!/usr/bin/env python3
"""Flask CLI entry point for migrations and management commands."""

import os

from ghana_sms.app_factory import create_app

# Skip DB init when generating migrations so Alembic can detect schema changes.
init_db = os.environ.get("FLASK_SKIP_DB_INIT") != "1"
app = create_app(init_db=init_db)
