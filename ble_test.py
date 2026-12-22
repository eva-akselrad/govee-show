"""Connect to every bulb, try slow colors with read-back, then restore."""
import asyncio, time
from bleak import BleakClient, BleakScanner
import bulb

async def one(name, dev):
    out = []
    log = lambda *a: out.append(f"{name} " + " ".join(map(str, a)))
    replies = []
    try:
        t = time.perf_counter()
        async with BleakClient(dev, timeout=20) as c:
            log("connected in %.1fs, mtu %s" % (time.perf_counter() - t, c.mtu_size))
            for s in c.services:
                for ch in s.characteristics:
                    log(" ", ch.uuid, ch.properties)
            await c.start_notify(bulb.NOTIFY, lambda _, d: replies.append(bytes(d)))

            async def ask(cmd):
                replies.clear()
                await c.write_gatt_char(bulb.WRITE, bulb.query(cmd), response=False)
                await asyncio.sleep(0.5)
                hit = [r for r in replies if r[:2] == bytes([0xAA, cmd])]
                return hit[-1] if hit else None

            orig = {k: await ask(k) for k in (0x01, 0x04, 0x05)}
            log("original", {hex(k): v and v.hex() for k, v in orig.items()})
            try:
                await c.write_gatt_char(bulb.WRITE, bulb.power(True), response=False)
                for sub in (0x0D, 0x02):
                    for rgb in ((255, 0, 0), (0, 255, 0), (0, 0, 255)):
                        replies.clear()
                        await c.write_gatt_char(bulb.WRITE, bulb.color(*rgb, sub=sub), response=False)
                        await asyncio.sleep(1)
                        ack = [r.hex() for r in replies]
                        got = await ask(0x05)
                        log(hex(sub), rgb, "ack", ack, "state", got and got.hex())
            finally:
                # Put the bulb back: mode/color, brightness, then power.
                for k in (0x05, 0x04, 0x01):
                    if orig[k]:
                        await c.write_gatt_char(bulb.WRITE, bulb.packet(0x33, *orig[k][1:19]), response=False)
                        await asyncio.sleep(0.2)
                log("restored", {hex(k): (v := await ask(k)) and v.hex() for k in orig})
    except Exception as e:
        log("ERROR", type(e).__name__, e)
    return out

async def main():
    found = await BleakScanner.discover(timeout=6, return_adv=True)
    devs = {a.upper(): d for a, (d, _) in found.items()}
    jobs = [one(n, devs[a]) for n, a in bulb.BULBS.items() if a in devs]
    print(len(jobs), "bulbs in range")
    for out in await asyncio.gather(*jobs):
        print("\n".join(out))

asyncio.run(main())
