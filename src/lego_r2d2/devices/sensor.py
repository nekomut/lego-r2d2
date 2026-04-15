"""センサーデバイス."""

from __future__ import annotations

import struct
from typing import Any

from ..protocol.consts import DeviceType
from .base import Device


class TiltSensor(Device):
    """内蔵チルト (加速度) センサー."""

    DEVICE_TYPES = (DeviceType.TILT_INTERNAL,)

    MODE_2AXIS_ANGLE = 0x00  # roll, pitch
    MODE_2AXIS_SIMPLE = 0x01  # 方向 (上/下/左/右 等)
    MODE_3AXIS_SIMPLE = 0x02
    MODE_BUMP_COUNT = 0x03  # 衝撃カウント
    MODE_3AXIS_ACCEL = 0x04  # 3軸加速度

    def _decode_value(self, data: bytes) -> tuple[Any, ...] | None:
        if self._current_mode == self.MODE_2AXIS_ANGLE and len(data) >= 2:
            roll, pitch = struct.unpack("<bb", data[:2])
            return (roll, pitch)
        if self._current_mode == self.MODE_BUMP_COUNT and len(data) >= 4:
            count = struct.unpack("<I", data[:4])[0]
            return (count,)
        if self._current_mode == self.MODE_3AXIS_ACCEL and len(data) >= 3:
            x, y, z = struct.unpack("<bbb", data[:3])
            return (x, y, z)
        if self._current_mode == self.MODE_2AXIS_SIMPLE and len(data) >= 1:
            return (data[0],)
        if self._current_mode == self.MODE_3AXIS_SIMPLE and len(data) >= 1:
            return (data[0],)
        return None


class TiltSensorExternal(Device):
    """外部チルトセンサー."""

    DEVICE_TYPES = (DeviceType.TILT_EXTERNAL,)

    def _decode_value(self, data: bytes) -> tuple[Any, ...] | None:
        if len(data) >= 2:
            roll, pitch = struct.unpack("<bb", data[:2])
            return (roll, pitch)
        return None


class VisionSensor(Device):
    """BOOST 色・距離センサー."""

    DEVICE_TYPES = (DeviceType.VISION_SENSOR,)

    MODE_COLOR = 0x00
    MODE_DISTANCE = 0x01
    MODE_COUNT = 0x02
    MODE_REFLECT = 0x03
    MODE_AMBIENT = 0x04
    MODE_COLOR_DISTANCE = 0x08
    MODE_RGB = 0x06

    def _decode_value(self, data: bytes) -> tuple[Any, ...] | None:
        if self._current_mode == self.MODE_COLOR and len(data) >= 1:
            return (data[0],)
        if self._current_mode == self.MODE_DISTANCE and len(data) >= 1:
            return (data[0],)
        if self._current_mode == self.MODE_COLOR_DISTANCE and len(data) >= 4:
            color = data[0]
            distance = data[1]
            partial = data[3]
            return (color, distance + partial / 10.0)
        if self._current_mode == self.MODE_RGB and len(data) >= 6:
            r, g, b = struct.unpack("<HHH", data[:6])
            return (r, g, b)
        if self._current_mode == self.MODE_REFLECT and len(data) >= 1:
            return (data[0],)
        if self._current_mode == self.MODE_AMBIENT and len(data) >= 1:
            return (data[0],)
        if self._current_mode == self.MODE_COUNT and len(data) >= 4:
            return (struct.unpack("<I", data[:4])[0],)
        return None
