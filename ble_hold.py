"""Why do bulbs disconnect? Compare idle / colors only / colors + keep-alive for 40 s."""
import asyncio, colorsys, time
from bleak import BleakClient, BleakScanner
import bulb, restore
now = time.perf_counter
MODES = {"A": "idle", "B": "colors 4/s", "C": "colors 4/s + keepalive"}

async def hold(name, dev):
    mode, acks, sent, dropped = MODES[name], [0], 0, []
    c = BleakClient(dev, timeout=15, disconnected_callback=lambda _: dropped.append(now()))
    try:
        await c.connect(); t0 = now()
        await c.start_notify(bulb.NOTIFY, lambda _, d: acks.__setitem__(0, acks[0] + (bytes(d[:3]) == b"\x33\x05\x00")))
        i = 0
        while now() - t0 < 40 and not dropped:
            if "colors" in mode:
                rgb = [int(255 * x) for x in colorsys.hsv_to_rgb(i / 80 % 1, 1, 1)]
                await c.write_gatt_char(bulb.WRITE, bulb.color(*rgb), response=False); sent += 1
            if "keepalive" in mode and i % 4 == 2:
                await c.write_gatt_char(bulb.WRITE, bulb.query(0x01), response=False)
            i += 1; await asyncio.sleep(max(0, t0 + i * .25 - now()))
        await asyncio.sleep(.5)
        end = f"DROPPED at {dropped[0]-t0:.1f}s" if dropped else "held 40s"
        await c.disconnect()
    except Exception as e:
        end = f"error {e!r}, dropped {[round(d-t0,1) for d in dropped] if dropped else 'never connected'}"
    return f"{name} [{mode}]: {end}, {acks[0]}/{sent} confirmed"

async def main():
    found = await BleakScanner.discover(timeout=6, return_adv=True)
    devs = {a.upper(): d for a, (d, _) in found.items()}
    here = [n for n in bulb.BULBS if bulb.BULBS[n] in devs]
    print("in range", here)
    print("\n".join(await asyncio.gather(*(hold(n, devs[bulb.BULBS[n]]) for n in here))))
    await asyncio.sleep(2); await restore.main()
asyncio.run(main())
