"""BLE トランスポート層 — bleak の asyncio ネイティブラッパー."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable

from bleak import BleakClient, BleakScanner
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData

from ..protocol.consts import LWP3_HUB_CHARACTERISTIC_UUID, LWP3_HUB_SERVICE_UUID

log = logging.getLogger(__name__)


class BleTransport:
    """BLE 通信のライフサイクルを管理する asyncio ネイティブなトランスポート層.

    pylgbst の threading ブリッジを排除し、bleak の async API を直接使用する。
    asyncio.Lock で書き込みを直列化し、pylgbst の「Pending request」エラーを防止する。
    """

    def __init__(self) -> None:
        self._client: BleakClient | None = None
        self._notify_callback: Callable[[bytes], None] | None = None
        self._write_lock = asyncio.Lock()
        self._connected = asyncio.Event()
        self._disconnected = asyncio.Event()
        self._disconnected.set()
        # 再接続用の状態
        self._last_device: BLEDevice | None = None
        self._disconnect_callbacks: list[Callable[[], object]] = []

    @property
    def is_connected(self) -> bool:
        return self._client is not None and self._client.is_connected

    async def connect(
        self,
        *,
        name: str | None = None,
        address: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        """LWP3 デバイスを検出して BLE 接続を確立する."""

        def _match(device: BLEDevice, adv: AdvertisementData) -> bool:
            uuids = [s.lower() for s in (adv.service_uuids or [])]
            if LWP3_HUB_SERVICE_UUID.lower() not in uuids:
                return False
            if name is not None and adv.local_name != name:
                return False
            return not (
                address is not None
                and device.address.lower() != address.lower()
            )

        device = await BleakScanner.find_device_by_filter(
            _match,
            timeout=timeout,
            service_uuids=[LWP3_HUB_SERVICE_UUID],
        )
        if device is None:
            raise ConnectionError(
                f"LWP3 デバイスが見つかりません (timeout={timeout}s)"
            )

        self._last_device = device
        await self._connect_device(device)

    async def _connect_device(self, device: BLEDevice) -> None:
        """既知の BLEDevice に BLE 接続する (内部用)."""
        self._client = BleakClient(
            device,
            disconnected_callback=self._on_disconnect,
            services=[LWP3_HUB_SERVICE_UUID],
        )
        await self._client.connect()
        await self._client.start_notify(LWP3_HUB_CHARACTERISTIC_UUID, self._on_notify)
        self._connected.set()
        self._disconnected.clear()
        log.info("Connected: %s", device)

    async def reconnect(
        self,
        *,
        max_retries: int = 5,
        base_delay: float = 1.0,
        max_delay: float = 30.0,
        timeout: float = 30.0,
    ) -> None:
        """前回のデバイスに指数バックオフで再接続する.

        Args:
            max_retries: 最大リトライ回数 (0 で無制限)
            base_delay: 初回リトライまでの待ち時間 (秒)
            max_delay: 最大待ち時間 (秒)
            timeout: BLE スキャンタイムアウト (秒)
        """
        if self._last_device is None:
            raise ConnectionError("No previous device to reconnect to")

        delay = base_delay
        attempt = 0
        while True:
            attempt += 1
            try:
                log.info("Reconnect attempt %d ...", attempt)
                # アドレスで直接再接続を試みる
                await self._connect_device(self._last_device)
                log.info("Reconnected successfully (attempt %d)", attempt)
                return
            except Exception as e:
                if max_retries > 0 and attempt >= max_retries:
                    raise ConnectionError(
                        f"Reconnect failed after {attempt} attempts"
                    ) from e
                log.warning(
                    "Reconnect attempt %d failed: %s — retrying in %.1fs",
                    attempt, e, delay,
                )
                await asyncio.sleep(delay)
                delay = min(delay * 2, max_delay)

    def on_disconnect(self, callback: Callable[[], object]) -> None:
        """切断時に呼ばれるコールバックを登録する."""
        self._disconnect_callbacks.append(callback)

    async def disconnect(self) -> None:
        """BLE 接続を切断する."""
        if self._client and self._client.is_connected:
            import contextlib

            with contextlib.suppress(Exception):
                await self._client.stop_notify(LWP3_HUB_CHARACTERISTIC_UUID)
            await self._client.disconnect()
        self._connected.clear()

    async def write(self, data: bytes) -> None:
        """LWP3 Characteristic にデータを書き込む."""
        if not self.is_connected or self._client is None:
            raise ConnectionError("Not connected")
        async with self._write_lock:
            await self._client.write_gatt_char(
                LWP3_HUB_CHARACTERISTIC_UUID,
                bytearray(data),
                response=False,
            )

    def set_notify_handler(self, handler: Callable[[bytes], None]) -> None:
        """BLE 通知のコールバックを設定する."""
        self._notify_callback = handler

    def _on_notify(self, _characteristic: object, data: bytearray) -> None:
        if self._notify_callback:
            self._notify_callback(bytes(data))

    def _on_disconnect(self, _client: BleakClient) -> None:
        log.warning("BLE disconnected")
        self._connected.clear()
        self._disconnected.set()
        for cb in self._disconnect_callbacks:
            cb()

    async def wait_disconnect(self) -> None:
        """切断を待つ (pybricksdev の race_disconnect パターン)."""
        await self._disconnected.wait()

    async def __aenter__(self) -> BleTransport:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.disconnect()
