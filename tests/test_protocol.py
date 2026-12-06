"""Protocol tests against frames from the original capture."""

import importlib.util
import pathlib
import sys

_spec = importlib.util.spec_from_file_location(
    "protocol",
    pathlib.Path(__file__).parents[1] / "custom_components/surplife_ble/protocol.py",
)
p = importlib.util.module_from_spec(_spec)
sys.modules["protocol"] = p
_spec.loader.exec_module(p)


def test_frames_match_capture():
    assert p.build_frame(1, b"", p.FRAME_HELLO).hex() == "000180000000010c"
    assert p.build_frame(5, p.CMD_POWER_ON).hex() == "00058000000203" "0a7123"
    assert p.build_frame(6, p.CMD_POWER_OFF).hex() == "000680000002030a7124"
    assert p.build_frame(4, p.CMD_QUERY_STATE).hex() == "000480000005060aea818a8b59"
    assert p.build_frame(8, p.cmd_channels(83, 100)).hex() == "000880000005060ae301005364"


def test_notification():
    frame = bytes.fromhex(
        "04058000002f300c"
    ) + b'{"code":0,"payload":"EA8101004909236101503064"}'
    a = p.NotificationAssembler()
    # split into 20-byte chunks like a small MTU would
    states = [a.feed(frame[i : i + 20]) for i in range(0, len(frame), 20)]
    st = states[-1]
    assert st == p.SurplifeState(power=True, mode=0x61, effect=1, speed=0x50, c1=48, c2=100)
    assert all(s is None for s in states[:-1])


def test_advertisement():
    st = p.parse_advertisement(bytes.fromhex("2124700150646400"))
    assert st == p.SurplifeState(power=False, mode=0x70, effect=1, speed=0x50, c1=100, c2=100)


def test_effect_frames_match_capture():
    # Auto, C1 dauerhaft, C1 Atmen speed 41 / brightness 53 (capture 2)
    assert p.cmd_effect(0xA0, 80, 100).hex() == "e00200a05064"
    assert p.cmd_effect(0x01, 80, 100).hex() == "e00200015064"
    assert p.cmd_effect(0x04, brightness=53).hex() == "e0020004ff35"
    assert p.cmd_effect(0x04, speed=41).hex() == "e002000429ff"
    assert len(p.EFFECTS) == 17


def test_effect_state():
    st = p.parse_state_payload(bytes.fromhex("EA8101004909237004296464"))
    assert st.mode == p.MODE_EFFECT and st.effect == 4 and st.speed == 0x29
    assert st.effect_name == "C1 Atmen"
    static = p.parse_state_payload(bytes.fromhex("EA8101004909236101503064"))
    assert static.effect_name is None and static.c1 == 48
