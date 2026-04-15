"""モーター制御デモ."""

import asyncio

from lego_r2d2 import MoveHub


async def main() -> None:
    async with MoveHub() as hub:
        print("motor_a: 2秒間 50% で回転")
        await hub.motor_a.run_time(2000, speed=0.5)
        await asyncio.sleep(0.5)

        print("motor_b: 90度回転")
        await hub.motor_b.run_angle(90, speed=0.8)
        await asyncio.sleep(0.5)

        print("motor_ab: 3秒間前進")
        await hub.motor_ab.run_time(3000, speed_left=0.4)
        await asyncio.sleep(0.5)

        print("motor_a: 連続回転 -> 2秒後に停止")
        await hub.motor_a.run_forever(speed=0.3)
        await asyncio.sleep(2.0)
        await hub.motor_a.stop()

        print("完了!")


asyncio.run(main())
