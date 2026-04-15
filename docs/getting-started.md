# Getting Started

## インストール

```bash
pip install lego-r2d2
```

開発版を使う場合:

```bash
git clone https://github.com/your-username/lego-r2d2.git
cd lego-r2d2
pip install -e .
```

## BLE アダプタの要件

LEGO Boost Move Hub は Bluetooth Low Energy (BLE / Bluetooth 4.0) で通信します。

| OS          | 要件                                                    |
|-------------|---------------------------------------------------------|
| **macOS**   | 内蔵 Bluetooth で動作 (macOS 12+)                       |
| **Linux**   | BlueZ 5.43+ が必要。`sudo apt install bluez`            |
| **Windows** | Windows 10 以降、内蔵 Bluetooth または USB BLE アダプタ |

## ファームウェアの確認

lego-r2d2 は **公式ファームウェア** で動作します。Pybricks などのカスタムファームウェアは不要です。

ファームウェアを最新に更新するには:

1. [LEGO Powered Up](https://apps.apple.com/app/lego-powered-up/id1367846846) アプリをインストール
2. Move Hub の緑ボタンを押して電源 ON
3. アプリが自動でファームウェア更新を検出・適用

## 初回接続

```python
import asyncio
import logging
from lego_r2d2 import MoveHub

logging.basicConfig(level=logging.INFO)

async def main():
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
```

!!! tip "接続できない場合"
    - Move Hub の緑ボタンを押して電源が入っていることを確認
    - 他のアプリ (LEGO Powered Up 等) が接続していないことを確認
    - `timeout` パラメータを増やしてみる: `MoveHub().connect(timeout=60)`

## 特定デバイスへの接続

複数の Move Hub がある場合、名前やアドレスで指定できます:

```python
# 名前で指定
async with MoveHub() as hub:
    await hub.connect(name="LEGO Move Hub")

# BLE アドレスで指定
async with MoveHub() as hub:
    await hub.connect(address="AA:BB:CC:DD:EE:FF")
```

## 次のステップ

- [MoveHub の使い方](user-guide/movehub.md) --- 基本的な API の解説
- [モーター制御](user-guide/motors.md) --- モーターの詳細な使い方
- [R2-D2 API](droids/r2d2.md) --- R2-D2 に特化した高レベル API
