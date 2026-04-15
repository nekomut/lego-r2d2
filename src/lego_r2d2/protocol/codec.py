"""LWP3 メッセージのパース (受信バイト列 -> UpstreamMessage)."""

from __future__ import annotations

from .messages import Message, UpstreamMessage


def parse_message(data: bytes | bytearray) -> UpstreamMessage:
    """受信バイト列を適切な UpstreamMessage サブクラスにデコードする.

    BrickNIL の __init_subclass__ 自動登録 + pybricksdev の多段ディスパッチを組合せ、
    メッセージタイプに応じた具象クラスの decode() を呼び出す。
    """
    if len(data) < 3:
        raise ValueError(f"Message too short: {len(data)} bytes")

    # Length field: 1 byte or 2 bytes (bit 7 of first byte set)
    if data[0] & 0x80:
        # 2-byte length
        if len(data) < 4:
            raise ValueError(f"2-byte header but only {len(data)} bytes")
        msg_type = data[3]
        payload = data[4:]
    else:
        msg_type = data[2]
        payload = data[3:]

    cls = Message._registry.get(msg_type)
    if cls is None:
        raise ValueError(f"Unknown message type: 0x{msg_type:02x}")

    if not hasattr(cls, "decode"):
        raise ValueError(f"Message type 0x{msg_type:02x} ({cls.__name__}) has no decode()")

    return cls.decode(payload)  # type: ignore[attr-defined]
