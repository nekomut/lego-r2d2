"""async for センサーストリーミングデモ."""

import asyncio

from lego_r2d2 import MoveHub


async def main() -> None:
    async with MoveHub() as hub:
        sensor = hub.tilt_sensor

        print("=== stream() + Queue パターン ===")
        async with sensor.stream(mode=sensor.MODE_2AXIS_ANGLE) as queue:
            for _ in range(10):
                roll, pitch = await queue.get()
                print(f"  Tilt: roll={roll:+4d}°  pitch={pitch:+4d}°")

        print()
        print("=== values() async for パターン ===")
        count = 0
        async for values in sensor.values(mode=sensor.MODE_2AXIS_ANGLE):
            roll, pitch = values
            print(f"  Tilt: roll={roll:+4d}°  pitch={pitch:+4d}°")
            count += 1
            if count >= 10:
                break

        print("完了!")


asyncio.run(main())
