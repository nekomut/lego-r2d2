"""R2-D2 歩行デモ — 高レベル API を使用."""

import asyncio

from lego_r2d2 import Color, R2D2


async def main() -> None:
    async with R2D2() as r2:
        await r2.set_led_color(Color.BLUE)
        print("R2-D2 前進 (3秒)")
        await r2.walk_forward(3.0, speed=0.4)

        print("R2-D2 左旋回")
        await r2.turn_left(90, speed=0.3)

        print("R2-D2 前進 (2秒)")
        await r2.walk_forward(2.0, speed=0.4)

        print("R2-D2 後退 (2秒)")
        await r2.walk_backward(2.0, speed=0.3)

        await r2.set_led_color(Color.GREEN)
        print("完了!")


asyncio.run(main())
