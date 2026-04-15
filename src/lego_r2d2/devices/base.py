"""デバイス (ペリフェラル) 基底クラス.

設計元:
- bricknil: __init_subclass__ によるデバイスタイプ自動登録
- pylgbst: subscribe/unsubscribe コールバックパターン
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

from ..protocol.consts import DeviceType, PortOutputSubCommand
from ..protocol.messages import MsgPortInputFmtSetupSingle, MsgPortOutput

if TYPE_CHECKING:
    from ..hub.movehub import MoveHub

# DeviceType -> Device サブクラスのマッピング (自動登録)
_device_type_map: dict[DeviceType, type[Device]] = {}


class Device:
    """全ペリフェラルの基底クラス.

    サブクラスで ``DEVICE_TYPES`` タプルを宣言すると、
    対応する DeviceType -> クラスのマッピングが自動的に登録される。
    """

    DEVICE_TYPES: tuple[DeviceType, ...] = ()

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        for dt in cls.DEVICE_TYPES:
            _device_type_map[dt] = cls

    def __init__(self, hub: MoveHub, port: int, device_type: DeviceType) -> None:
        self.hub = hub
        self.port = port
        self.device_type = device_type
        self._subscribers: dict[int, set[Callable[..., Any]]] = {}
        self._current_mode: int | None = None

    async def subscribe(
        self,
        callback: Callable[..., Any],
        mode: int = 0,
        delta: int = 1,
    ) -> None:
        """センサー値の更新を購読する."""
        if mode not in self._subscribers:
            self._subscribers[mode] = set()
        self._subscribers[mode].add(callback)
        await self._set_input_mode(mode, delta=delta, notify=True)

    async def unsubscribe(self, callback: Callable[..., Any]) -> None:
        """購読を解除する."""
        for mode, subs in list(self._subscribers.items()):
            subs.discard(callback)
            if not subs:
                await self._set_input_mode(mode, notify=False)
                del self._subscribers[mode]

    async def _set_input_mode(
        self, mode: int, delta: int = 1, *, notify: bool = True
    ) -> None:
        msg = MsgPortInputFmtSetupSingle(
            port=self.port, mode=mode, delta=delta, notify=notify
        )
        await self.hub.send(msg)
        self._current_mode = mode if notify else None

    async def _send_output(
        self,
        subcmd: PortOutputSubCommand | int,
        params: bytes = b"",
        *,
        wait_complete: bool = True,
    ) -> None:
        msg = MsgPortOutput(
            port=self.port,
            subcommand=subcmd,
            params=params,
            wait_complete=wait_complete,
        )
        await self.hub.send(msg)

    def handle_port_value(self, value_data: bytes) -> None:
        """ポートデータを受信した時に呼ばれる."""
        values = self._decode_value(value_data)
        if values is not None:
            mode = self._current_mode or 0
            for cb in self._subscribers.get(mode, set()).copy():
                cb(*values)

    @asynccontextmanager
    async def stream(
        self,
        mode: int = 0,
        delta: int = 1,
        maxsize: int = 0,
    ) -> AsyncIterator[asyncio.Queue[tuple[Any, ...]]]:
        """センサー値を async for で受け取るためのストリーム.

        Usage::

            async with sensor.stream(mode=0) as queue:
                async for values in queue_iter(queue):
                    print(values)

        より簡潔には :meth:`values` を使用::

            async for (roll, pitch) in tilt.values(mode=0):
                print(roll, pitch)
        """
        queue: asyncio.Queue[tuple[Any, ...]] = asyncio.Queue(maxsize=maxsize)

        def _enqueue(*args: Any) -> None:
            try:
                queue.put_nowait(args)
            except asyncio.QueueFull:
                # 古いデータを破棄して最新を入れる
                import contextlib

                with contextlib.suppress(asyncio.QueueEmpty):
                    queue.get_nowait()
                queue.put_nowait(args)

        await self.subscribe(_enqueue, mode=mode, delta=delta)
        try:
            yield queue
        finally:
            await self.unsubscribe(_enqueue)

    async def values(
        self,
        mode: int = 0,
        delta: int = 1,
        maxsize: int = 0,
    ) -> AsyncIterator[tuple[Any, ...]]:
        """センサー値を async for で逐次受け取る.

        Usage::

            async for (roll, pitch) in tilt.values(mode=0):
                print(roll, pitch)

        ループを抜けると自動的に購読解除される。
        """
        async with self.stream(mode=mode, delta=delta, maxsize=maxsize) as queue:
            while True:
                value = await queue.get()
                yield value

    def _decode_value(self, data: bytes) -> tuple[Any, ...] | None:
        """サブクラスでオーバーライドしてセンサー値をデコードする."""
        return None

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} port=0x{self.port:02x} type={self.device_type.name}>"


def create_device(hub: MoveHub, port: int, device_type_id: int) -> Device:
    """DeviceType に基づいて適切な Device サブクラスを生成する."""
    try:
        dt = DeviceType(device_type_id)
    except ValueError:
        dt = DeviceType.UNKNOWN

    cls = _device_type_map.get(dt, Device)
    return cls(hub, port, dt)
