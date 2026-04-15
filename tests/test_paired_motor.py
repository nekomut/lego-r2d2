"""devices/motor.py PairedMotor のテスト."""

from __future__ import annotations

import struct

import pytest

from lego_r2d2.devices.motor import PairedMotor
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


class TestPairedMotor:
    @pytest.mark.asyncio
    async def test_run_forever(self, hub: FakeHub) -> None:
        motor = PairedMotor(hub, port=0x10, device_type=DeviceType.MOTOR_INTERNAL_TACHO)  # type: ignore[arg-type]
        await motor.run_forever(speed_left=0.5, speed_right=0.7)

        data = hub.sent[0]
        assert data[2] == MessageType.PORT_OUTPUT_COMMAND
        assert data[3] == 0x10  # virtual port AB
        assert data[5] == PortOutputSubCommand.START_SPEED_2
        speed_l = struct.unpack("<b", data[6:7])[0]
        speed_r = struct.unpack("<b", data[7:8])[0]
        assert speed_l == 50
        assert speed_r == 70

    @pytest.mark.asyncio
    async def test_run_time(self, hub: FakeHub) -> None:
        motor = PairedMotor(hub, port=0x10, device_type=DeviceType.MOTOR_INTERNAL_TACHO)  # type: ignore[arg-type]
        await motor.run_time(3000, speed_left=0.4, speed_right=0.6)

        data = hub.sent[0]
        assert data[5] == PortOutputSubCommand.START_SPEED_FOR_TIME_2
        time_ms = struct.unpack("<H", data[6:8])[0]
        assert time_ms == 3000
        speed_l = struct.unpack("<b", data[8:9])[0]
        speed_r = struct.unpack("<b", data[9:10])[0]
        assert speed_l == 40
        assert speed_r == 60

    @pytest.mark.asyncio
    async def test_run_time_same_speed(self, hub: FakeHub) -> None:
        """speed_right を省略すると speed_left と同じになる."""
        motor = PairedMotor(hub, port=0x10, device_type=DeviceType.MOTOR_INTERNAL_TACHO)  # type: ignore[arg-type]
        await motor.run_time(2000, speed_left=0.5)

        data = hub.sent[0]
        speed_l = struct.unpack("<b", data[8:9])[0]
        speed_r = struct.unpack("<b", data[9:10])[0]
        assert speed_l == 50
        assert speed_r == 50

    @pytest.mark.asyncio
    async def test_run_angle(self, hub: FakeHub) -> None:
        motor = PairedMotor(hub, port=0x10, device_type=DeviceType.MOTOR_INTERNAL_TACHO)  # type: ignore[arg-type]
        await motor.run_angle(180, speed_left=0.8, speed_right=0.8)

        data = hub.sent[0]
        assert data[5] == PortOutputSubCommand.START_SPEED_FOR_DEGREES_2
        degrees = struct.unpack("<I", data[6:10])[0]
        assert degrees == 180

    @pytest.mark.asyncio
    async def test_run_angle_negative(self, hub: FakeHub) -> None:
        """負の角度は絶対値 + 速度反転."""
        motor = PairedMotor(hub, port=0x10, device_type=DeviceType.MOTOR_INTERNAL_TACHO)  # type: ignore[arg-type]
        await motor.run_angle(-90, speed_left=0.5, speed_right=0.5)

        data = hub.sent[0]
        degrees = struct.unpack("<I", data[6:10])[0]
        assert degrees == 90  # absolute
        speed_l = struct.unpack("<b", data[10:11])[0]
        speed_r = struct.unpack("<b", data[11:12])[0]
        assert speed_l == -50  # reversed
        assert speed_r == -50  # reversed

    @pytest.mark.asyncio
    async def test_run_target(self, hub: FakeHub) -> None:
        motor = PairedMotor(hub, port=0x10, device_type=DeviceType.MOTOR_INTERNAL_TACHO)  # type: ignore[arg-type]
        await motor.run_target(target_left=90, target_right=-90, speed=0.5)

        data = hub.sent[0]
        assert data[5] == PortOutputSubCommand.GOTO_ABSOLUTE_POSITION_2
        target_l = struct.unpack("<i", data[6:10])[0]
        target_r = struct.unpack("<i", data[10:14])[0]
        assert target_l == 90
        assert target_r == -90

    @pytest.mark.asyncio
    async def test_stop(self, hub: FakeHub) -> None:
        motor = PairedMotor(hub, port=0x10, device_type=DeviceType.MOTOR_INTERNAL_TACHO)  # type: ignore[arg-type]
        await motor.stop()

        data = hub.sent[0]
        assert data[5] == PortOutputSubCommand.START_SPEED_2
        speed_l = struct.unpack("<b", data[6:7])[0]
        speed_r = struct.unpack("<b", data[7:8])[0]
        assert speed_l == 0
        assert speed_r == 0
