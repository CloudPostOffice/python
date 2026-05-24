"""
Test script — Device 2 listens for direct messages.

Start this before device1.py.

Usage:
    python tests/device2.py
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import cloudpostoffice as cpo

base_url   = os.environ.get("CPO_BASE_URL", "https://cloudpostoffice.com")
device_id  = os.environ["CPO_TEST_DEVICE_2_ID"]
device_secret = os.environ["CPO_TEST_DEVICE_2_SECRET"]

cpo.configure(base_url=base_url)


def on_message(msg) -> None:
    print("Received:", msg)


async def main() -> None:
    print(f"Connecting as device: {device_id}")
    d2 = cpo.device(device_id, device_secret)
    try:
        print("Authenticating...")
        await d2.listen(on_message)
        print("Device 2 listening for messages...")
        await asyncio.Event().wait()
    except Exception as exc:
        print(f"Failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)


asyncio.run(main())
