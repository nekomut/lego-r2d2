# Architecture

lego-r2d2 は 4 層のレイヤードアーキテクチャで設計されています。

## レイヤー構成

| Layer          | Module             | Role                      |
|----------------|--------------------|---------------------------|
| Droids Layer   | `droids/r2d2.py`   | High-level droid API      |
| Hub Layer      | `hub/movehub.py`   | Connection & routing      |
| Device Layer   | `devices/*.py`     | Motor / sensor control    |
| Protocol Layer | `protocol/*.py`    | LWP3 encode / decode      |
| BLE Layer      | `ble/transport.py` | bleak wrapper             |

## 各レイヤーの責務

### Protocol Layer (`protocol/`)

BLE に依存しない純粋なプロトコル層。バイト列とメッセージオブジェクトの相互変換を行います。

- **`consts.py`** --- LWP3 の全定数 (IntEnum)
- **`messages.py`** --- メッセージクラス階層。`__init_subclass__` で自動登録
- **`codec.py`** --- `parse_message()` でバイト列を適切なメッセージクラスにディスパッチ

### BLE Layer (`ble/`)

bleak の asyncio API をラップし、BLE 通信のライフサイクルを管理します。

- **`transport.py`** --- `asyncio.Lock` で書き込み排他、再接続ロジック

### Device Layer (`devices/`)

各ペリフェラル (モーター、センサー、LED) の制御 API を提供します。

- **`base.py`** --- `Device` 基底クラス。subscribe/unsubscribe、stream/values
- **`motor.py`** --- `Motor`, `EncodedMotor`, `PairedMotor`
- **`sensor.py`** --- `TiltSensor`, `VisionSensor`
- **`led.py`** --- `LEDRGB`
- **`power.py`** --- `VoltageSensor`, `CurrentSensor`

### Hub Layer (`hub/`)

BLE 接続と Device 層を仲介する中心クラスです。

- **`movehub.py`** --- デバイス自動検出、メッセージルーティング、プロパティ取得

### Droids Layer (`droids/`)

特定のドロイドビルドに特化したファサード。MoveHub をラップして直感的な API を提供します。

- **`r2d2.py`** --- 歩行、旋回、頭部制御

## 設計パターン

### `__init_subclass__` による自動登録

メッセージクラスとデバイスクラスは `__init_subclass__` で自動的にレジストリに登録されます。新しいメッセージやデバイスを追加する際に手動登録が不要です。

```python
# messages.py --- TYPE を宣言するだけで _registry に自動登録
class MsgHubAlert(UpstreamMessage):
    TYPE = MessageType.HUB_ALERTS
    ...

# base.py --- DEVICE_TYPES を宣言するだけで _device_type_map に自動登録
class TiltSensor(Device):
    DEVICE_TYPES = (DeviceType.TILT_INTERNAL,)
    ...
```

### Downstream / Upstream 分離

メッセージは送信方向で明確に分離されています:

- **`DownstreamMessage`** (PC -> Hub): `encode()` でバイト列を生成
- **`UpstreamMessage`** (Hub -> PC): `decode()` でバイト列からデコード

### asyncio ネイティブ

pylgbst のスレッド + Queue ブリッジを排除し、asyncio のプリミティブを直接使用:

| pylgbst           | lego-r2d2              |
|-------------------|------------------------|
| `threading.Lock`  | `asyncio.Lock`         |
| `queue.Queue(1)`  | `asyncio.Future`       |
| `threading.Event` | `asyncio.Event`        |
| スレッドブリッジ  | `call_soon_threadsafe` |

### Factory パターン

`create_device()` がハブからの AttachedIO 通知に基づいて適切な Device サブクラスを生成します。DeviceType -> クラスのマッピングは `__init_subclass__` で自動構築されます。

## データフロー

### 送信 (PC -> Hub)

```
User code
 -> Device method (e.g. motor.run_time())
    -> MsgPortOutput.encode()
      -> MoveHub.send() [asyncio.Lock で排他]
        -> BleTransport.write()
          -> bleak write_gatt_char
```

### 受信 (Hub -> PC)

```
bleak notification callback [bleak スレッド]
  -> BleTransport._on_notify()
    -> MoveHub._on_notification()
      -> parse_message() [Message._registry でディスパッチ]
        -> loop.call_soon_threadsafe() [イベントループに安全に橋渡し]
          -> _handle_attached_io() / _handle_port_value() / ...
            -> Device.handle_port_value()
              -> _decode_value() -> subscriber callbacks
```
