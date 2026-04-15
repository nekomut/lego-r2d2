# LED

Move Hub の RGB LED を制御します。

## プリセットカラー

```python
from lego_r2d2 import Color

await hub.led.set_color(Color.GREEN)
await hub.led.set_color(Color.RED)
await hub.led.set_color(Color.BLUE)
```

### 利用可能なカラー

| 定数              | 値          |
|-------------------|-------------|
| `Color.BLACK`     | 0x00        |
| `Color.PINK`      | 0x01        |
| `Color.PURPLE`    | 0x02        |
| `Color.BLUE`      | 0x03        |
| `Color.LIGHTBLUE` | 0x04        |
| `Color.CYAN`      | 0x05        |
| `Color.GREEN`     | 0x06        |
| `Color.YELLOW`    | 0x07        |
| `Color.ORANGE`    | 0x08        |
| `Color.RED`       | 0x09        |
| `Color.WHITE`     | 0x0A        |
| `Color.NONE`      | 0xFF (消灯) |

## RGB 直接指定

```python
# オレンジ色
await hub.led.set_rgb(255, 128, 0)

# 薄い青
await hub.led.set_rgb(0, 100, 255)
```

各値は 0-255 の範囲です。

## LED を消す

```python
await hub.led.off()
```

## 色を順番に切り替える例

```python
import asyncio
from lego_r2d2 import MoveHub, Color

async def main():
    async with MoveHub() as hub:
        colors = [Color.RED, Color.GREEN, Color.BLUE, Color.YELLOW]
        for color in colors:
            await hub.led.set_color(color)
            await asyncio.sleep(1.0)
        await hub.led.off()

asyncio.run(main())
```
