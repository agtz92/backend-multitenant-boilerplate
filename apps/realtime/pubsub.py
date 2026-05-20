"""Thin pub/sub helper around Django Channels' channel layer.

Used by GraphQL mutations to broadcast events, and by GraphQL subscriptions
to receive them. Falls back to a no-op when ``ENABLE_REALTIME=false`` so the
rest of the codebase can call it unconditionally.
"""
from __future__ import annotations

import asyncio
import json
from typing import Any, AsyncIterator

from config.app_settings import get_settings


def _channel_layer() -> Any | None:
    if not get_settings().enable_realtime:
        return None
    try:
        from channels.layers import get_channel_layer

        return get_channel_layer()
    except ImportError:
        return None


async def publish(group: str, event_type: str, payload: dict[str, Any]) -> None:
    layer = _channel_layer()
    if layer is None:
        return
    await layer.group_send(
        group,
        {"type": "broadcast.event", "event_type": event_type, "payload": json.dumps(payload)},
    )


async def subscribe(group: str) -> AsyncIterator[dict[str, Any]]:
    """Yield ``{"event_type", "payload"}`` dicts forever (cancel to stop)."""
    layer = _channel_layer()
    if layer is None:
        # Nothing to do — keep the subscription alive without emitting.
        while True:
            await asyncio.sleep(3600)

    channel = await layer.new_channel()
    await layer.group_add(group, channel)
    try:
        while True:
            message = await layer.receive(channel)
            if message.get("type") == "broadcast.event":
                yield {
                    "event_type": message["event_type"],
                    "payload": json.loads(message["payload"]),
                }
    finally:
        await layer.group_discard(group, channel)
