# Motors

lego-r2d2 は 3 種類のモータークラスを提供します。

## Motor --- 基本モーター

エンコーダーなしの基本モーター。LEGO トレインモーターなど。

```python
motor = hub.port_c  # 外部ポートに接続した基本モーター

await motor.run_forever(speed=0.5)       # 連続回転
await motor.run_time(2000, speed=0.5)    # 2秒間回転
await motor.stop()                       # 停止
```

## EncodedMotor --- エンコーダー付きモーター

Move Hub の内蔵モーター (A, B) や外部タコモーターで使用。角度制御が可能です。

```python
motor = hub.motor_a

# 時間指定
await motor.run_time(2000, speed=0.5)        # 2秒間 50% で回転

# 角度指定
await motor.run_angle(90, speed=0.8)         # 90度回転
await motor.run_angle(-180, speed=0.5)       # 逆方向に180度

# 絶対位置指定
await motor.run_target(0, speed=0.5)         # 0度の位置へ移動

# 連続回転 -> 停止
await motor.run_forever(speed=0.3)
await asyncio.sleep(2.0)
await motor.stop()

# エンコーダーリセット
await motor.preset_encoder(0)                # 現在位置を0度に設定
```

### 速度パラメータ

すべてのメソッドで速度は **`float` (-1.0 ~ 1.0)** で指定します。内部で -100 ~ 100 の整数に変換されます。

|     値 | 動作     |
|-------:|----------|
|  `1.0` | 全速前進 |
|  `0.5` | 半速前進 |
|  `0.0` | 停止     |
| `-0.5` | 半速後退 |
| `-1.0` | 全速後退 |

### 停止モード

`end_state` パラメータでモーター停止時の動作を制御できます:

```python
from lego_r2d2 import MotorEndState

await motor.run_angle(90, end_state=MotorEndState.BRAKE)  # ブレーキ (デフォルト)
await motor.run_angle(90, end_state=MotorEndState.HOLD)   # 位置保持
await motor.run_angle(90, end_state=MotorEndState.FLOAT)  # フリー回転
```

### センサー値の取得

EncodedMotor はセンサーとしても使えます。角度・速度・パワーを購読できます:

```python
def on_angle(angle: int) -> None:
    print(f"Angle: {angle}")

await motor.subscribe(on_angle, mode=motor.MODE_ANGLE)
```

## PairedMotor --- ペアモーター

`motor_ab` は仮想ペアポートで、左右のモーターを独立速度で同期制御できます。

```python
paired = hub.motor_ab

# 同じ速度で前進
await paired.run_time(3000, speed_left=0.5)

# 左右独立速度 (カーブ走行)
await paired.run_time(2000, speed_left=0.3, speed_right=0.7)

# 左右逆回転 (その場旋回)
await paired.run_forever(speed_left=-0.5, speed_right=0.5)

# 角度指定
await paired.run_angle(360, speed_left=0.5, speed_right=0.5)

# 左右それぞれの絶対位置へ移動
await paired.run_target(target_left=90, target_right=-90, speed=0.5)

# 停止
await paired.stop()
```

!!! note "speed_right の省略"
    `run_time()` と `run_angle()` では `speed_right` を省略すると `speed_left` と同じ値になります。
