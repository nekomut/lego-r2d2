"""モーターデバイス.

API命名は pybricksdev 準拠: run_forever, run_time, run_angle, run_target, stop.
"""

from __future__ import annotations

import struct
from typing import Any

from ..protocol.consts import DeviceType, MotorEndState, PortOutputSubCommand
from .base import Device


def _clamp_speed(value: float) -> int:
    """float (-1.0 ~ 1.0) を int (-100 ~ 100) に変換."""
    return max(-100, min(100, int(value * 100)))


def _clamp_power(value: float) -> int:
    """float (0.0 ~ 1.0) を int (0 ~ 100) に変換."""
    return max(0, min(100, int(value * 100)))


class Motor(Device):
    """基本モーター (エンコーダーなし)."""

    DEVICE_TYPES = (DeviceType.MOTOR, DeviceType.SYSTEM_TRAIN_MOTOR)

    async def run_forever(self, speed: float = 1.0, *, max_power: float = 1.0) -> None:
        """一定速度で回転し続ける."""
        params = struct.pack(
            "<bBB",
            _clamp_speed(speed),
            _clamp_power(max_power),
            0b11,  # use acceleration & deceleration profile
        )
        await self._send_output(
            PortOutputSubCommand.START_SPEED, params, wait_complete=False
        )

    async def run_time(
        self,
        milliseconds: int,
        speed: float = 1.0,
        *,
        max_power: float = 1.0,
        end_state: MotorEndState = MotorEndState.BRAKE,
    ) -> None:
        """指定時間だけ回転する."""
        params = struct.pack(
            "<HbBBB",
            milliseconds,
            _clamp_speed(speed),
            _clamp_power(max_power),
            int(end_state),
            0b11,
        )
        await self._send_output(PortOutputSubCommand.START_SPEED_FOR_TIME, params)

    async def stop(self) -> None:
        """モーターを停止する."""
        params = struct.pack("<bBB", 0, 100, 0b11)
        await self._send_output(
            PortOutputSubCommand.START_SPEED, params, wait_complete=False
        )


class EncodedMotor(Device):
    """エンコーダー付きモーター (タコメーター内蔵)."""

    DEVICE_TYPES = (DeviceType.MOTOR_EXTERNAL_TACHO, DeviceType.MOTOR_INTERNAL_TACHO)

    # sensor modes
    MODE_POWER = 0x00
    MODE_SPEED = 0x01
    MODE_ANGLE = 0x02

    async def run_forever(self, speed: float = 1.0, *, max_power: float = 1.0) -> None:
        """一定速度で回転し続ける."""
        params = struct.pack(
            "<bBB",
            _clamp_speed(speed),
            _clamp_power(max_power),
            0b11,
        )
        await self._send_output(
            PortOutputSubCommand.START_SPEED, params, wait_complete=False
        )

    async def run_time(
        self,
        milliseconds: int,
        speed: float = 1.0,
        *,
        max_power: float = 1.0,
        end_state: MotorEndState = MotorEndState.BRAKE,
    ) -> None:
        """指定時間だけ回転する."""
        params = struct.pack(
            "<HbBBB",
            milliseconds,
            _clamp_speed(speed),
            _clamp_power(max_power),
            int(end_state),
            0b11,
        )
        await self._send_output(PortOutputSubCommand.START_SPEED_FOR_TIME, params)

    async def run_angle(
        self,
        degrees: int,
        speed: float = 1.0,
        *,
        max_power: float = 1.0,
        end_state: MotorEndState = MotorEndState.BRAKE,
    ) -> None:
        """指定角度だけ回転する."""
        if degrees < 0:
            degrees = -degrees
            speed = -speed
        params = struct.pack(
            "<IbBBB",
            degrees,
            _clamp_speed(speed),
            _clamp_power(max_power),
            int(end_state),
            0b11,
        )
        await self._send_output(PortOutputSubCommand.START_SPEED_FOR_DEGREES, params)

    async def run_target(
        self,
        target_degrees: int,
        speed: float = 1.0,
        *,
        max_power: float = 1.0,
        end_state: MotorEndState = MotorEndState.BRAKE,
    ) -> None:
        """絶対位置へ回転する."""
        params = struct.pack(
            "<ibBBB",
            target_degrees,
            _clamp_speed(abs(speed)),
            _clamp_power(max_power),
            int(end_state),
            0b11,
        )
        await self._send_output(PortOutputSubCommand.GOTO_ABSOLUTE_POSITION, params)

    async def preset_encoder(self, position: int = 0) -> None:
        """エンコーダーのゼロ位置をリセットする."""
        params = struct.pack("<Bi", self.MODE_ANGLE, position)
        await self._send_output(PortOutputSubCommand.WRITE_DIRECT_MODE_DATA, params)

    async def stop(self) -> None:
        """モーターを停止する."""
        params = struct.pack("<bBB", 0, 100, 0b11)
        await self._send_output(
            PortOutputSubCommand.START_SPEED, params, wait_complete=False
        )

    def _decode_value(self, data: bytes) -> tuple[Any, ...] | None:
        if self._current_mode == self.MODE_ANGLE and len(data) >= 4:
            return (struct.unpack("<i", data[:4])[0],)
        if self._current_mode == self.MODE_SPEED and len(data) >= 1:
            return (struct.unpack("<b", data[:1])[0],)
        if self._current_mode == self.MODE_POWER and len(data) >= 1:
            return (struct.unpack("<b", data[:1])[0],)
        return None


