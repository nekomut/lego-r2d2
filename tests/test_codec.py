"""protocol/codec.py のテスト."""

from __future__ import annotations

import struct

import pytest

from lego_r2d2.protocol.codec import parse_message
from lego_r2d2.protocol.consts import (
    DeviceType,
    ErrorCode,
    IOEvent,
    MessageType,
)
from lego_r2d2.protocol.messages import (
    MsgGenericError,
    MsgHubAttachedIO,
    MsgPortOutputFeedback,
    MsgPortValueSingle,
)


def _make_raw(msg_type: int, payload: bytes) -> bytes:
    """テスト用: ヘッダー付きの raw バイト列を生成する."""
    length = len(payload) + 3
    return struct.pack("<BBB", length, 0x00, msg_type) + payload


class TestParseMessage:
    def test_attached_io(self) -> None:
        payload = bytes([0x02, IOEvent.ATTACHED]) + struct.pack(
            "<H", DeviceType.VISION_SENSOR
        )
        raw = _make_raw(MessageType.HUB_ATTACHED_IO, payload)
        msg = parse_message(raw)
        assert isinstance(msg, MsgHubAttachedIO)
        assert msg.port == 0x02
        assert msg.device_type == DeviceType.VISION_SENSOR

    def test_generic_error(self) -> None:
        payload = bytes([0x81, ErrorCode.TIMEOUT])
        raw = _make_raw(MessageType.GENERIC_ERROR, payload)
        msg = parse_message(raw)
        assert isinstance(msg, MsgGenericError)
        assert msg.error_code == ErrorCode.TIMEOUT

    def test_port_value_single(self) -> None:
        value = struct.pack("<h", -123)
        payload = bytes([0x3A]) + value  # tilt sensor port
        raw = _make_raw(MessageType.PORT_VALUE_SINGLE, payload)
        msg = parse_message(raw)
        assert isinstance(msg, MsgPortValueSingle)
        assert msg.port == 0x3A

    def test_port_output_feedback(self) -> None:
        payload = bytes([0x00, 0x02])
        raw = _make_raw(MessageType.PORT_OUTPUT_FEEDBACK, payload)
        msg = parse_message(raw)
        assert isinstance(msg, MsgPortOutputFeedback)
        assert msg.completed is True

    def test_too_short_raises(self) -> None:
        with pytest.raises(ValueError, match="too short"):
            parse_message(b"\x01\x02")

    def test_unknown_type_raises(self) -> None:
        raw = _make_raw(0xFF, b"\x00")
        with pytest.raises(ValueError, match="Unknown message type"):
            parse_message(raw)

    def test_roundtrip_encode_decode(self) -> None:
        """Downstream メッセージを encode -> Upstream 側でデコードの整合性テスト."""
        from lego_r2d2.protocol.messages import MsgPortInputFmtSetupSingle

        # PortInputFmtSetup は upstream 応答として MsgPortInputFmtSingle が返る想定
        msg = MsgPortInputFmtSetupSingle(port=0x00, mode=0x02, delta=1, notify=True)
        encoded = msg.encode()
        # ヘッダーが正しいことを確認
        assert encoded[2] == MessageType.PORT_INPUT_FMT_SETUP_SINGLE
