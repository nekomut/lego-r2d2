"""Device.stream() / Device.values() のテスト."""

from __future__ import annotations

import asyncio

import pytest

from lego_r2d2.devices.sensor import TiltSensor
from lego_r2d2.protocol.consts import DeviceType


class FakeHub:
    """テスト用の簡易 Hub モック."""

    def __init__(self) -> None:
        self.sent: list[bytes] = []

    async def send(self, msg: object) -> None:
        self.sent.append(msg.encode())  # type: ignore[attr-defined]


@pytest.fixture
def hub() -> FakeHub:
    return FakeHub()


class TestStream:
    @pytest.mark.asyncio
    async def test_stream_receives_values(self, hub: FakeHub) -> None:
        """stream() で Queue 経由でセンサー値を受け取れる."""
        sensor = TiltSensor(hub, port=0x3A, device_type=DeviceType.TILT_INTERNAL)  # type: ignore[arg-type]

        async with sensor.stream(mode=TiltSensor.MODE_2AXIS_ANGLE) as queue:
            # シミュレート: ポート値を注入
            import struct

            data = struct.pack("<bb", 10, -20)
            sensor.handle_port_value(data)

            value = await asyncio.wait_for(queue.get(), timeout=1.0)
            assert value == (10, -20)

    @pytest.mark.asyncio
    async def test_stream_auto_unsubscribe(self, hub: FakeHub) -> None:
        """stream() のコンテキストを抜けると自動で unsubscribe される."""
        sensor = TiltSensor(hub, port=0x3A, device_type=DeviceType.TILT_INTERNAL)  # type: ignore[arg-type]

        async with sensor.stream(mode=TiltSensor.MODE_2AXIS_ANGLE):
            assert len(sensor._subscribers.get(TiltSensor.MODE_2AXIS_ANGLE, set())) == 1

        # コンテキスト外では購読解除済み
        assert len(sensor._subscribers.get(TiltSensor.MODE_2AXIS_ANGLE, set())) == 0

    @pytest.mark.asyncio
    async def test_stream_maxsize_drops_old(self, hub: FakeHub) -> None:
        """maxsize を超えると古いデータが破棄される."""
        sensor = TiltSensor(hub, port=0x3A, device_type=DeviceType.TILT_INTERNAL)  # type: ignore[arg-type]

        async with sensor.stream(
            mode=TiltSensor.MODE_2AXIS_ANGLE, maxsize=1
        ) as queue:
            import struct

            # 2つのデータを高速に注入 -> maxsize=1 なので古い方が破棄
            sensor.handle_port_value(struct.pack("<bb", 1, 2))
            sensor.handle_port_value(struct.pack("<bb", 3, 4))

            value = await asyncio.wait_for(queue.get(), timeout=1.0)
            assert value == (3, 4)  # 最新のデータが残る


class TestValues:
    @pytest.mark.asyncio
    async def test_values_async_for(self, hub: FakeHub) -> None:
        """values() で async for ループが動作する."""
        sensor = TiltSensor(hub, port=0x3A, device_type=DeviceType.TILT_INTERNAL)  # type: ignore[arg-type]

        results: list[tuple[int, int]] = []

        async def _feed() -> None:
            """少し遅れてデータを注入する."""
            import struct

            await asyncio.sleep(0.05)
            for i in range(3):
                sensor.handle_port_value(struct.pack("<bb", i * 10, i * -10))
                await asyncio.sleep(0.05)

        feed_task = asyncio.create_task(_feed())

        async for values in sensor.values(mode=TiltSensor.MODE_2AXIS_ANGLE):
            results.append(values)  # type: ignore[arg-type]
            if len(results) >= 3:
                break

        await feed_task
        assert len(results) == 3
        assert results[0] == (0, 0)
        assert results[1] == (10, -10)
        assert results[2] == (20, -20)
