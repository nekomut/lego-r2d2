"""LWP3 メッセージクラス階層.

設計元:
- pylgbst: Downstream/Upstream 分類, struct ベースの encode/decode
- bricknil: __init_subclass__ による自動登録
- pybricksdev: 多段ディスパッチの parse_message
"""

from __future__ import annotations

import struct
from abc import ABC, abstractmethod
from typing import Any, ClassVar

from .consts import (
    AlertOperation,
    AlertPayload,
    AlertType,
    DeviceType,
    ErrorCode,
    HubAction,
    HubProperty,
    HubPropertyOperation,
    IOEvent,
    MessageType,
    PortInfoType,
    PortModeInfoType,
    PortOutputFeedbackStatus,
    PortOutputSubCommand,
)

# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------


class Message(ABC):
    """LWP3 メッセージ基底クラス.

    サブクラスで ``TYPE`` を宣言すると ``_registry`` に自動登録される。
    """

    TYPE: ClassVar[MessageType]
    _registry: ClassVar[dict[int, type[Message]]] = {}

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        # UpstreamMessage のサブクラスのみ登録 (parse_message で使う)
        # 同じ TYPE を持つ Downstream は登録しない (HubActions 等)
        if not hasattr(cls, "TYPE"):
            return
        try:
            _ = cls.TYPE
        except (TypeError, AttributeError):
            return
        # UpstreamMessage のサブクラスかどうかチェック
        # (UpstreamMessage 自身はまだ定義されていないので名前で判定)
        if any(
            base.__name__ == "UpstreamMessage"
            for base in cls.__mro__
            if base is not cls
        ):
            Message._registry[int(cls.TYPE)] = cls

    def encode(self) -> bytes:
        """メッセージをバイト列にエンコードする."""
        payload = self._encode_payload()
        total = len(payload) + 3  # length(1) + hub_id(1) + type(1) + payload
        if total > 126:
            # 2-byte length header (bit 7 set)
            total += 1
            b0 = (total & 0x7F) | 0x80
            b1 = (total >> 7) & 0xFF
            header = struct.pack("<BBB", b0, b1, 0x00) + struct.pack("<B", int(self.TYPE))
            return header + payload
        header = struct.pack("<BBB", total, 0x00, int(self.TYPE))
        return header + payload

    @abstractmethod
    def _encode_payload(self) -> bytes:
        ...

    def __repr__(self) -> str:
        attrs = {k: v for k, v in self.__dict__.items() if not k.startswith("_")}
        return f"{self.__class__.__name__}({attrs})"


class DownstreamMessage(Message, ABC):
    """PC -> Hub に送信するメッセージ."""

    needs_reply: ClassVar[bool] = False


class UpstreamMessage(Message, ABC):
    """Hub -> PC から受信するメッセージ."""

    def _encode_payload(self) -> bytes:
        raise NotImplementedError("Upstream messages are receive-only")

    @classmethod
    @abstractmethod
    def decode(cls, payload: bytes) -> UpstreamMessage:
        """ペイロード (ヘッダーを除いたバイト列) からデコードする."""
        ...


# ---------------------------------------------------------------------------
# Hub Properties (0x01)
# ---------------------------------------------------------------------------


class MsgHubPropertiesRequest(DownstreamMessage):
    """ハブプロパティの取得/設定要求."""

    TYPE = MessageType.HUB_PROPERTIES
    needs_reply = True

    def __init__(self, prop: HubProperty, operation: HubPropertyOperation) -> None:
        self.prop = prop
        self.operation = operation

    def _encode_payload(self) -> bytes:
        return struct.pack("<BB", int(self.prop), int(self.operation))

    def is_reply(self, msg: UpstreamMessage) -> bool:
        return isinstance(msg, MsgHubProperties) and msg.prop == self.prop


class MsgHubProperties(UpstreamMessage):
    """ハブプロパティの応答/更新通知."""

    TYPE = MessageType.HUB_PROPERTIES

    def __init__(
        self,
        prop: HubProperty,
        operation: HubPropertyOperation,
        value: bytes,
    ) -> None:
        self.prop = prop
        self.operation = operation
        self.value = value

    @classmethod
    def decode(cls, payload: bytes) -> MsgHubProperties:
        prop = HubProperty(payload[0])
        operation = HubPropertyOperation(payload[1])
        value = payload[2:]
        return cls(prop=prop, operation=operation, value=value)


