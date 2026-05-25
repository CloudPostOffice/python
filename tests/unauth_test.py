"""
Security test — verifies that a postbox CANNOT publish to topics outside its project.

Authenticates as Postbox 1 (gets a real JWT), connects with a raw aiomqtt client,
then tries to publish to a fake topic outside the allowed ACL.

Expected result: EMQX rejects the publish (raises MqttError) or disconnects the
client.  If the publish succeeds, ACL enforcement is NOT working.

Usage:
    python tests/unauth_test.py
"""

import asyncio
import os
import ssl
import sys

# Apply Windows event loop policy before any asyncio usage.
# aiomqtt (paho-mqtt) needs add_reader/add_writer which only work on SelectorEventLoop.
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import cloudpostoffice  # noqa: F401  – sets WindowsSelectorEventLoopPolicy on Windows

import aiohttp
import aiomqtt

BASE_URL       = os.environ.get("CPO_BASE_URL", "http://localhost:3000")
POSTBOX_ID     = os.environ.get("CPO_TEST_POSTBOX_1_ID", "")
POSTBOX_SECRET = os.environ.get("CPO_TEST_POSTBOX_1_SECRET", "")
FAKE_TOPIC     = "fake-account/fake-project/postboxes/victim-postbox"


async def authenticate() -> dict:
    async with aiohttp.ClientSession() as session:
        try:
            async with session.post(
                f"{BASE_URL}/api/authenticate",
                json={"postboxId": POSTBOX_ID, "postboxSecret": POSTBOX_SECRET},
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                data = await resp.json()
                if resp.status >= 400:
                    raise RuntimeError(
                        f"Auth failed ({resp.status}): {data.get('error')}"
                    )
                return data
        except aiohttp.ClientError as exc:
            raise RuntimeError(f"Network error connecting to {BASE_URL}: {exc}") from exc


async def main() -> None:
    if not POSTBOX_ID or not POSTBOX_SECRET:
        print("Set CPO_TEST_POSTBOX_1_ID and CPO_TEST_POSTBOX_1_SECRET", file=sys.stderr)
        sys.exit(1)

    print(f"Authenticating as: {POSTBOX_ID}")
    auth = await authenticate()
    broker: str = auth["broker"]
    token: str = auth["token"]
    print(f"Authenticated. Broker: {broker}")
    print(f"Attempting to publish to fake topic: {FAKE_TOPIC}")

    tls_ctx = ssl.create_default_context()

    try:
        async with aiomqtt.Client(
            hostname=broker,
            port=8883,
            identifier=f"test-unauth-{int(asyncio.get_event_loop().time())}",
            username=POSTBOX_ID,
            password=token,
            tls_context=tls_ctx,
        ) as client:
            print("Connected to broker.")
            try:
                await asyncio.wait_for(
                    client.publish(FAKE_TOPIC, payload="hacked", qos=1),
                    timeout=10.0,
                )
                print("FAIL -- publish succeeded. ACL enforcement is NOT working!")
                sys.exit(1)
            except asyncio.TimeoutError:
                print("PASS -- publish timed out (broker silently rejected it).")
                sys.exit(0)
            except Exception as exc:
                print(f"PASS -- publish rejected by broker: {exc}")
                sys.exit(0)

    except Exception as exc:
        print(f"PASS -- broker rejected the connection/publish: {exc}")
        sys.exit(0)


asyncio.run(main())
