"""SURPLIFE / Zengge IOTBT BLE protocol (no Home Assistant imports).

Reverse engineered from an iOS PacketLogger capture of the SURPLIFE app
talking to a two-channel light chain advertising as "IOTBTxxx".
See docs/protokoll.md for the details.
"""

from __future__ import annotations

from dataclasses import dataclass
import json

SERVICE_UUID = "0000ffff-0000-1000-8000-00805f9b34fb"
WRITE_UUID = "0000ff01-0000-1000-8000-00805f9b34fb"
NOTIFY_UUID = "0000ff02-0000-1000-8000-00805f9b34fb"
MANUFACTURER_ID = 0x5A02  # 23042

FRAME_DATA = 0x0A
FRAME_HELLO = 0x0C

CMD_POWER_ON = bytes([0x71, 0x23])
CMD_POWER_OFF = bytes([0x71, 0x24])
CMD_QUERY_STATE = bytes([0xEA, 0x81, 0x8A, 0x8B, 0x59])

POWER_ON = 0x23
POWER_OFF = 0x24


def build_frame(seq: int, payload: bytes, frame_type: int = FRAME_DATA) -> bytes:
    """Wrap a payload in the transport header the app uses.

    00 <seq> 80 00 00 <len> <len+1> <type> <payload...>
    """
    length = len(payload)
    return (
        bytes(
            [
                0x00,
                seq & 0xFF,
                0x80,
                0x00,
                0x00,
                length & 0xFF,
                (length + 1) & 0xFF,
                frame_type,
            ]
        )
        + payload
    )


def cmd_channels(c1: int, c2: int) -> bytes:
    """Set both channels, 0..100 percent each."""
    return bytes([0xE3, 0x01, 0x00, _clamp(c1), _clamp(c2)])


def _clamp(value: int) -> int:
    return max(0, min(100, int(round(value))))


@dataclass
class SurplifeState:
    """Current state of the light chain."""

    power: bool | None = None
    mode: int | None = None
    c1: int | None = None
    c2: int | None = None


def parse_state_payload(raw: bytes) -> SurplifeState | None:
    """Parse an EA 81 state answer.

    EA 81 01 00 <prod 49> 09 <power 23/24> <mode> 01 50 <c1> <c2>
    """
    if len(raw) < 12 or raw[0] != 0xEA or raw[1] != 0x81:
        return None
    return SurplifeState(
        power=raw[6] == POWER_ON, mode=raw[7], c1=raw[10], c2=raw[11]
    )


def parse_advertisement(mfr: bytes) -> SurplifeState | None:
    """Parse manufacturer data (company 0x5A02) from the scan response.

    21 <power 23/24> <mode> 01 50 <c1> <c2> ...
    """
    if len(mfr) < 7 or mfr[1] not in (POWER_ON, POWER_OFF):
        return None
    return SurplifeState(power=mfr[1] == POWER_ON, mode=mfr[2], c1=mfr[5], c2=mfr[6])


class NotificationAssembler:
    """Reassemble notification frames that may arrive split by a small MTU."""

    def __init__(self) -> None:
        self._buf = bytearray()
        self._expected = 0

    def feed(self, data: bytes) -> SurplifeState | None:
        if len(data) >= 8 and data[0] == 0x04 and data[2] == 0x80:
            self._buf = bytearray(data)
            self._expected = 8 + data[5]
        elif self._buf:
            self._buf += data
        else:
            return None
        if len(self._buf) < self._expected:
            return None
        body = bytes(self._buf[8 : self._expected])
        self._buf = bytearray()
        return parse_notification_body(body)


def parse_notification_body(body: bytes) -> SurplifeState | None:
    """Body is JSON like {"code":0,"payload":"EA81..."}."""
    try:
        msg = json.loads(body.decode("utf-8"))
        raw = bytes.fromhex(msg["payload"])
    except (ValueError, KeyError, TypeError, UnicodeDecodeError):
        return None
    return parse_state_payload(raw)
