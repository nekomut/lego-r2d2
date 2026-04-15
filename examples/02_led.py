"""LED 色変更デモ."""

import asyncio

from lego_r2d2 import Color, MoveHub


async def main() -> None:
    async with MoveHub() as hub:
        colors = [Color.RED, Color.GREEN, Color.BLUE, Color.YELLOW, Color.PURPLE, Color.CYAN]
        for color in colors:
            print(f"LED -> {color.name}")
            await hub.led.set_color(color)
            await asyncio.sleep(1.0)

        # RGB 直接指定
        print("LED -> RGB(255, 128, 0)")
        await hub.led.set_rgb(255, 128, 0)
        await asyncio.sleep(2.0)

        await hub.led.off()
        print("LED off")


asyncio.run(main())
