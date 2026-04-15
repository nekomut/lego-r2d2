"""再接続ロジックのテスト."""

from __future__ import annotations

import asyncio
from collections.abc import Callable

import pytest

from lego_r2d2.devices.sensor import TiltSensor
from lego_r2d2.hub.movehub import MoveHub
from lego_r2d2.protocol.consts import DeviceType, IOEvent, PortID


class ReconnectableTransport:
    """再接続をシミュレートできるモックトランスポート."""

    def __init__(self) -> None:
        self.written: list[bytes] = []
        self._notify_callback: Callable[[bytes], None] | None = None
        self._connected = True
        self._connect_count = 0
        self._disconnect_callbacks: list[Callable[[], object]] = []
        self._last_device = "mock_device"  # 前回接続先の疑似記録

    @property
    def is_connected(self) -> bool:
        return self._connected

    async def connect(self, **kwargs: object) -> None:
        self._connected = True
        self._connect_count += 1

    async def disconnect(self) -> None:
        self._connected = False

    async def write(self, data: bytes) -> None:
        if not self._connected:
            raise ConnectionError("Not connected")
        self.written.append(data)

    def set_notify_handler(self, handler: Callable[[bytes], None]) -> None:
        self._notify_callback = handler

    def on_disconnect(self, callback: Callable[[], object]) -> None:
        self._disconnect_callbacks.append(callback)

    async def reconnect(
        self,
        *,
        max_retries: int = 5,
        base_delay: float = 1.0,
        max_delay: float = 30.0,
    ) -> None:
        """即座に再接続する (テスト用)."""
        self._connected = True
        self._connect_count += 1

    def inject_notification(self, data: bytes) -> None:
        if self._notify_callback:
            self._notify_callback(data)

    def simulate_disconnect(self) -> None:
        """切断をシミュレートする."""
        self._connected = False
        for cb in self._disconnect_callbacks:
            cb()


def _make_attached_io(port: int, device_type: DeviceType) -> bytes:
    """AttachedIO 通知のバイト列を生成する."""
    import struct

    payload = struct.pack("<BBH", port, IOEvent.ATTACHED, int(device_type))
    total = len(payload) + 3
    return struct.pack("<BBB", total, 0x00, 0x04) + payload


_BUILTIN_DEVICES = [
    (PortID.A, DeviceType.MOTOR_INTERNAL_TACHO),
    (PortID.B, DeviceType.MOTOR_INTERNAL_TACHO),
    (PortID.LED, DeviceType.RGB_LIGHT),
    (PortID.TILT_SENSOR, DeviceType.TILT_INTERNAL),
    (PortID.CURRENT, DeviceType.CURRENT),
    (PortID.VOLTAGE, DeviceType.VOLTAGE),
]


async def _inject_builtin_devices(
    transport: ReconnectableTransport,
) -> None:
    """内蔵デバイスの AttachedIO を注入し、イベントループで処理させる."""
    for port, dt in _BUILTIN_DEVICES:
        transport.inject_notification(_make_attached_io(port, dt))
        await asyncio.sleep(0)  # call_soon_threadsafe のコールバックを処理


class TestMoveHubReconnect:
    @pytest.mark.asyncio
    async def test_reconnect_restores_devices(self) -> None:
        """reconnect() でデバイスが再検出される."""
        transport = ReconnectableTransport()
        hub = MoveHub(transport=transport)  # type: ignore[arg-type]

        # 初回接続シミュレーション
        hub._loop = asyncio.get_running_loop()
        transport.set_notify_handler(hub._on_notification)
        await transport.connect()

        await _inject_builtin_devices(transport)

        # デバイスが登録されたことを確認
        assert PortID.A in hub._devices
        assert PortID.LED in hub._devices

        # reconnect を呼ぶ -> デバイスリストがクリアされてから再構築される
        transport.written.clear()

        # reconnect 中に AttachedIO を再注入する必要がある
        async def _inject_after_reconnect() -> None:
            await asyncio.sleep(0.05)
            await _inject_builtin_devices(transport)

        inject_task = asyncio.create_task(_inject_after_reconnect())
        await hub.reconnect()
        await inject_task

        # デバイスが再登録されている
        assert PortID.A in hub._devices
        assert PortID.LED in hub._devices
        # connect_count: 初回 + reconnect = 2
        assert transport._connect_count == 2

    @pytest.mark.asyncio
    async def test_reconnect_restores_subscriptions(self) -> None:
        """reconnect() でセンサー購読が復元される."""
        transport = ReconnectableTransport()
        hub = MoveHub(transport=transport)  # type: ignore[arg-type]

        hub._loop = asyncio.get_running_loop()
        transport.set_notify_handler(hub._on_notification)
        await transport.connect()

        await _inject_builtin_devices(transport)

        # 購読を設定
        received: list[tuple[int, int]] = []

        def on_tilt(roll: int, pitch: int) -> None:
            received.append((roll, pitch))

        await hub.tilt_sensor.subscribe(on_tilt, mode=TiltSensor.MODE_2AXIS_ANGLE)

        # 購読状態の収集を確認
        subs = hub._collect_subscriptions()
        assert len(subs) == 1
        assert subs[0][0] == PortID.TILT_SENSOR

        # reconnect
        transport.written.clear()

        async def _inject_after_reconnect() -> None:
            await asyncio.sleep(0.05)
            await _inject_builtin_devices(transport)

        inject_task = asyncio.create_task(_inject_after_reconnect())
        await hub.reconnect()
        await inject_task

        # 購読が復元されたことを確認
        tilt = hub.tilt_sensor
        assert TiltSensor.MODE_2AXIS_ANGLE in tilt._subscribers
        assert on_tilt in tilt._subscribers[TiltSensor.MODE_2AXIS_ANGLE]


class TestDisconnectCallback:
    @pytest.mark.asyncio
    async def test_on_disconnect_callback(self) -> None:
        """transport.on_disconnect() で切断コールバックが呼ばれる."""
        transport = ReconnectableTransport()
        disconnected = False

        def _on_disconnect() -> None:
            nonlocal disconnected
            disconnected = True

        transport.on_disconnect(_on_disconnect)
        transport.simulate_disconnect()
        assert disconnected is True
