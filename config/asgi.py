"""ASGI entrypoint.

Always exposes the Django HTTP app. If ``ENABLE_REALTIME=true``, the GraphQL
subscriptions endpoint is mounted on the WebSocket protocol via Channels.
"""
from __future__ import annotations

import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.core.asgi import get_asgi_application  # noqa: E402

from config.app_settings import get_settings  # noqa: E402

django_asgi_app = get_asgi_application()

_settings = get_settings()

if _settings.enable_realtime:
    from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402

    from apps.realtime.routing import websocket_urlpatterns  # noqa: E402

    application = ProtocolTypeRouter(
        {
            "http": django_asgi_app,
            "websocket": URLRouter(websocket_urlpatterns),
        }
    )
else:
    application = django_asgi_app
