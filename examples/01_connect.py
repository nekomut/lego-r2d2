"""基本的な接続テスト — Hub に接続して情報を表示."""

import asyncio
import logging

from lego_r2d2 import MoveHub

logging.basicConfig(level=logging.INFO)


async def main() -> None:
    async with MoveHub() as hub:
        print("Connected!")
        print(f"  motor_a:     {hub.motor_a}")
        print(f"  motor_b:     {hub.motor_b}")
        print(f"  motor_ab:    {hub.motor_ab}")
        print(f"  led:         {hub.led}")
        print(f"  tilt_sensor: {hub.tilt_sensor}")
        print(f"  port_c:      {hub.port_c}")
        print(f"  port_d:      {hub.port_d}")

        await asyncio.sleep(2)
        print("Disconnecting...")


asyncio.run(main())