class PairedMotor(Device):
    """仮想ペアポート (AB) 用の2モーター同期制御.

    個別速度指定の _2 系サブコマンドを使用して左右独立制御を実現する。
    """

    DEVICE_TYPES = ()  # 動的に生成されるため自動登録しない

    MODE_ANGLE = 0x02

    async def run_forever(
        self,
        speed_left: float = 1.0,
        speed_right: float = 1.0,
        *,
        max_power: float = 1.0,
    ) -> None:
        """左右独立速度で回転し続ける."""
        params = struct.pack(
            "<bbBB",
            _clamp_speed(speed_left),
            _clamp_speed(speed_right),
            _clamp_power(max_power),
            0b11,
        )
        await self._send_output(
            PortOutputSubCommand.START_SPEED_2, params, wait_complete=False
        )

    async def run_time(
        self,
        milliseconds: int,
        speed_left: float = 1.0,
        speed_right: float | None = None,
        *,
        max_power: float = 1.0,
        end_state: MotorEndState = MotorEndState.BRAKE,
    ) -> None:
        """指定時間だけ左右独立速度で回転する.

        speed_right を省略すると speed_left と同じ速度になる。
        """
        if speed_right is None:
            speed_right = speed_left
        params = struct.pack(
            "<HbbBBB",
            milliseconds,
            _clamp_speed(speed_left),
            _clamp_speed(speed_right),
            _clamp_power(max_power),
            int(end_state),
            0b11,
        )
        await self._send_output(PortOutputSubCommand.START_SPEED_FOR_TIME_2, params)

    async def run_angle(
        self,
        degrees: int,
        speed_left: float = 1.0,
        speed_right: float | None = None,
        *,
        max_power: float = 1.0,
        end_state: MotorEndState = MotorEndState.BRAKE,
    ) -> None:
        """指定角度だけ左右独立速度で回転する.

        speed_right を省略すると speed_left と同じ速度になる。
        """
        if speed_right is None:
            speed_right = speed_left
        if degrees < 0:
            degrees = -degrees
            speed_left = -speed_left
            speed_right = -speed_right
        params = struct.pack(
            "<IbbBBB",
            degrees,
            _clamp_speed(speed_left),
            _clamp_speed(speed_right),
            _clamp_power(max_power),
            int(end_state),
            0b11,
        )
        await self._send_output(PortOutputSubCommand.START_SPEED_FOR_DEGREES_2, params)

    async def run_target(
        self,
        target_left: int,
        target_right: int,
        speed: float = 1.0,
        *,
        max_power: float = 1.0,
        end_state: MotorEndState = MotorEndState.BRAKE,
    ) -> None:
        """左右それぞれの絶対位置へ回転する."""
        params = struct.pack(
            "<iibBBB",
            target_left,
            target_right,
            _clamp_speed(abs(speed)),
            _clamp_power(max_power),
            int(end_state),
            0b11,
        )
        await self._send_output(PortOutputSubCommand.GOTO_ABSOLUTE_POSITION_2, params)

    async def stop(self) -> None:
        """両モーターを停止する."""
        params = struct.pack("<bbBB", 0, 0, 100, 0b11)
        await self._send_output(
            PortOutputSubCommand.START_SPEED_2, params, wait_complete=False
        )

    def _decode_value(self, data: bytes) -> tuple[Any, ...] | None:
        if self._current_mode == self.MODE_ANGLE and len(data) >= 8:
            left, right = struct.unpack("<ii", data[:8])
            return (left, right)
        return None
