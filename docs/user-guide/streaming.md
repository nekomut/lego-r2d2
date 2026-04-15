# Sensor Streaming

コールバックの代わりに `async for` でセンサーデータをストリーミング受信できます。

## values() --- async for パターン

最もシンプルな使い方です。`break` でループを抜けると自動的に購読解除されます。

```python
async for (roll, pitch) in hub.tilt_sensor.values(mode=sensor.MODE_2AXIS_ANGLE):
    print(f"Roll: {roll:+d}  Pitch: {pitch:+d}")
    if abs(roll) > 45:
        break  # 自動 unsubscribe
```

## stream() --- Queue パターン

より細かい制御が必要な場合は `stream()` を使います。`asyncio.Queue` を返すので、タイムアウト付きの取得や複数の Queue の並行処理ができます。

```python
async with hub.tilt_sensor.stream(mode=sensor.MODE_2AXIS_ANGLE) as queue:
    for _ in range(10):
        roll, pitch = await asyncio.wait_for(queue.get(), timeout=5.0)
        print(f"Roll: {roll:+d}  Pitch: {pitch:+d}")
# コンテキストを抜けると自動 unsubscribe
```

## maxsize --- バッファ制御

`maxsize` を指定すると、Queue が満杯のときに古いデータを破棄して最新データを保持します。リアルタイム性が重要な場合に使います。

```python
# 最新の値だけ保持 (古いデータは破棄)
async with sensor.stream(mode=0, maxsize=1) as queue:
    value = await queue.get()
```

`maxsize=0` (デフォルト) は無制限バッファです。

## delta パラメータ

`values()` と `stream()` の両方で `delta` パラメータを指定できます。

```python
# 角度が 10 度以上変化したときだけデータが届く
async for (roll, pitch) in sensor.values(mode=0, delta=10):
    print(roll, pitch)
```

## コールバック vs ストリーミング

| 方式                     | メリット                           | ユースケース                       |
|--------------------------|------------------------------------|------------------------------------|
| `subscribe()` + callback | 複数リスナー対応、ノンブロッキング | バックグラウンド監視、イベント駆動 |
| `values()` async for     | コードが直線的、自動 unsubscribe   | 逐次処理、一定回数の読み取り       |
| `stream()` + Queue       | タイムアウト制御、複数 Queue 並行  | 複雑な非同期フロー                 |
