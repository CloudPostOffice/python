"""
Test script — publish a message to a named topic.

Run sub_test.py first so the subscriber is ready.

Usage:
    python tests/pub_test.py
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import cloudpostoffice as cpo

base_url      = os.environ.get("CPO_BASE_URL", "https://cloudpostoffice.com")
device_id     = os.environ["CPO_TEST_DEVICE_1_ID"]
device_secret = os.environ["CPO_TEST_DEVICE_1_SECRET"]

cpo.configure(base_url=base_url)


async def main() -> None:
    d1 = cpo.device(device_id, device_secret)
    try:
        await d1.publish("topic-news", "pub sub message from device 1")
        print("Published to topic: news")
        d1.disconnect()
    except Exception as exc:
        print(f"Publish failed: {exc}", file=sys.stderr)
        sys.exit(1)


asyncio.run(main())
