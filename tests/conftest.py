"""テスト用の共通フィクスチャ."""

from __future__ import annotations

from collections.abc import Callable


class MockTransport:
    """BleTransport のモック — BLE なしでプロトコル層をテストする."""

    def __init__(self) -> None:
        self.written: list[bytes] = []
        self._notify_callback: Callable[[bytes], None] | None = None
        self._connected = True

    @property
    def is_connected(self) -> bool:
        return self._connected

    async def connect(self, **kwargs: object) -> None:
        self._connected = True

    async def disconnect(self) -> None:
        self._connected = False

    async def write(self, data: bytes) -> None:
        if not self._connected:
            raise ConnectionError("Not connected")
        self.written.append(data)

    def set_notify_handler(self, handler: Callable[[bytes], None]) -> None:
        self._notify_callback = handler

    def inject_notification(self, data: bytes) -> None:
        """テストからハブ通知をシミュレートする."""
        if self._notify_callback:
            self._notify_callback(data)

    async def __aenter__(self) -> MockTransport:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.disconnect()
