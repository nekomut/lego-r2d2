"""R2-D2 (75253 Droid Commander) の高レベル制御 API.

MoveHub をラップして、R2-D2 固有の動作を直感的なメソッドで提供する。

ポートマッピング (75253):
  - A (0x00): 左脚モーター
  - B (0x01): 右脚モーター
  - C (0x02): 色・距離センサー
  - D (0x03): 頭部モーター (外部タコモーター)
  - AB (0x10): 脚ペアモーター (仮想ポート)
"""

from __future__ import annotations

import asyncio

from ..hub.movehub import MoveHub
from ..protocol.consts import Color


class R2D2:
    """LEGO R2-D2 (75253) の高レベル制御クラス.

    Usage::

        async with R2D2() as r2:
            await r2.set_led_color(Color.BLUE)
            await r2.walk_forward(3.0, speed=0.5)
            await r2.look_left()
    """

    # 頭部モーターのキャリブレーション用定数
    HEAD_CENTER = 0
    HEAD_LEFT_DEGREES = -90
    HEAD_RIGHT_DEGREES = 90

    def __init__(self, hub: MoveHub | None = None) -> None:
        self._hub = hub or MoveHub()
        self._owns_hub = hub is None
        self._head_calibrated = False

    # ----- 接続管理 -----

    async def connect(self, **kwargs: object) -> None:
        """R2-D2 に接続する."""
        await self._hub.connect(**kwargs)  # type: ignore[arg-type]
        await self._calibrate_head()

    async def disconnect(self) -> None:
        """切断する."""
        await self._hub.disconnect()

    @property
    def hub(self) -> MoveHub:
        """内部の MoveHub インスタンスを返す."""
        return self._hub

    # ----- 歩行 -----

    async def walk_forward(self, seconds: float, speed: float = 0.5) -> None:
        """前進する."""
        ms = int(seconds * 1000)
        await self._hub.motor_ab.run_time(ms, speed_left=speed, speed_right=speed)

    async def walk_backward(self, seconds: float, speed: float = 0.5) -> None:
        """後退する."""
        ms = int(seconds * 1000)
        await self._hub.motor_ab.run_time(ms, speed_left=-speed, speed_right=-speed)

    async def walk_stop(self) -> None:
        """歩行を停止する."""
        await self._hub.motor_ab.stop()

    # ----- 旋回 -----

    async def turn_left(self, degrees: int = 90, speed: float = 0.5) -> None:
        """左に旋回する (左脚後退, 右脚前進)."""
        await self._hub.motor_ab.run_angle(
            degrees, speed_left=-speed, speed_right=speed
        )

    async def turn_right(self, degrees: int = 90, speed: float = 0.5) -> None:
        """右に旋回する (左脚前進, 右脚後退)."""
        await self._hub.motor_ab.run_angle(
            degrees, speed_left=speed, speed_right=-speed
        )

    # ----- 頭部 -----

    async def turn_head(self, degrees: int, speed: float = 0.5) -> None:
        """頭部を指定角度だけ回転する."""
        head = self._hub.port_d
        if head is None:
            raise RuntimeError("Head motor (port D) not connected")
        from ..devices.motor import EncodedMotor

        if isinstance(head, EncodedMotor):
            await head.run_angle(degrees, speed=speed)

    async def look_left(self, speed: float = 0.5) -> None:
        """頭部を左に向ける."""
        head = self._hub.port_d
        if head is None:
            raise RuntimeError("Head motor (port D) not connected")
        from ..devices.motor import EncodedMotor

        if isinstance(head, EncodedMotor):
            await head.run_target(self.HEAD_LEFT_DEGREES, speed=speed)

    async def look_right(self, speed: float = 0.5) -> None:
        """頭部を右に向ける."""
        head = self._hub.port_d
        if head is None:
            raise RuntimeError("Head motor (port D) not connected")
        from ..devices.motor import EncodedMotor

        if isinstance(head, EncodedMotor):
            await head.run_target(self.HEAD_RIGHT_DEGREES, speed=speed)

    async def look_center(self, speed: float = 0.5) -> None:
        """頭部を正面に戻す."""
        head = self._hub.port_d
        if head is None:
            raise RuntimeError("Head motor (port D) not connected")
        from ..devices.motor import EncodedMotor

        if isinstance(head, EncodedMotor):
            await head.run_target(self.HEAD_CENTER, speed=speed)

    # ----- LED -----

    async def set_led_color(self, color: Color) -> None:
        """LED の色を変更する."""
        await self._hub.led.set_color(color)

    async def set_led_rgb(self, red: int, green: int, blue: int) -> None:
        """LED の RGB 値を直接設定する."""
        await self._hub.led.set_rgb(red, green, blue)

    # ----- チルト -----

    async def get_tilt(self) -> tuple[int, int] | None:
        """現在のチルト角 (roll, pitch) を取得する.

        事前に subscribe が必要。None の場合はデータ未受信。
        """
        # TiltSensor の最新値を取得するシンプルな方法:
        # subscribe + asyncio.Event でワンショット取得
        result: tuple[int, int] | None = None
        event = asyncio.Event()

        def _on_tilt(roll: int, pitch: int) -> None:
            nonlocal result
            result = (roll, pitch)
            event.set()

        sensor = self._hub.tilt_sensor
        await sensor.subscribe(_on_tilt, mode=sensor.MODE_2AXIS_ANGLE)
        try:
            await asyncio.wait_for(event.wait(), timeout=2.0)
        except asyncio.TimeoutError:
            pass
        finally:
            await sensor.unsubscribe(_on_tilt)
        return result

    # ----- キャリブレーション -----

    async def _calibrate_head(self) -> None:
        """頭部モーターのエンコーダーをリセットする."""
        head = self._hub.port_d
        if head is None:
            return
        from ..devices.motor import EncodedMotor

        if isinstance(head, EncodedMotor):
            await head.preset_encoder(0)
            self._head_calibrated = True

    # ----- コンテキストマネージャ -----

    async def __aenter__(self) -> R2D2:
        await self.connect()
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.disconnect()
