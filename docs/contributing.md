# Contributing

lego-r2d2 への貢献を歓迎します。

## 開発環境のセットアップ

```bash
git clone https://github.com/your-username/lego-r2d2.git
cd lego-r2d2
pip install -e ".[dev]"
```

## テストの実行

```bash
# 全テスト
pytest

# 詳細出力
pytest -v

# 特定テスト
pytest tests/test_motor.py
```

テストは `MockTransport` を使用して BLE なしで実行できます。実機テストは不要です。

## コード品質チェック

```bash
# リンター
ruff check src/ tests/

# 自動修正
ruff check src/ tests/ --fix

# 型チェック
mypy src/ --ignore-missing-imports
```

## ドキュメントのビルド

```bash
pip install -e ".[docs]"
mkdocs serve    # http://127.0.0.1:8000 でプレビュー
mkdocs build    # site/ にビルド
```

## コーディング規約

- **Python 3.10+** --- `X | Y` 型構文、`match` 文を使用可
- **ruff** でリント・フォーマット
- **docstring** --- 全パブリック API に必須。日本語 OK
- **型アノテーション** --- 全関数に必須
- **テスト** --- 新機能には必ずテストを追加

## プロジェクト構造

```
src/lego_r2d2/
+-- protocol/       # LWP3 protocol layer (BLE-independent)
|   +-- consts.py   # IntEnum constants
|   +-- messages.py # Message classes
|   +-- codec.py    # parse_message()
+-- ble/            # BLE transport layer
|   +-- transport.py
+-- hub/            # Hub control layer
|   +-- movehub.py
+-- devices/        # Device layer
|   +-- base.py     # Device base class
|   +-- motor.py    # Motor, EncodedMotor, PairedMotor
|   +-- sensor.py   # TiltSensor, VisionSensor
|   +-- led.py      # LEDRGB
|   +-- power.py    # VoltageSensor, CurrentSensor
+-- droids/         # Droid-specific layer
    +-- r2d2.py     # R2D2
```

## 新しいデバイスの追加方法

1. `protocol/consts.py` の `DeviceType` にデバイスタイプを追加
2. `devices/` に新しいクラスを作成し、`DEVICE_TYPES` を宣言
3. `_decode_value()` をオーバーライドしてセンサー値のデコードを実装
4. テストを追加

```python
# devices/my_device.py
from .base import Device
from ..protocol.consts import DeviceType

class MyDevice(Device):
    DEVICE_TYPES = (DeviceType.MY_DEVICE_TYPE,)

    def _decode_value(self, data):
        # デコード処理
        ...
```

`DEVICE_TYPES` を宣言するだけで `__init_subclass__` が自動的にレジストリに登録します。
