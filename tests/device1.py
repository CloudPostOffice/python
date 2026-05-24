"""
Test script — Device 1 sends a direct message to Device 2.

Run device2.py first so Device 2 is already listening.

Usage (env vars loaded from .env.test by run_all.py, or set manually):
    python tests/device1.py
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import cloudpostoffice as cpo

base_url      = os.environ.get("CPO_BASE_URL", "https://cloudpostoffice.com")
device_id     = os.environ["CPO_TEST_DEVICE_1_ID"]
device_secret = os.environ["CPO_TEST_DEVICE_1_SECRET"]
target_id     = os.environ["CPO_TEST_DEVICE_2_ID"]

cpo.configure(base_url=base_url)


async def main() -> None:
    d1 = cpo.device(device_id, device_secret)
    try:
        await d1.send(to=target_id, msg="Hello from Device 1!")
        d1.disconnect()
        print("Message sent.")
    except Exception as exc:
        print(f"Failed to send: {exc}", file=sys.stderr)
        sys.exit(1)


asyncio.run(main())
