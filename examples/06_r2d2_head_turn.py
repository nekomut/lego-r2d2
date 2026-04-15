"""R2-D2 頭部旋回デモ."""

import asyncio

from lego_r2d2 import Color, R2D2


async def main() -> None:
    async with R2D2() as r2:
        await r2.set_led_color(Color.CYAN)

        print("左を見る")
        await r2.look_left()
        await asyncio.sleep(1.0)

        print("右を見る")
        await r2.look_right()
        await asyncio.sleep(1.0)

        print("正面に戻す")
        await r2.look_center()
        await asyncio.sleep(0.5)

        print("頭を45度回す")
        await r2.turn_head(45, speed=0.3)
        await asyncio.sleep(1.0)

        print("正面に戻す")
        await r2.look_center()

        await r2.set_led_color(Color.GREEN)
        print("完了!")


asyncio.run(main())
