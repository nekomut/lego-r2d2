# MoveHub

`MoveHub` は LEGO Boost Move Hub の中心となる制御クラスです。BLE 接続の管理、デバイスの自動検出、メッセージの送受信を行います。

## 基本的な使い方

```python
import asyncio
from lego_r2d2 import MoveHub

async def main():
    async with MoveHub() as hub:
        # hub.motor_a, hub.led, hub.tilt_sensor などが使える
        await hub.led.set_color(Color.GREEN)

asyncio.run(main())
```

`async with` を使うと、接続と切断が自動で行われます。

## デバイスプロパティ

接続後、以下のプロパティで各デバイスにアクセスできます:

| プロパティ    | 型               |   ポート | 説明               |
|---------------|------------------|---------:|--------------------|
| `motor_a`     | `EncodedMotor`   |  A: 0x00 | 左内蔵モーター     |
| `motor_b`     | `EncodedMotor`   |  B: 0x01 | 右内蔵モーター     |
| `motor_ab`    | `PairedMotor`    | AB: 0x10 | 仮想ペアモーター   |
| `led`         | `LEDRGB`         |     0x32 | ハブの RGB LED     |
| `tilt_sensor` | `TiltSensor`     |     0x3A | 内蔵チルトセンサー |
| `current`     | `CurrentSensor`  |     0x3B | 電流センサー       |
| `voltage`     | `VoltageSensor`  |     0x3C | 電圧センサー       |
| `port_c`      | `Device \| None` |  C: 0x02 | 外部ポート C       |
| `port_d`      | `Device \| None` |  D: 0x03 | 外部ポート D       |

外部ポート (`port_c`, `port_d`) は接続されたデバイスに応じて自動的に適切な型になります。

## ハブプロパティの取得

```python
from lego_r2d2.protocol.consts import HubProperty

# バッテリー残量を取得
battery = await hub.get_property(HubProperty.BATTERY_VOLTAGE_PERCENT)
print(f"Battery: {battery[0]}%")

# ファームウェアバージョンを取得
fw = await hub.get_property(HubProperty.FW_VERSION)
```

## ボタンイベント

```python
def on_button(pressed: bool) -> None:
    print(f"Button {'pressed' if pressed else 'released'}")

hub.on_button(on_button)
```

## アラート通知

```python
from lego_r2d2.protocol.consts import AlertType

def on_alert(alert_type: AlertType, is_alert: bool) -> None:
    print(f"Alert: {alert_type.name} = {'ALERT' if is_alert else 'OK'}")

hub.on_alert(on_alert)
```

## 電源制御

```python
# ハブの電源を切る
await hub.switch_off()

# BLE 切断のみ (ハブは電源 ON のまま)
await hub.disconnect()
```