# ---------------------------------------------------------------------------
# Hub Actions (0x02)
# ---------------------------------------------------------------------------


class MsgHubActionRequest(DownstreamMessage):
    """ハブアクション (電源オフ, 切断等)."""

    TYPE = MessageType.HUB_ACTIONS

    def __init__(self, action: HubAction) -> None:
        self.action = action

    def _encode_payload(self) -> bytes:
        return struct.pack("<B", int(self.action))


class MsgHubActionResponse(UpstreamMessage):
    """ハブアクション応答 (WILL_SWITCH_OFF 等)."""

    TYPE = MessageType.HUB_ACTIONS

    def __init__(self, action: HubAction) -> None:
        self.action = action

    @classmethod
    def decode(cls, payload: bytes) -> MsgHubActionResponse:
        return cls(action=HubAction(payload[0]))


# ---------------------------------------------------------------------------
# Hub Alerts (0x03)
# ---------------------------------------------------------------------------


class MsgHubAlertRequest(DownstreamMessage):
    """ハブアラート購読要求."""

    TYPE = MessageType.HUB_ALERTS

    def __init__(self, alert_type: AlertType, operation: AlertOperation) -> None:
        self.alert_type = alert_type
        self.operation = operation

    def _encode_payload(self) -> bytes:
        return struct.pack("<BB", int(self.alert_type), int(self.operation))


class MsgHubAlert(UpstreamMessage):
    """ハブアラート通知."""

    TYPE = MessageType.HUB_ALERTS

    def __init__(
        self, alert_type: AlertType, operation: AlertOperation, payload_val: AlertPayload
    ) -> None:
        self.alert_type = alert_type
        self.operation = operation
        self.payload_val = payload_val

    @classmethod
    def decode(cls, payload: bytes) -> MsgHubAlert:
        return cls(
            alert_type=AlertType(payload[0]),
            operation=AlertOperation(payload[1]),
            payload_val=AlertPayload(payload[2]),
        )


# ---------------------------------------------------------------------------
# Hub Attached I/O (0x04)
# ---------------------------------------------------------------------------


class MsgHubAttachedIO(UpstreamMessage):
    """デバイスの接続/切断通知."""

    TYPE = MessageType.HUB_ATTACHED_IO

    def __init__(
        self,
        port: int,
        event: IOEvent,
        device_type: DeviceType | None = None,
        port_a: int | None = None,
        port_b: int | None = None,
    ) -> None:
        self.port = port
        self.event = event
        self.device_type = device_type
        self.port_a = port_a
        self.port_b = port_b

    @classmethod
    def decode(cls, payload: bytes) -> MsgHubAttachedIO:
        port = payload[0]
        event = IOEvent(payload[1])
        device_type: DeviceType | None = None
        port_a: int | None = None
        port_b: int | None = None

        if event == IOEvent.ATTACHED:
            device_type = DeviceType(struct.unpack("<H", payload[2:4])[0])
        elif event == IOEvent.ATTACHED_VIRTUAL:
            device_type = DeviceType(struct.unpack("<H", payload[2:4])[0])
            port_a = payload[4]
            port_b = payload[5]
        # DETACHED: no extra data

        return cls(
            port=port,
            event=event,
            device_type=device_type,
            port_a=port_a,
            port_b=port_b,
        )


# ---------------------------------------------------------------------------
# Generic Error (0x05)
# ---------------------------------------------------------------------------


class MsgGenericError(UpstreamMessage):
    """エラー通知."""

    TYPE = MessageType.GENERIC_ERROR

    def __init__(self, command_type: int, error_code: ErrorCode) -> None:
        self.command_type = command_type
        self.error_code = error_code

    @classmethod
    def decode(cls, payload: bytes) -> MsgGenericError:
        return cls(command_type=payload[0], error_code=ErrorCode(payload[1]))


# ---------------------------------------------------------------------------
# Port Input Format Setup - Single (0x41)
# ---------------------------------------------------------------------------


class MsgPortInputFmtSetupSingle(DownstreamMessage):
    """センサーデータの購読設定."""

    TYPE = MessageType.PORT_INPUT_FMT_SETUP_SINGLE

    def __init__(
        self,
        port: int,
        mode: int,
        delta: int = 1,
        notify: bool = True,
    ) -> None:
        self.port = port
        self.mode = mode
        self.delta = delta
        self.notify = notify

    def _encode_payload(self) -> bytes:
        return struct.pack("<BBIB", self.port, self.mode, self.delta, int(self.notify))


