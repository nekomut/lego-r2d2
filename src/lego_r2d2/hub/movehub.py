"""Move Hub — LEGO Boost ハブの制御クラス.

pylgbst の Hub/MoveHub を asyncio ネイティブで再設計。
- asyncio.Lock で送信排他 (pylgbst の「Pending request」エラーを防止)
- asyncio.Future で同期応答待ち (pylgbst の queue.Queue(1) の代替)
- call_soon_threadsafe で BLE 通知スレッドとの安全な橋渡し
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from typing import Any

from ..ble.transport import BleTransport
from ..devices.base import Device, create_device
from ..devices.led import LEDRGB
from ..devices.motor import EncodedMotor, PairedMotor
from ..devices.power import CurrentSensor, VoltageSensor
from ..devices.sensor import TiltSensor
from ..protocol.codec import parse_message
from ..protocol.consts import (
    AlertOperation,
    AlertType,
    DeviceType,
    HubAction,
    HubProperty,
    HubPropertyOperation,
    IOEvent,
    PortID,
)
from ..protocol.messages import (
    DownstreamMessage,
    MsgHubActionRequest,
    MsgHubAlert,
    MsgHubAlertRequest,
    MsgHubAttachedIO,
    MsgHubProperties,
    MsgHubPropertiesRequest,
    MsgPortOutputFeedback,
    MsgPortValueSingle,
    MsgVirtualPortSetup,
)

log = logging.getLogger(__name__)


class MoveHub:
    """LEGO Move Hub の asyncio ネイティブな制御クラス.

    Usage::

        async with MoveHub() as hub:
            await hub.led.set_color(Color.GREEN)
            await hub.motor_a.run_time(2000, speed=0.5)
    """

    def __init__(self, transport: BleTransport | None = None) -> None:
        self._transport = transport or BleTransport()
        self._devices: dict[int, Device] = {}
        self._send_lock = asyncio.Lock()
        self._feedback_futures: dict[int, asyncio.Future[MsgPortOutputFeedback]] = {}
        self._property_futures: dict[int, asyncio.Future[bytes]] = {}
        self._ready = asyncio.Event()
        self._loop: asyncio.AbstractEventLoop | None = None
        # コールバック
        self._button_callbacks: list[Callable[[bool], Any]] = []
        self._alert_callbacks: list[Callable[[AlertType, bool], Any]] = []

    # ----- 接続管理 -----

    async def connect(
        self,
        *,
        name: str | None = None,
        address: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        """Move Hub に BLE 接続する."""
        self._loop = asyncio.get_running_loop()
        self._transport.set_notify_handler(self._on_notification)
        await self._transport.connect(name=name, address=address, timeout=timeout)
        await self._wait_builtin_devices(timeout=10.0)
        await self._setup_virtual_port_ab()
        # アラート購読
        for alert_type in AlertType:
            await self.send(
                MsgHubAlertRequest(
                    alert_type=alert_type,
                    operation=AlertOperation.ENABLE_UPDATES,
                )
            )
        # ボタンイベント購読
        await self.send(
            MsgHubPropertiesRequest(
                prop=HubProperty.BUTTON,
                operation=HubPropertyOperation.ENABLE_UPDATES,
            )
        )
        self._ready.set()
        log.info("MoveHub ready — devices: %s", list(self._devices.keys()))

    async def disconnect(self) -> None:
        """切断する."""
        import contextlib

        with contextlib.suppress(Exception):
            await self.send(MsgHubActionRequest(action=HubAction.DISCONNECT))
        await self._transport.disconnect()

    async def reconnect(
        self,
        *,
        max_retries: int = 5,
        base_delay: float = 1.0,
        max_delay: float = 30.0,
    ) -> None:
        """切断後に再接続し、デバイス状態を復元する.

        BLE レベルの再接続 -> 内蔵デバイス待ち -> 仮想ポート再作成 ->
        センサー購読の再登録を自動的に行う。
        """
        # 再接続前の購読状態を記憶
        subscriptions = self._collect_subscriptions()

        # デバイスリストをクリア (ハブが再度 AttachedIO を送ってくる)
        self._devices.clear()

        # BLE 再接続
        self._transport.set_notify_handler(self._on_notification)
        await self._transport.reconnect(
            max_retries=max_retries,
            base_delay=base_delay,
            max_delay=max_delay,
        )

        # デバイス再検出
        await self._wait_builtin_devices(timeout=10.0)
        await self._setup_virtual_port_ab()

        # アラート再購読
        for alert_type in AlertType:
            await self.send(
                MsgHubAlertRequest(
                    alert_type=alert_type,
                    operation=AlertOperation.ENABLE_UPDATES,
                )
            )
        # ボタン再購読
        await self.send(
            MsgHubPropertiesRequest(
                prop=HubProperty.BUTTON,
                operation=HubPropertyOperation.ENABLE_UPDATES,
            )
        )

        # センサー購読の復元
        await self._restore_subscriptions(subscriptions)

        self._ready.set()
        log.info("Reconnected — devices: %s", list(self._devices.keys()))

    def _collect_subscriptions(
        self,
    ) -> list[tuple[int, int, set[Callable[..., Any]]]]:
        """全デバイスの購読状態を収集する."""
        result: list[tuple[int, int, set[Callable[..., Any]]]] = []
        for port, device in self._devices.items():
            for mode, callbacks in device._subscribers.items():
                if callbacks:
                    result.append((port, mode, callbacks.copy()))
        return result

    async def _restore_subscriptions(
        self,
        subscriptions: list[tuple[int, int, set[Callable[..., Any]]]],
    ) -> None:
        """購読状態を新しいデバイスに復元する."""
        for port, mode, callbacks in subscriptions:
            device = self._devices.get(port)
            if device is None:
                log.warning("Cannot restore subscription: port 0x%02x not found", port)
                continue
            for cb in callbacks:
                await device.subscribe(cb, mode=mode)

    async def switch_off(self) -> None:
        """ハブの電源を切る."""
        await self.send(MsgHubActionRequest(action=HubAction.SWITCH_OFF))

    # ----- メッセージ送信 -----

    async def send(self, msg: DownstreamMessage) -> None:
        """メッセージをハブに送信する."""
        async with self._send_lock:
            await self._transport.write(msg.encode())

    async def send_wait_feedback(self, msg: DownstreamMessage, port: int) -> None:
        """メッセージを送信し、Port Output Feedback を待つ."""
        future: asyncio.Future[MsgPortOutputFeedback] = asyncio.get_running_loop().create_future()
        self._feedback_futures[port] = future
        try:
            async with self._send_lock:
                await self._transport.write(msg.encode())
            await asyncio.wait_for(future, timeout=30.0)
        finally:
            self._feedback_futures.pop(port, None)

    # ----- BLE 通知ハンドラ -----

    def _on_notification(self, data: bytes) -> None:
        """BLE 通知のコールバック (bleak のスレッドから呼ばれる)."""
        try:
            msg = parse_message(data)
        except Exception:
            log.debug("Failed to parse: %s", data.hex())
            return

        if self._loop is None:
            return

        if isinstance(msg, MsgHubAttachedIO):
            self._loop.call_soon_threadsafe(self._handle_attached_io, msg)
        elif isinstance(msg, MsgPortValueSingle):
            self._loop.call_soon_threadsafe(self._handle_port_value, msg)
        elif isinstance(msg, MsgPortOutputFeedback):
            self._loop.call_soon_threadsafe(self._handle_output_feedback, msg)
        elif isinstance(msg, MsgHubProperties):
            self._loop.call_soon_threadsafe(self._handle_hub_properties, msg)
        elif isinstance(msg, MsgHubAlert):
            self._loop.call_soon_threadsafe(self._handle_hub_alert, msg)
        else:
            log.debug("Unhandled message: %s", msg)

    def _handle_attached_io(self, msg: MsgHubAttachedIO) -> None:
        if msg.event in (IOEvent.ATTACHED, IOEvent.ATTACHED_VIRTUAL):
            if msg.device_type is not None:
                if msg.event == IOEvent.ATTACHED_VIRTUAL:
                    # 仮想ポートは PairedMotor として作成
                    device: Device = PairedMotor(self, msg.port, msg.device_type)
                else:
                    device = create_device(self, msg.port, int(msg.device_type))
                self._devices[msg.port] = device
                log.debug("Attached: port=0x%02x type=%s", msg.port, msg.device_type.name)
        elif msg.event == IOEvent.DETACHED:
            removed = self._devices.pop(msg.port, None)
            if removed:
                log.debug("Detached: port=0x%02x", msg.port)

    def _handle_port_value(self, msg: MsgPortValueSingle) -> None:
        device = self._devices.get(msg.port)
        if device:
            device.handle_port_value(msg.value)

    def _handle_output_feedback(self, msg: MsgPortOutputFeedback) -> None:
        future = self._feedback_futures.get(msg.port)
        if future and not future.done() and msg.completed:
            future.set_result(msg)

    def _handle_hub_properties(self, msg: MsgHubProperties) -> None:
        # get_property() の応答を解決
        future = self._property_futures.get(int(msg.prop))
        if future and not future.done():
            future.set_result(msg.value)
        # ボタンイベント通知
        if msg.prop == HubProperty.BUTTON:
            pressed = bool(msg.value[0]) if msg.value else False
            for cb in self._button_callbacks:
                cb(pressed)

    def _handle_hub_alert(self, msg: MsgHubAlert) -> None:
        from ..protocol.consts import AlertPayload

        is_alert = msg.payload_val == AlertPayload.ALERT
        log.warning("Hub alert: %s = %s", msg.alert_type.name, "ALERT" if is_alert else "OK")
        for cb in self._alert_callbacks:
            cb(msg.alert_type, is_alert)

    # ----- 内蔵デバイス待ち -----

    async def _wait_builtin_devices(self, timeout: float = 10.0) -> None:
        """内蔵デバイスの AttachedIO 通知を待つ."""
        builtin_ports = {
            PortID.A, PortID.B,
            PortID.LED, PortID.TILT_SENSOR,
            PortID.CURRENT, PortID.VOLTAGE,
        }
        deadline = asyncio.get_event_loop().time() + timeout
        while not builtin_ports.issubset(self._devices.keys()):
            remaining = deadline - asyncio.get_event_loop().time()
            if remaining <= 0:
                missing = builtin_ports - set(self._devices.keys())
                log.warning("Builtin device timeout — missing ports: %s", missing)
                break
            await asyncio.sleep(0.1)

    async def _setup_virtual_port_ab(self) -> None:
        """motor_AB 用の仮想ペアポートを BLE 経由で作成する."""
        if PortID.AB in self._devices:
            return
        a = self._devices.get(PortID.A)
        b = self._devices.get(PortID.B)
        if not (a and b):
            return
        # ハブに仮想ポート作成コマンドを送信
        msg = MsgVirtualPortSetup(connect=True, port_a=PortID.A, port_b=PortID.B)
        await self.send(msg)
        # ハブからの AttachedIO (ATTACHED_VIRTUAL) 通知を待つ
        deadline = asyncio.get_event_loop().time() + 3.0
        while PortID.AB not in self._devices:
            remaining = deadline - asyncio.get_event_loop().time()
            if remaining <= 0:
                # フォールバック: ローカルに PairedMotor を作成
                self._devices[PortID.AB] = PairedMotor(
                    self, PortID.AB, DeviceType.MOTOR_INTERNAL_TACHO
                )
                log.debug("Virtual port AB: created locally (no hub response)")
                break
            await asyncio.sleep(0.1)

    # ----- デバイスプロパティ -----

    def _get_device(self, port: int, expected_type: type[Device]) -> Any:
        device = self._devices.get(port)
        if device is None:
            raise RuntimeError(f"No device on port 0x{port:02x}")
        return device

    @property
    def motor_a(self) -> EncodedMotor:
        return self._get_device(PortID.A, EncodedMotor)

    @property
    def motor_b(self) -> EncodedMotor:
        return self._get_device(PortID.B, EncodedMotor)

    @property
    def motor_ab(self) -> PairedMotor:
        return self._get_device(PortID.AB, PairedMotor)

    @property
    def led(self) -> LEDRGB:
        return self._get_device(PortID.LED, LEDRGB)

    @property
    def tilt_sensor(self) -> TiltSensor:
        return self._get_device(PortID.TILT_SENSOR, TiltSensor)

    @property
    def current(self) -> CurrentSensor:
        return self._get_device(PortID.CURRENT, CurrentSensor)

    @property
    def voltage(self) -> VoltageSensor:
        return self._get_device(PortID.VOLTAGE, VoltageSensor)

    @property
    def port_c(self) -> Device | None:
        return self._devices.get(PortID.C)

    @property
    def port_d(self) -> Device | None:
        return self._devices.get(PortID.D)

    # ----- ハブ情報 -----

    async def get_property(self, prop: HubProperty, timeout: float = 5.0) -> bytes:
        """ハブプロパティを取得する."""
        future: asyncio.Future[bytes] = asyncio.get_running_loop().create_future()
        self._property_futures[int(prop)] = future
        try:
            msg = MsgHubPropertiesRequest(
                prop=prop, operation=HubPropertyOperation.REQUEST_UPDATE
            )
            await self.send(msg)
            return await asyncio.wait_for(future, timeout=timeout)
        finally:
            self._property_futures.pop(int(prop), None)

    def on_button(self, callback: Callable[[bool], Any]) -> None:
        """ボタンイベントのコールバックを登録する."""
        self._button_callbacks.append(callback)

    def on_alert(self, callback: Callable[[AlertType, bool], Any]) -> None:
        """ハブアラートのコールバックを登録する."""
        self._alert_callbacks.append(callback)

    # ----- コンテキストマネージャ -----

    async def __aenter__(self) -> MoveHub:
        await self.connect()
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.disconnect()
