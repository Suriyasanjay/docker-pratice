"""ASGI entrypoint. Supervisor runs `uvicorn server:app` on port 8001.
We expose the Django ASGI application as `app` so the whole Django
full-stack Placement Management System is served here."""
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")

from django.core.asgi import get_asgi_application  # noqa: E402

app = get_asgi_application()
