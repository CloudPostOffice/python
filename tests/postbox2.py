"""
Test script — Postbox 2 listens for direct messages.

Start this before postbox1.py.

Usage:
    python tests/postbox2.py
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import cloudpostoffice as cpo

cpo.configure(base_url=os.environ.get("CPO_BASE_URL", "http://localhost:3000"))

postbox_id     = os.environ["CPO_TEST_POSTBOX_2_ID"]
postbox_secret = os.environ["CPO_TEST_POSTBOX_2_SECRET"]


def on_message(msg) -> None:
    print("Received:", msg)


async def main() -> None:
    print(f"Connecting as postbox: {postbox_id}")
    p2 = cpo.postbox(postbox_id, postbox_secret)
    try:
        print("Authenticating...")
        await p2.listen(on_message)
        print("Postbox 2 listening for messages...")
        await asyncio.Event().wait()
    except Exception as exc:
        print(f"Failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)


asyncio.run(main())
