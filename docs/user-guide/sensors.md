# Sensors

## TiltSensor --- 内蔵チルトセンサー

Move Hub に内蔵された加速度センサーで、傾き・衝撃・方向を検出します。

### 2 軸角度モード (デフォルト)

```python
sensor = hub.tilt_sensor

def on_tilt(roll: int, pitch: int) -> None:
    print(f"Roll: {roll:+d}  Pitch: {pitch:+d}")

await sensor.subscribe(on_tilt, mode=sensor.MODE_2AXIS_ANGLE)
await asyncio.sleep(10)
await sensor.unsubscribe(on_tilt)
```

### バンプカウントモード

```python
def on_bump(count: int) -> None:
    print(f"Bumps: {count}")

await sensor.subscribe(on_bump, mode=sensor.MODE_BUMP_COUNT)
```

### 3 軸加速度モード

```python
def on_accel(x: int, y: int, z: int) -> None:
    print(f"Accel: x={x} y={y} z={z}")

await sensor.subscribe(on_accel, mode=sensor.MODE_3AXIS_ACCEL)
```

### 利用可能なモード

| モード     | 定数                | コールバック引数 | 説明             |
|------------|---------------------|------------------|------------------|
| 2 軸角度   | `MODE_2AXIS_ANGLE`  | `(roll, pitch)`  | ロール・ピッチ角 |
| 2 軸方向   | `MODE_2AXIS_SIMPLE` | `(direction,)`   | 上/下/左/右 等   |
| 3 軸方向   | `MODE_3AXIS_SIMPLE` | `(direction,)`   | 6 面の方向       |
| バンプ     | `MODE_BUMP_COUNT`   | `(count,)`       | 衝撃カウント     |
| 3 軸加速度 | `MODE_3AXIS_ACCEL`  | `(x, y, z)`      | 加速度の生値     |

## VisionSensor --- 色・距離センサー

LEGO Boost の外部色・距離センサー (ポート C or D に接続)。

```python
sensor = hub.port_c  # VisionSensor が接続されている場合

# 色検出
def on_color(color_id: int) -> None:
    print(f"Color: {color_id}")

await sensor.subscribe(on_color, mode=sensor.MODE_COLOR)
```

### 利用可能なモード

| モード   | 定数                  | コールバック引数    | 説明               |
|----------|-----------------------|---------------------|--------------------|
| 色       | `MODE_COLOR`          | `(color_id,)`       | 検出した色の ID    |
| 距離     | `MODE_DISTANCE`       | `(distance,)`       | 距離 (0-10)        |
| カウント | `MODE_COUNT`          | `(count,)`          | 検出回数           |
| 反射光   | `MODE_REFLECT`        | `(reflect,)`        | 反射光強度         |
| 環境光   | `MODE_AMBIENT`        | `(ambient,)`        | 環境光強度         |
| 色+距離  | `MODE_COLOR_DISTANCE` | `(color, distance)` | 色と距離の同時取得 |
| RGB      | `MODE_RGB`            | `(r, g, b)`         | RGB 生値           |

## VoltageSensor / CurrentSensor --- 電源センサー

ハブのバッテリー状態を監視できます。

```python
# 電圧
def on_voltage(voltage: float) -> None:
    print(f"Voltage: {voltage:.2f} V")

await hub.voltage.subscribe(on_voltage)

# 電流
def on_current(current_ma: float) -> None:
    print(f"Current: {current_ma:.1f} mA")

await hub.current.subscribe(on_current)
```

## delta パラメータ

`subscribe()` の `delta` パラメータで通知頻度を制御できます。値が変化した量が `delta` 以上のときだけ通知されます。

```python
# 角度が 5 度以上変化したときだけ通知
await sensor.subscribe(on_tilt, mode=sensor.MODE_2AXIS_ANGLE, delta=5)
```
