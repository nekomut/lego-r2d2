"""電圧・電流センサー."""

from __future__ import annotations

import struct
from typing import Any

from ..protocol.consts import DeviceType
from .base import Device


class VoltageSensor(Device):
    """ハブ内蔵電圧センサー."""

    DEVICE_TYPES = (DeviceType.VOLTAGE,)

    # Move Hub のバッテリー電圧は raw 値 (0-3893) を 0-9.6V にマッピング
    MAX_RAW = 3893
    MAX_VOLTAGE = 9.6

    def _decode_value(self, data: bytes) -> tuple[Any, ...] | None:
        if len(data) >= 2:
            raw = struct.unpack("<H", data[:2])[0]
            voltage = raw / self.MAX_RAW * self.MAX_VOLTAGE
            return (round(voltage, 2),)
        return None


class CurrentSensor(Device):
    """ハブ内蔵電流センサー."""

    DEVICE_TYPES = (DeviceType.CURRENT,)

    # Move Hub の電流は raw 値 (0-4095) を 0-2444mA にマッピング
    MAX_RAW = 4095
    MAX_CURRENT_MA = 2444

    def _decode_value(self, data: bytes) -> tuple[Any, ...] | None:
        if len(data) >= 2:
            raw = struct.unpack("<H", data[:2])[0]
            current_ma = raw / self.MAX_RAW * self.MAX_CURRENT_MA
            return (round(current_ma, 1),)
        return None
