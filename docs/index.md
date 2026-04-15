# lego-r2d2

**Async Python library for LEGO Boost 75253 (Star Wars Droid Commander) via LWP3/BLE.**

LEGO Boost Move Hub を Python の asyncio で制御するライブラリです。公式ファームウェアのまま、BLE (Bluetooth Low Energy) 経由で LWP3 (LEGO Wireless Protocol 3.0) プロトコルを使用して通信します。

## Features

- **asyncio ネイティブ** --- `async/await` で直感的に制御
- **型安全** --- 完全な型アノテーション付き (`py.typed`)
- **自動デバイス検出** --- 接続時にモーター・センサーを自動認識
- **R2-D2 特化 API** --- 歩行・旋回・頭部制御の高レベルメソッド
- **センサーストリーミング** --- `async for` でリアルタイムデータ受信
- **自動再接続** --- BLE 切断時の指数バックオフ再接続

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

```python
import asyncio
from lego_r2d2 import R2D2, Color

async def main():
    async with R2D2() as r2:
        await r2.set_led_color(Color.BLUE)
        await r2.walk_forward(3.0, speed=0.5)
        await r2.look_left()
        await r2.look_center()

asyncio.run(main())
```

## Requirements

- Python 3.10+
- Bluetooth 4.0 (BLE) adapter
- LEGO Boost Move Hub (75253 or 17101) with official firmware

## Documentation

- [Getting Started](getting-started.md) --- インストールと初回接続
- [User Guide](user-guide/movehub.md) --- MoveHub / モーター / センサー / LED
- [R2-D2 API](droids/r2d2.md) --- R2-D2 に特化した高レベル API
- [API Reference](reference/hub.md) --- 全クラスの詳細リファレンス
- [Internals](internals/architecture.md) --- アーキテクチャと LWP3 プロトコル
