"""Put every bulb back to the "home" settings in bulbs.json, verified by read-back."""
import asyncio
from bleak import BleakClient, BleakScanner
import bulb
HOME = bulb.HOME

async def fix(name, dev):
    got = []
    async with BleakClient(dev, timeout=15) as c:
        await c.start_notify(bulb.NOTIFY, lambda _, d: got.append(bytes(d)))
        for o in HOME:
            await c.write_gatt_char(bulb.WRITE, bulb.packet(0x33, *o[1:19]), response=False); await asyncio.sleep(.25)
        for o in HOME:
            await c.write_gatt_char(bulb.WRITE, bulb.query(o[1]), response=False); await asyncio.sleep(.4)
    return all(o in got for o in HOME)

async def main():
    todo = dict(bulb.BULBS)
    for attempt in range(4):
        found = await BleakScanner.discover(timeout=6, return_adv=True)
        devs = {a.upper(): d for a, (d, _) in found.items()}
        here = [n for n in todo if todo[n] in devs]
        print("try", attempt + 1, "in range:", here)
        res = await asyncio.gather(*(fix(n, devs[todo[n]]) for n in here), return_exceptions=True)
        for n, r in zip(here, res):
            print(n, "restored" if r is True else f"failed: {r!r}")
            if r is True: del todo[n]
        if not todo: return
    print("STILL NOT RESTORED:", list(todo))
if __name__ == "__main__":
    asyncio.run(main())
