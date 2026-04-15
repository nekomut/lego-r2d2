# lego-r2d2

Async Python library for LEGO Boost 75253 (Star Wars Droid Commander) via LWP3/BLE.

## Features

- **asyncio ネイティブ** --- `async/await` で直感的に制御
- **型安全** --- 完全な型アノテーション付き (`py.typed`)
- **自動デバイス検出** --- 接続時にモーター・センサーを自動認識
- **R2-D2 特化 API** --- 歩行・旋回・頭部制御の高レベルメソッド
- **センサーストリーミング** --- `async for` でリアルタイムデータ受信
- **自動再接続** --- BLE 切断時の指数バックオフ再接続

## Install

```bash
pip install lego-r2d2
```

## Quick Start

```python
import asyncio
from lego_r2d2 import MoveHub, Color

async def main():
    async with MoveHub() as hub:
        await hub.led.set_color(Color.GREEN)
        await hub.motor_a.run_time(2000, speed=0.5)

asyncio.run(main())
```

## R2-D2 API

75253 Droid Commander の R2-D2 に特化した高レベル API:

```python
import asyncio
from lego_r2d2 import R2D2, Color

async def main():
    async with R2D2() as r2:
        await r2.set_led_color(Color.BLUE)
        await r2.walk_forward(1.0, speed=0.3)
        await r2.look_left()
        await r2.look_center()

asyncio.run(main())
```

## Sensor Streaming

```python
async for (roll, pitch) in hub.tilt_sensor.values(mode=0):
    print(f"Roll: {roll:+d}  Pitch: {pitch:+d}")
    break
```

## Requirements

- Python 3.10+
- Bluetooth 4.0 (BLE) adapter
- LEGO Boost Move Hub (75253 or 17101) with official firmware

## Documentation

```bash
pip install -e ".[docs]"
mkdocs serve
```
