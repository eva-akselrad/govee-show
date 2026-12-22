"""Bluetooth driver for Govee H6008 bulbs."""
import json
from pathlib import Path

WRITE = "00010203-0405-0607-0809-0a0b0c0d2b11"
NOTIFY = "00010203-0405-0607-0809-0a0b0c0d2b10"

# Your bulbs live in bulbs.json, which git ignores. Without it, the example file is
# enough to look at the visuals but not to run the lights.
HERE = Path(__file__).parent
CONFIGURED = (HERE / "bulbs.json").exists()
_config = json.loads((HERE / ("bulbs.json" if CONFIGURED else "bulbs.example.json")).read_text(encoding="utf-8"))
BULBS = {n: b["address"].upper() for n, b in _config["bulbs"].items()}
POSITION = {n: b["position"] for n, b in _config["bulbs"].items()}      # as seen from your seat
LEFT, RIGHT, BACK = ({p: n for n, p in POSITION.items()}[p] for p in ("left", "right", "behind"))

def packet(*data):
    p = bytes(data).ljust(19, b"\0")
    x = 0
    for b in p:
        x ^= b
    return p + bytes([x])

def power(on): return packet(0x33, 0x01, int(on))
def brightness(v): return packet(0x33, 0x04, v)
def color(r, g, b, sub=0x0D): return packet(0x33, 0x05, sub, r, g, b)
def query(cmd): return packet(0xAA, cmd)

# What a bulb should report once it is back to normal: color, brightness, power on.
_home = _config["home"]
HOME = [packet(0xAA, 0x05, 0x0D, *_home["color"], *_home["kelvin"].to_bytes(2, "big")),
        packet(0xAA, 0x04, _home["brightness"]), packet(0xAA, 0x01, 1)]
