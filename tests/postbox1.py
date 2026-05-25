"""
Test script — Postbox 1 sends a direct message to Postbox 2.

Run postbox2.py first so Postbox 2 is already listening.

Usage (env vars loaded from .env.test by run_all.py, or set manually):
    python tests/postbox1.py
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import cloudpostoffice as cpo

cpo.configure(base_url=os.environ.get("CPO_BASE_URL", "http://localhost:3000"))

postbox_id     = os.environ["CPO_TEST_POSTBOX_1_ID"]
postbox_secret = os.environ["CPO_TEST_POSTBOX_1_SECRET"]
target_id      = os.environ["CPO_TEST_POSTBOX_2_ID"]


async def main() -> None:
    p1 = cpo.postbox(postbox_id, postbox_secret)
    try:
        await p1.send(to=target_id, msg="Hello from Postbox 1!")
        p1.disconnect()
        print("Message sent.")
    except Exception as exc:
        print(f"Failed to send: {exc}", file=sys.stderr)
        sys.exit(1)


asyncio.run(main())
