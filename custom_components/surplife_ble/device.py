"""BLE client for a SURPLIFE / Zengge IOTBT light chain."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import logging

from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
from bleak.exc import BleakError
from bleak_retry_connector import (
    BleakClientWithServiceCache,
    establish_connection,
)

from .protocol import (
    CMD_POWER_OFF,
    CMD_POWER_ON,
    CMD_QUERY_STATE,
    FRAME_HELLO,
    MANUFACTURER_ID,
    NOTIFY_UUID,
    WRITE_UUID,
    NotificationAssembler,
    SurplifeState,
    build_frame,
    cmd_channels,
    cmd_effect,
    MODE_EFFECT,
    MODE_STATIC,
    parse_advertisement,
)

_LOGGER = logging.getLogger(__name__)

DISCONNECT_DELAY = 60.0
STATE_TIMEOUT = 3.0


class SurplifeDevice:
    """Keeps a short-lived connection and the last known state."""

    def __init__(self, ble_device: BLEDevice) -> None:
        self._ble_device = ble_device
        self._client: BleakClientWithServiceCache | None = None
        self._lock = asyncio.Lock()
        self._seq = 0
        self._assembler = NotificationAssembler()
        self._disconnect_timer: asyncio.TimerHandle | None = None
        self._callbacks: list[Callable[[], None]] = []
        self._state_event = asyncio.Event()
        self.state = SurplifeState()
        # last channel values where not both were 0, restored on power-on
        self._last_lit: tuple[int, int] = (100, 100)
        # effect brightness is not reported by the chain, keep it locally
        self.effect_brightness: int = 100

    @property
    def address(self) -> str:
        return self._ble_device.address

    @property
    def name(self) -> str:
        return self._ble_device.name or self._ble_device.address

    def register_callback(self, cb: Callable[[], None]) -> Callable[[], None]:
        self._callbacks.append(cb)
        return lambda: self._callbacks.remove(cb)

    def _fire(self) -> None:
        for cb in list(self._callbacks):
            cb()

    def update_from_advertisement(
        self, ble_device: BLEDevice, adv: AdvertisementData
    ) -> None:
        """Passive state from scan responses (only sent while not connected)."""
        self._ble_device = ble_device
        mfr = adv.manufacturer_data.get(MANUFACTURER_ID)
        if mfr and (state := parse_advertisement(mfr)) and self._client is None:
            if state != self.state:
                self.state = state
                self._remember_lit()
                self._fire()

    # --- commands -------------------------------------------------------

    async def turn_on(self) -> None:
        await self._send(CMD_POWER_ON)
        self.state.power = True
        # With both channels at 0 the chain is "on" but dark: restore the
        # last values that were not both 0 (100/100 if none known yet).
        if (
            self.state.mode != MODE_EFFECT
            and not self.state.c1
            and not self.state.c2
        ):
            await self.set_channels(*self._last_lit)
        self._fire()

    async def turn_off(self) -> None:
        await self._send(CMD_POWER_OFF)
        self.state.power = False
        self._fire()

    async def set_channels(self, c1: int | None = None, c2: int | None = None) -> None:
        c1 = self.state.c1 if c1 is None else c1
        c2 = self.state.c2 if c2 is None else c2
        await self._send(cmd_channels(c1 or 0, c2 or 0))
        self.state.c1, self.state.c2 = int(c1 or 0), int(c2 or 0)
        self.state.mode = MODE_STATIC
        self._remember_lit()
        self._fire()

    def _remember_lit(self) -> None:
        c1, c2 = self.state.c1 or 0, self.state.c2 or 0
        if c1 or c2:
            self._last_lit = (c1, c2)

    async def set_effect(
        self,
        effect_id: int,
        speed: int | None = None,
        brightness: int | None = None,
    ) -> None:
        """Start an effect (also switches the chain on)."""
        if not self.state.power:
            await self._send(CMD_POWER_ON)
            self.state.power = True
        await self._send(cmd_effect(effect_id, speed, brightness))
        self.state.mode = MODE_EFFECT
        self.state.effect = effect_id
        if speed is not None:
            self.state.speed = int(speed)
        if brightness is not None:
            self.effect_brightness = int(brightness)
        self._fire()

    async def set_static(self) -> None:
        """Leave the effect and show the static channel values again."""
        await self.set_channels()

    async def set_effect_speed(self, speed: int) -> None:
        if self.state.mode == MODE_EFFECT and self.state.effect is not None:
            await self.set_effect(self.state.effect, speed=speed)
        else:
            self.state.speed = int(speed)
            self._fire()

    async def set_effect_brightness(self, brightness: int) -> None:
        if self.state.mode == MODE_EFFECT and self.state.effect is not None:
            await self.set_effect(self.state.effect, brightness=brightness)
        else:
            self.effect_brightness = int(brightness)
            self._fire()

    async def update(self) -> None:
        """Ask the device for its state and wait briefly for the answer."""
        self._state_event.clear()
        await self._send(CMD_QUERY_STATE)
        try:
            await asyncio.wait_for(self._state_event.wait(), STATE_TIMEOUT)
        except TimeoutError:
            _LOGGER.debug("%s: no state answer", self.name)

    async def stop(self) -> None:
        if self._disconnect_timer:
            self._disconnect_timer.cancel()
        await self._disconnect()

    # --- connection -----------------------------------------------------

    def _next_seq(self) -> int:
        self._seq = (self._seq + 1) & 0xFF
        return self._seq

    async def _send(self, payload: bytes) -> None:
        async with self._lock:
            for attempt in range(2):
                try:
                    client = await self._ensure_connected()
                    await client.write_gatt_char(
                        WRITE_UUID, build_frame(self._next_seq(), payload), response=False
                    )
                    break
                except BleakError:
                    if attempt:
                        raise
                    _LOGGER.debug("%s: write failed, reconnecting", self.name)
                    await self._disconnect()
            self._reset_disconnect_timer()

    async def _ensure_connected(self) -> BleakClientWithServiceCache:
        if self._client and self._client.is_connected:
            return self._client
        _LOGGER.debug("%s: connecting", self.name)
        client = await establish_connection(
            BleakClientWithServiceCache,
            self._ble_device,
            self.name,
            disconnected_callback=self._on_disconnect,
            ble_device_callback=lambda: self._ble_device,
        )
        self._client = client
        self._assembler = NotificationAssembler()
        await client.start_notify(NOTIFY_UUID, self._on_notify)
        await client.write_gatt_char(
            WRITE_UUID, build_frame(self._next_seq(), b"", FRAME_HELLO), response=False
        )
        return client

    def _on_notify(self, _sender, data: bytearray) -> None:
        state = self._assembler.feed(bytes(data))
        if state is None:
            return
        self.state = state
        self._remember_lit()
        self._state_event.set()
        self._fire()

    def _on_disconnect(self, _client) -> None:
        _LOGGER.debug("%s: disconnected", self.name)
        self._client = None

    def _reset_disconnect_timer(self) -> None:
        if self._disconnect_timer:
            self._disconnect_timer.cancel()
        loop = asyncio.get_running_loop()
        self._disconnect_timer = loop.call_later(
            DISCONNECT_DELAY, lambda: asyncio.ensure_future(self._disconnect())
        )

    async def _disconnect(self) -> None:
        client, self._client = self._client, None
        if client and client.is_connected:
            try:
                await client.disconnect()
            except BleakError:
                pass