# ---------------------------------------------------------------------------
# Port Value - Single (0x45)
# ---------------------------------------------------------------------------


class MsgPortValueSingle(UpstreamMessage):
    """センサー値通知 (単一モード)."""

    TYPE = MessageType.PORT_VALUE_SINGLE

    def __init__(self, port: int, value: bytes) -> None:
        self.port = port
        self.value = value

    @classmethod
    def decode(cls, payload: bytes) -> MsgPortValueSingle:
        return cls(port=payload[0], value=payload[1:])


# ---------------------------------------------------------------------------
# Port Input Format - Single (0x47)
# ---------------------------------------------------------------------------


class MsgPortInputFmtSingle(UpstreamMessage):
    """入力フォーマット確認応答."""

    TYPE = MessageType.PORT_INPUT_FMT_SINGLE

    def __init__(self, port: int, mode: int, delta: int, notify: bool) -> None:
        self.port = port
        self.mode = mode
        self.delta = delta
        self.notify = notify

    @classmethod
    def decode(cls, payload: bytes) -> MsgPortInputFmtSingle:
        port = payload[0]
        mode = payload[1]
        delta = struct.unpack("<I", payload[2:6])[0]
        notify = bool(payload[6])
        return cls(port=port, mode=mode, delta=delta, notify=notify)


# ---------------------------------------------------------------------------
# Port Output Command (0x81)
# ---------------------------------------------------------------------------


class MsgPortOutput(DownstreamMessage):
    """モーター/アクチュエータ制御コマンド."""

    TYPE = MessageType.PORT_OUTPUT_COMMAND

    STARTUP_EXECUTE = 0x10
    STARTUP_BUFFER = 0x00
    COMPLETION_FEEDBACK = 0x01
    COMPLETION_NO_FEEDBACK = 0x00

    def __init__(
        self,
        port: int,
        subcommand: PortOutputSubCommand | int,
        params: bytes = b"",
        *,
        wait_complete: bool = True,
        buffer: bool = False,
    ) -> None:
        self.port = port
        self.subcommand = int(subcommand)
        self.params = params
        self.wait_complete = wait_complete
        self.buffer = buffer

    def _encode_payload(self) -> bytes:
        startup = self.STARTUP_BUFFER if self.buffer else self.STARTUP_EXECUTE
        completion = self.COMPLETION_FEEDBACK if self.wait_complete else self.COMPLETION_NO_FEEDBACK
        flags = startup | completion
        return struct.pack("<BBB", self.port, flags, self.subcommand) + self.params


# ---------------------------------------------------------------------------
# Port Output Feedback (0x82)
# ---------------------------------------------------------------------------


class MsgPortOutputFeedback(UpstreamMessage):
    """コマンド実行結果の通知."""

    TYPE = MessageType.PORT_OUTPUT_FEEDBACK

    def __init__(self, port: int, status: int) -> None:
        self.port = port
        self.status = status

    @classmethod
    def decode(cls, payload: bytes) -> MsgPortOutputFeedback:
        return cls(port=payload[0], status=payload[1])

    @property
    def completed(self) -> bool:
        return bool(self.status & PortOutputFeedbackStatus.BUFFER_EMPTY_COMPLETED)


# ---------------------------------------------------------------------------
# Port Information Request (0x21)
# ---------------------------------------------------------------------------


class MsgPortInfoRequest(DownstreamMessage):
    """ポート情報の取得要求."""

    TYPE = MessageType.PORT_INFO_REQUEST

    def __init__(self, port: int, info_type: PortInfoType) -> None:
        self.port = port
        self.info_type = info_type

    def _encode_payload(self) -> bytes:
        return struct.pack("<BB", self.port, int(self.info_type))


# ---------------------------------------------------------------------------
# Port Mode Info Request (0x22)
# ---------------------------------------------------------------------------


class MsgPortModeInfoRequest(DownstreamMessage):
    """ポートモード情報の取得要求."""

    TYPE = MessageType.PORT_MODE_INFO_REQUEST

    def __init__(self, port: int, mode: int, info_type: PortModeInfoType) -> None:
        self.port = port
        self.mode = mode
        self.info_type = info_type

    def _encode_payload(self) -> bytes:
        return struct.pack("<BBB", self.port, self.mode, int(self.info_type))


