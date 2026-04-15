# LWP3 Protocol

LEGO Wireless Protocol 3.0 (LWP3) は LEGO Powered Up 製品群で使用される BLE ベースの通信プロトコルです。

## BLE 通信

すべての通信は単一の GATT Characteristic を通じて行われます。

| 項目           | UUID                                   |
|----------------|----------------------------------------|
| Service        | `00001623-1212-efde-1623-785feabcd123` |
| Characteristic | `00001624-1212-efde-1623-785feabcd123` |

- **PC -> Hub**: Characteristic への Write (response=false)
- **Hub -> PC**: Characteristic からの Notification

## メッセージフォーマット

| Length  | Hub ID | Msg Type | Payload  |
|---------|--------|----------|----------|
| 1 or 2  | 1      | 1        | variable |

### Length フィールド

- **1 バイト**: メッセージ全体が 127 バイト以下の場合
- **2 バイト**: 127 バイトを超える場合。1 バイト目の bit 7 が 1 にセットされる

```
1-byte: [length]
2-byte: [low7 | 0x80] [high]  -> total = (high << 7) | low7
```

### Hub ID

常に `0x00`。将来の拡張用に予約されています。

## 主要メッセージタイプ

### Hub Management

| Type             | 値   | 方向    | 説明                       |
|------------------|------|---------|----------------------------|
| Hub Properties   | 0x01 | 双方向  | プロパティの取得/設定/通知 |
| Hub Actions      | 0x02 | 双方向  | 電源オフ、切断             |
| Hub Alerts       | 0x03 | 双方向  | 低電圧、過電流等の警告     |
| Hub Attached I/O | 0x04 | Hub->PC | デバイスの接続/切断通知    |
| Generic Error    | 0x05 | Hub->PC | エラー通知                 |

### Port Information

| Type                   | 値   | 方向    | 説明             |
|------------------------|------|---------|------------------|
| Port Info Request      | 0x21 | PC->Hub | ポート情報の要求 |
| Port Mode Info Request | 0x22 | PC->Hub | モード情報の要求 |
| Port Info              | 0x43 | Hub->PC | ポート情報の応答 |
| Port Mode Info         | 0x44 | Hub->PC | モード情報の応答 |

### Port I/O

| Type                             | 値   | 方向    | 説明                        |
|----------------------------------|------|---------|-----------------------------|
| Port Input Format Setup (Single) | 0x41 | PC->Hub | センサーモード設定          |
| Port Value (Single)              | 0x45 | Hub->PC | センサー値通知              |
| Port Value (Combined)            | 0x46 | Hub->PC | 複合センサー値通知          |
| Port Input Format (Single)       | 0x47 | Hub->PC | フォーマット確認応答        |
| Virtual Port Setup               | 0x61 | PC->Hub | 仮想ポートの作成/破棄       |
| Port Output Command              | 0x81 | PC->Hub | モーター/アクチュエータ制御 |
| Port Output Feedback             | 0x82 | Hub->PC | コマンド実行結果            |

## Port Output Command (0x81)

モーター制御の中心となるメッセージです。

| Port | Flags | SubCommand | Params |
|-----:|------:|-----------:|--------|
|    1 |     1 |          1 | var    |

### Flags

```
bit 0: Completion feedback (0=no, 1=yes)
bit 4: Startup (0=buffer, 1=execute immediately)
```

### 主要 SubCommands

| SubCommand                | 値   | パラメータ                                     | 説明                 |
|---------------------------|------|------------------------------------------------|----------------------|
| START_SPEED               | 0x07 | speed, power, profile                          | 一定速度回転         |
| START_SPEED_2             | 0x08 | speed_l, speed_r, power, profile               | 左右独立速度         |
| START_SPEED_FOR_TIME      | 0x09 | time, speed, power, end, profile               | 時間指定回転         |
| START_SPEED_FOR_TIME_2    | 0x0A | time, speed_l, speed_r, power, end, profile    | 時間指定 (左右独立)  |
| START_SPEED_FOR_DEGREES   | 0x0B | degrees, speed, power, end, profile            | 角度指定回転         |
| START_SPEED_FOR_DEGREES_2 | 0x0C | degrees, speed_l, speed_r, power, end, profile | 角度指定 (左右独立)  |
| GOTO_ABSOLUTE_POSITION    | 0x0D | position, speed, power, end, profile           | 絶対位置移動         |
| GOTO_ABSOLUTE_POSITION_2  | 0x0E | pos_l, pos_r, speed, power, end, profile       | 絶対位置 (左右独立)  |
| WRITE_DIRECT_MODE_DATA    | 0x51 | mode, data...                                  | モード別直接書き込み |

## Hub Attached I/O (0x04)

デバイスの接続/切断を通知します。Move Hub は接続直後に全内蔵デバイスの Attached 通知を送信します。

### イベントタイプ

| Event            | 値   | 追加データ                    |
|------------------|------|-------------------------------|
| Detached         | 0x00 | なし                          |
| Attached         | 0x01 | Device Type (2 bytes)         |
| Attached Virtual | 0x02 | Device Type + Port A + Port B |

## Move Hub のポートマッピング

| ポート ID   | 値   | デバイス           |
|-------------|------|--------------------|
| A           | 0x00 | 内蔵タコモーター   |
| B           | 0x01 | 内蔵タコモーター   |
| C           | 0x02 | 外部 LPF2 ポート   |
| D           | 0x03 | 外部 LPF2 ポート   |
| LED         | 0x32 | RGB LED            |
| Tilt Sensor | 0x3A | 内蔵加速度センサー |
| Current     | 0x3B | 電流センサー       |
| Voltage     | 0x3C | 電圧センサー       |

## 参考

- [LEGO BLE Wireless Protocol 3.0 Documentation](https://lego.github.io/lego-ble-wireless-protocol-docs/)
