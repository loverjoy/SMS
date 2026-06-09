"""WSGI entry point for production servers (Gunicorn, Cloudflare Containers)."""

import os

from config import CloudflareConfig, ProductionConfig
from ghana_sms.app_factory import create_app

config_class = CloudflareConfig if os.environ.get("BEHIND_PROXY") == "1" else ProductionConfig
application = create_app(config_class)
