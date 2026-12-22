"""Set A red, B green, C blue and leave them that way. restore.py puts them back."""
import asyncio
from bleak import BleakClient, BleakScanner
import bulb
RGB = {"A": (255, 0, 0), "B": (0, 255, 0), "C": (0, 0, 255)}

async def main():
    for name, addr in bulb.BULBS.items():
        for attempt in range(3):
            try:
                dev = await BleakScanner.find_device_by_address(addr, timeout=10)
                got = []
                async with BleakClient(dev, timeout=12) as c:
                    await c.start_notify(bulb.NOTIFY, lambda _, d: got.append(bytes(d)))
                    for p in (bulb.power(True), bulb.color(*RGB[name]), bulb.query(5)):
                        await c.write_gatt_char(bulb.WRITE, p, response=False); await asyncio.sleep(1 if p[1] == 1 else .4)
                if any(g[:6] == bytes([0xAA, 5, 0x0D, *RGB[name]]) for g in got):
                    print(name, RGB[name], "confirmed"); break
                print(name, "not confirmed, retrying")
            except Exception as e: print(name, "retrying:", repr(e))
asyncio.run(main())
