# Reconnection

BLE 接続が切断された場合の再接続方法です。

## 手動再接続

```python
async with MoveHub() as hub:
    # ... 何らかの操作中に BLE 切断が発生 ...

    try:
        await hub.motor_a.run_time(2000, speed=0.5)
    except ConnectionError:
        print("Disconnected! Reconnecting...")
        await hub.reconnect()
        # 再接続後はデバイスとセンサー購読が自動復元される
        await hub.motor_a.run_time(2000, speed=0.5)
```

## reconnect() の動作

`reconnect()` は以下を自動的に行います:

1. **購読状態のスナップショット** --- 再接続前にすべてのセンサー購読を記憶
2. **BLE 再接続** --- 指数バックオフでリトライ (1s, 2s, 4s, 8s, ...)
3. **デバイス再検出** --- ハブからの AttachedIO 通知を待機
4. **仮想ポート再作成** --- motor_ab のペアモーター再構成
5. **アラート・ボタン再購読** --- HubAlert, Button イベントの再登録
6. **センサー購読の復元** --- 元のコールバックを新しいデバイスに再登録

## パラメータ

```python
await hub.reconnect(
    max_retries=5,       # 最大リトライ回数 (デフォルト: 5)
    base_delay=1.0,      # 初回リトライの待ち時間 (デフォルト: 1秒)
    max_delay=30.0,      # 最大待ち時間 (デフォルト: 30秒)
)
```

リトライ間隔は指数バックオフで増加します: 1s -> 2s -> 4s -> 8s -> 16s -> 30s (上限)

## 切断検出

BLE トランスポート層に切断コールバックを登録できます:

```python
hub._transport.on_disconnect(lambda: print("BLE disconnected!"))
```

!!! warning "自動再接続ではない"
    `reconnect()` は手動で呼ぶ必要があります。自動再接続 (バックグラウンドでの自動復旧) は現在サポートしていません。ハブの電源が落ちた場合 (バッテリー切れ、ユーザーがボタンを押して電源 OFF) は再接続できません。
