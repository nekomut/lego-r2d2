"""チルトセンサーの読み取りデモ."""

import asyncio

from lego_r2d2 import MoveHub


async def main() -> None:
    async with MoveHub() as hub:
        sensor = hub.tilt_sensor

        # 2軸角度モードで購読
        def on_tilt(roll: int, pitch: int) -> None:
            print(f"Tilt: roll={roll:+4d}°  pitch={pitch:+4d}°")

        await sensor.subscribe(on_tilt, mode=sensor.MODE_2AXIS_ANGLE, delta=1)
        print("チルトセンサーを傾けてください (10秒間)")
        await asyncio.sleep(10)

        await sensor.unsubscribe(on_tilt)

        # バンプカウントモード
        def on_bump(count: int) -> None:
            print(f"Bump count: {count}")

        await sensor.subscribe(on_bump, mode=sensor.MODE_BUMP_COUNT)
        print("ハブを叩いてください (5秒間)")
        await asyncio.sleep(5)
        await sensor.unsubscribe(on_bump)

        print("完了!")


asyncio.run(main())
