"""LED デバイス."""

from __future__ import annotations

import struct

from ..protocol.consts import Color, DeviceType, PortOutputSubCommand
from .base import Device


class LEDRGB(Device):
    """ハブの RGB LED."""

    DEVICE_TYPES = (DeviceType.RGB_LIGHT,)

    MODE_COLOR = 0x00
    MODE_RGB = 0x01

    async def set_color(self, color: Color) -> None:
        """プリセットカラーを設定する."""
        params = struct.pack("<BB", self.MODE_COLOR, int(color))
        await self._send_output(PortOutputSubCommand.WRITE_DIRECT_MODE_DATA, params)

    async def set_rgb(self, red: int, green: int, blue: int) -> None:
        """RGB 値を直接設定する (各 0-255)."""
        params = struct.pack("<BBBB", self.MODE_RGB, red & 0xFF, green & 0xFF, blue & 0xFF)
        await self._send_output(PortOutputSubCommand.WRITE_DIRECT_MODE_DATA, params)

    async def off(self) -> None:
        """LED を消す."""
        await self.set_color(Color.NONE)
