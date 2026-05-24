"""
Example — CloudPostOfficeClient (direct MQTT, decorator API).

Connects directly to a public broker and listens on two topics.
Run this script, then publish messages with any MQTT client:

    mosquitto_pub -h broker.emqx.io -t cloudpostoffice/inbox/user123 -m "hello"
    mosquitto_pub -h broker.emqx.io -t cloudpostoffice/alerts/fire  -m "danger"
"""

import asyncio

from cloudpostoffice import CloudPostOfficeClient

cpo = CloudPostOfficeClient("broker.emqx.io")


@cpo.on("cloudpostoffice/inbox/user123")
def on_inbox(payload: str) -> None:
    print(f"[inbox] {payload}")


@cpo.on("cloudpostoffice/alerts/#")
async def on_alert(payload: str) -> None:
    print(f"[alert] {payload}")


if __name__ == "__main__":
    asyncio.run(cpo.listen())
