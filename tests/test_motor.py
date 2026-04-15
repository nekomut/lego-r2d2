"""devices/motor.py のテスト."""

from __future__ import annotations

import struct

import pytest

from lego_r2d2.protocol.consts import (
    DeviceType,
    MessageType,
    PortOutputSubCommand,
)


class FakeHub:
    """テスト用の簡易 Hub モック."""

    def __init__(self) -> None:
        self.sent: list[bytes] = []

    async def send(self, msg: object) -> None:
        self.sent.append(msg.encode())  # type: ignore[attr-defined]


@pytest.fixture
def hub() -> FakeHub:
    return FakeHub()


class TestEncodedMotor:
    @pytest.mark.asyncio
    async def test_run_time(self, hub: FakeHub) -> None:
        from lego_r2d2.devices.motor import EncodedMotor

        motor = EncodedMotor(hub, port=0x00, device_type=DeviceType.MOTOR_INTERNAL_TACHO)  # type: ignore[arg-type]
        await motor.run_time(2000, speed=0.5)

        assert len(hub.sent) == 1
        data = hub.sent[0]
        assert data[2] == MessageType.PORT_OUTPUT_COMMAND
        assert data[3] == 0x00  # port A
        assert data[5] == PortOutputSubCommand.START_SPEED_FOR_TIME
        # time = 2000ms (little-endian uint16)
        time_ms = struct.unpack("<H", data[6:8])[0]
        assert time_ms == 2000
        # speed = 50 (0.5 * 100)
        speed = struct.unpack("<b", data[8:9])[0]
        assert speed == 50

    @pytest.mark.asyncio
    async def test_run_angle(self, hub: FakeHub) -> None:
        from lego_r2d2.devices.motor import EncodedMotor

        motor = EncodedMotor(hub, port=0x01, device_type=DeviceType.MOTOR_INTERNAL_TACHO)  # type: ignore[arg-type]
        await motor.run_angle(90, speed=0.8)

        data = hub.sent[0]
        assert data[5] == PortOutputSubCommand.START_SPEED_FOR_DEGREES
        degrees = struct.unpack("<I", data[6:10])[0]
        assert degrees == 90
        speed = struct.unpack("<b", data[10:11])[0]
        assert speed == 80

    @pytest.mark.asyncio
    async def test_run_angle_negative(self, hub: FakeHub) -> None:
        from lego_r2d2.devices.motor import EncodedMotor

        motor = EncodedMotor(hub, port=0x00, device_type=DeviceType.MOTOR_INTERNAL_TACHO)  # type: ignore[arg-type]
        await motor.run_angle(-90, speed=0.8)

        data = hub.sent[0]
        degrees = struct.unpack("<I", data[6:10])[0]
        assert degrees == 90  # absolute
        speed = struct.unpack("<b", data[10:11])[0]
        assert speed == -80  # reversed

    @pytest.mark.asyncio
    async def test_stop(self, hub: FakeHub) -> None:
        from lego_r2d2.devices.motor import EncodedMotor

        motor = EncodedMotor(hub, port=0x00, device_type=DeviceType.MOTOR_INTERNAL_TACHO)  # type: ignore[arg-type]
        await motor.stop()

        data = hub.sent[0]
        assert data[5] == PortOutputSubCommand.START_SPEED
        speed = struct.unpack("<b", data[6:7])[0]
        assert speed == 0


class TestMotor:
    @pytest.mark.asyncio
    async def test_run_forever(self, hub: FakeHub) -> None:
        from lego_r2d2.devices.motor import Motor

        motor = Motor(hub, port=0x02, device_type=DeviceType.MOTOR)  # type: ignore[arg-type]
        await motor.run_forever(speed=0.7)

        data = hub.sent[0]
        assert data[5] == PortOutputSubCommand.START_SPEED
        speed = struct.unpack("<b", data[6:7])[0]
        assert speed == 70
