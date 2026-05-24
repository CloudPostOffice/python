"""
Test script — subscribe to a named topic and print incoming messages.

Run this before pub_test.py.

Usage:
    python tests/sub_test.py
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import cloudpostoffice as cpo

base_url      = os.environ.get("CPO_BASE_URL", "https://cloudpostoffice.com")
device_id     = os.environ["CPO_TEST_DEVICE_2_ID"]
device_secret = os.environ["CPO_TEST_DEVICE_2_SECRET"]

cpo.configure(base_url=base_url)


def on_news(topic: str, msg) -> None:
    print(f"{topic} :-> {msg}")


async def main() -> None:
    print(f"Connecting as device: {device_id}")
    d2 = cpo.device(device_id, device_secret)
    try:
        print("Authenticating and subscribing...")
        await d2.subscribe("topic-news", on_news)
        print("Subscribed to topic: news — waiting for messages...")
        await asyncio.Event().wait()
    except Exception as exc:
        print(f"Subscribe failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)


asyncio.run(main())
