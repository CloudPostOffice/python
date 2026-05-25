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

cpo.configure(base_url=os.environ.get("CPO_BASE_URL", "http://localhost:3000"))

postbox_id     = os.environ["CPO_TEST_POSTBOX_1_ID"]
postbox_secret = os.environ["CPO_TEST_POSTBOX_1_SECRET"]


async def main() -> None:
    p1 = cpo.postbox(postbox_id, postbox_secret)
    try:
        await p1.publish("topic-news", "pub sub message from postbox 1")
        print("Published to topic: news")
        p1.disconnect()
    except Exception as exc:
        print(f"Publish failed: {exc}", file=sys.stderr)
        sys.exit(1)


asyncio.run(main())
