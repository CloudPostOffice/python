"""
CloudPostOffice Python SDK.

Quick start::

    import cloudpostoffice as cpo

    p1 = cpo.postbox("proj-xxx--postbox-1", "your-secret")
    p2 = cpo.postbox("proj-xxx--postbox-2", "your-secret")

    # Direct messaging
    await p1.send(to="proj-xxx--postbox-2", msg="hello")
    await p2.listen(lambda msg: print(msg))

    # Pub/Sub
    await p1.subscribe("news", lambda topic, msg: print(topic, msg))
    await p2.publish("news", {"headline": "CloudPostOffice is live!"})

For a decorator-based MQTT client (direct broker connection, no auth)::

    from cloudpostoffice import CloudPostOfficeClient
    cpo = CloudPostOfficeClient("broker.emqx.io")

    @cpo.on("alerts/#")
    async def on_alert(payload: str):
        print(payload)

    asyncio.run(cpo.listen())
"""

from __future__ import annotations

import asyncio
import logging
import re
import sys

# aiomqtt (via paho-mqtt) uses add_reader/add_writer which are not supported
# by Windows' default ProactorEventLoop.  Switch to SelectorEventLoop on Windows
# so the SDK works out of the box without any user configuration.
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Attach a stderr handler so SDK warnings (connection errors, retries) are
# visible by default without requiring the caller to configure logging.
_handler = logging.StreamHandler(sys.stderr)
_handler.setFormatter(logging.Formatter("[cloudpostoffice] %(levelname)s: %(message)s"))
logging.getLogger("cloudpostoffice").addHandler(_handler)
logging.getLogger("cloudpostoffice").setLevel(logging.WARNING)

from .client import CloudPostOfficeClient
from .device import Postbox, Device  # Device kept as backward-compatible alias
from .exceptions import AuthenticationError, CloudPostOfficeError, ConnectionTimeoutError

__version__ = "1.0.0"
__author__ = "Kishore"

_options: dict = {"base_url": "https://cloudpostoffice.com"}
_default_postbox: Postbox | None = None


def postbox(postbox_id: str, postbox_secret: str) -> Postbox:
    """
    Create a postbox handle.  Authenticates and connects to the MQTT broker
    automatically on first use.

    The first postbox created becomes the default for top-level
    ``cpo.publish()`` / ``cpo.subscribe()`` calls.

    :param postbox_id:     Your postbox ID from the dashboard.
    :param postbox_secret: Your postbox secret from the dashboard.
    :returns:              A :class:`~cloudpostoffice.device.Postbox` instance.

    Example::

        p = cpo.postbox("proj-xxx--postbox-1", "my-secret")
        await p.send(to="proj-xxx--postbox-2", msg="hello")
    """
    global _default_postbox
    if not postbox_id or not postbox_secret:
        raise ValueError("postbox() requires both a postbox_id and a postbox_secret")
    p = Postbox(postbox_id, postbox_secret, _options["base_url"])
    if _default_postbox is None:
        _default_postbox = p
    return p


async def publish(topic_name: str, message) -> None:
    """Publish to a named topic using the default postbox."""
    if _default_postbox is None:
        raise RuntimeError("Call cpo.postbox() before cpo.publish()")
    await _default_postbox.publish(topic_name, message)


async def subscribe(topic_name: str, callback) -> Postbox:
    """Subscribe to a named topic using the default postbox."""
    if _default_postbox is None:
        raise RuntimeError("Call cpo.postbox() before cpo.subscribe()")
    return await _default_postbox.subscribe(topic_name, callback)


def configure(*, base_url: str | None = None) -> None:
    """
    Override SDK-level options.  Call before creating any postboxes.

    :param base_url: Base URL of the CloudPostOffice API
                     (must use ``https://`` except for localhost).

    Example::

        cpo.configure(base_url="https://cloudpostoffice.com")
    """
    if base_url is not None:
        is_localhost = bool(
            re.match(r"^https?://(localhost|127\.0\.0\.1)(:\d+)?", base_url)
        )
        if not is_localhost and not base_url.startswith("https://"):
            raise ValueError(
                "base_url must use https:// (http:// is only allowed for localhost)"
            )
        _options["base_url"] = base_url


__all__ = [
    "CloudPostOfficeClient",
    "Postbox",
    "Device",  # backward-compatible alias
    "CloudPostOfficeError",
    "AuthenticationError",
    "ConnectionTimeoutError",
    "postbox",
    "publish",
    "subscribe",
    "configure",
]
