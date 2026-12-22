"""Measure Bluetooth latency and sustained rate on all bulbs together, then demo a chase.
Rate sweeps drift smoothly through hues; the chase is 2 changes a second. No strobing."""
import asyncio, colorsys, time, statistics as st
from bleak import BleakClient, BleakScanner
import bulb

ACK = bytes([0x33, 0x05, 0x00])
now = time.perf_counter
HOME = bulb.HOME
def hue(h): return [int(255 * x) for x in colorsys.hsv_to_rgb(h % 1, 1, 1)]

class B:
    def __init__(s, name, dev): s.name, s.c, s.acks, s.other = name, BleakClient(dev, timeout=20), [], []
    def on(s, _, d):
        d = bytes(d); (s.acks if d[:3] == ACK else s.other).append((now(), d))
    async def send(s, p): await s.c.write_gatt_char(bulb.WRITE, p, response=False)
    async def ask(s, cmd):
        s.other.clear(); await s.send(bulb.query(cmd)); await asyncio.sleep(.5)
        hit = [d for _, d in s.other if d[:2] == bytes([0xAA, cmd])]
        return hit[-1] if hit else None

async def latency(b, n=20):
    out = []
    for i in range(n):
        b.acks.clear(); t = now(); await b.send(bulb.color(*hue(i / n)))
        while not b.acks and now() - t < 1: await asyncio.sleep(.001)
        out.append((b.acks[0][0] - t) * 1000 if b.acks else None)
        await asyncio.sleep(.12)
    ok = sorted(x for x in out if x is not None)
    return f"{b.name}: round trip median {st.median(ok):.0f} ms, max {ok[-1]:.0f} ms, lost {n-len(ok)}/{n}" if ok else f"{b.name}: no replies"

async def rate(b, hz, secs=5):
    b.acks.clear(); n = hz * secs; t0 = now(); late = 0
    for i in range(n):
        await asyncio.sleep(max(0, t0 + i / hz - now()))
        await b.send(bulb.color(*hue(i / n))); late = max(late, now() - t0 - i / hz)
    end = now(); await asyncio.sleep(1)
    tail = (b.acks[-1][0] - end) * 1000 if b.acks else float("nan")
    gaps = [(y[0] - x[0]) * 1000 for x, y in zip(b.acks, b.acks[1:])]
    return f"{b.name}: {len(b.acks)}/{n} confirmed, worst send delay {late*1000:.0f} ms, last reply {tail:.0f} ms after end, longest reply gap {max(gaps, default=0):.0f} ms"

async def restore(b):
    err = None
    for _ in range(3):
        try:
            if not b.c.is_connected:
                await b.c.connect(); await b.c.start_notify(bulb.NOTIFY, b.on)
            for o in HOME:
                await b.send(bulb.packet(0x33, *o[1:19])); await asyncio.sleep(.2)
            ok = [await b.ask(k) for k in (5, 4, 1)] == HOME
            if ok:
                await b.c.disconnect(); return f"{b.name}: restored"
            err = "read-back mismatch"
        except Exception as e:
            err = repr(e); await asyncio.sleep(1)
    return f"{b.name}: NOT restored, {err}"

async def main():
    found = await BleakScanner.discover(timeout=6, return_adv=True)
    devs = {a.upper(): d for a, (d, _) in found.items()}
    bs = [B(n, devs[a]) for n, a in bulb.BULBS.items() if a in devs]
    print(len(bs), "bulbs")
    try:
        await asyncio.gather(*(b.c.connect() for b in bs))
        for b in bs: await b.c.start_notify(bulb.NOTIFY, b.on)
        await asyncio.gather(*(b.send(bulb.power(True)) for b in bs))
        print("LATENCY, all bulbs at once"); print("\n".join(await asyncio.gather(*(latency(b) for b in bs))))
        for hz in (6, 7, 8):  # 20+/s overloads the bulbs and drops the connection
            print(f"RATE {hz}/s per bulb"); print("\n".join(await asyncio.gather(*(rate(b, hz) for b in bs))))
        # Demo: hold A red, B green, C blue, then a 120 BPM chase.
        await asyncio.gather(*(b.send(bulb.color(*c)) for b, c in zip(bs, ((255,0,0),(0,255,0),(0,0,255)))))
        await asyncio.sleep(3)
        for i in range(12):
            await asyncio.gather(*(b.send(bulb.color(*((255,0,120) if j == i % len(bs) else (0,0,20)))) for j, b in enumerate(bs)))
            await asyncio.sleep(.5)
    finally:
        print("\n".join(await asyncio.gather(*(restore(b) for b in bs))))

asyncio.run(main())