# ---------------------------------------------------------------------------
# Port Information (0x43)
# ---------------------------------------------------------------------------


class MsgPortInfo(UpstreamMessage):
    """ポート情報の応答."""

    TYPE = MessageType.PORT_INFO

    def __init__(
        self,
        port: int,
        info_type: PortInfoType,
        data: bytes,
    ) -> None:
        self.port = port
        self.info_type = info_type
        self.data = data
        # MODE_INFO の場合は capabilities / mode_count / input/output mode bitmasks を解析
        self.capabilities: int | None = None
        self.mode_count: int | None = None
        self.input_modes: int | None = None
        self.output_modes: int | None = None
        if info_type == PortInfoType.MODE_INFO and len(data) >= 5:
            self.capabilities = data[0]
            self.mode_count = data[1]
            self.input_modes = struct.unpack("<H", data[2:4])[0]
            self.output_modes = struct.unpack("<H", data[4:6])[0]

    @classmethod
    def decode(cls, payload: bytes) -> MsgPortInfo:
        port = payload[0]
        info_type = PortInfoType(payload[1])
        return cls(port=port, info_type=info_type, data=payload[2:])


# ---------------------------------------------------------------------------
# Port Mode Information (0x44)
# ---------------------------------------------------------------------------


class MsgPortModeInfo(UpstreamMessage):
    """ポートモード情報の応答."""

    TYPE = MessageType.PORT_MODE_INFO

    def __init__(
        self,
        port: int,
        mode: int,
        info_type: PortModeInfoType,
        data: bytes,
    ) -> None:
        self.port = port
        self.mode = mode
        self.info_type = info_type
        self.data = data
        # NAME の場合は文字列に変換
        self.name: str | None = None
        if info_type == PortModeInfoType.NAME:
            self.name = data.rstrip(b"\x00").decode("ascii", errors="replace")

    @classmethod
    def decode(cls, payload: bytes) -> MsgPortModeInfo:
        port = payload[0]
        mode = payload[1]
        info_type = PortModeInfoType(payload[2])
        return cls(port=port, mode=mode, info_type=info_type, data=payload[3:])


# ---------------------------------------------------------------------------
# Port Value - Combined (0x46)
# ---------------------------------------------------------------------------


class MsgPortValueCombined(UpstreamMessage):
    """センサー値通知 (複合モード)."""

    TYPE = MessageType.PORT_VALUE_COMBINED

    def __init__(self, port: int, mode_mask: int, values: bytes) -> None:
        self.port = port
        self.mode_mask = mode_mask
        self.values = values

    @classmethod
    def decode(cls, payload: bytes) -> MsgPortValueCombined:
        port = payload[0]
        mode_mask = struct.unpack("<H", payload[1:3])[0]
        return cls(port=port, mode_mask=mode_mask, values=payload[3:])


# ---------------------------------------------------------------------------
# Port Input Format - Combined (0x48)
# ---------------------------------------------------------------------------


class MsgPortInputFmtCombined(UpstreamMessage):
    """複合入力フォーマット確認応答."""

    TYPE = MessageType.PORT_INPUT_FMT_COMBINED

    def __init__(self, port: int, data: bytes) -> None:
        self.port = port
        self.raw_data = data

    @classmethod
    def decode(cls, payload: bytes) -> MsgPortInputFmtCombined:
        return cls(port=payload[0], data=payload[1:])


# ---------------------------------------------------------------------------
# Virtual Port Setup (0x61)
# ---------------------------------------------------------------------------


class MsgVirtualPortSetup(DownstreamMessage):
    """仮想ポートの作成/破棄."""

    TYPE = MessageType.VIRTUAL_PORT_SETUP

    def __init__(
        self,
        *,
        connect: bool = True,
        port_a: int = 0,
        port_b: int = 0,
        virtual_port: int = 0,
    ) -> None:
        self.connect = connect
        self.port_a = port_a
        self.port_b = port_b
        self.virtual_port = virtual_port

    def _encode_payload(self) -> bytes:
        if self.connect:
            return struct.pack("<BBB", 0x01, self.port_a, self.port_b)
        return struct.pack("<BB", 0x00, self.virtual_port)
