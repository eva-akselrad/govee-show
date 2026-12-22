"""Watch the bulbs: which kind of hit looks sharpest? One change a second, about 45 s."""
import asyncio
from bleak import BleakClient, BleakScanner
import bulb, restore

W, R, B = bulb.color(255, 255, 255), bulb.color(255, 0, 0), bulb.color(0, 0, 255)
STAGES = [
    ("1  COLOR: red / blue", [R, B]),
    ("2  COLOR TO BLACK: white / black", [W, bulb.color(0, 0, 0)]),
    ("3  BRIGHTNESS: white 100% / 1%", [bulb.brightness(100), bulb.brightness(1)]),
    ("4  POWER: white on / off", [bulb.power(True), bulb.power(False)]),
]

async def main():
    clients, acks, sent = [], [0], 0
    async def everyone(p):
        nonlocal sent
        sent += len(clients)
        await asyncio.gather(*(c.write_gatt_char(bulb.WRITE, p, response=False) for c in clients))
    def on(_, d): acks[0] += d[0] == 0x33
    try:
        for name, addr in bulb.BULBS.items():
            dev = await BleakScanner.find_device_by_address(addr, timeout=10)
            if not dev: print("Bulb", name, "not found"); continue
            c = BleakClient(dev, timeout=12); await c.connect(); clients.append(c)
            await c.start_notify(bulb.NOTIFY, on)
        await everyone(bulb.power(True)); await asyncio.sleep(1)
        print("WHICH IS WHERE?  A = red, B = green, C = blue", flush=True)
        for c, rgb in zip(clients, ((255, 0, 0), (0, 255, 0), (0, 0, 255))):
            await c.write_gatt_char(bulb.WRITE, bulb.color(*rgb), response=False); sent += 1
        await asyncio.sleep(7)
        for title, steps in STAGES:
            await everyone(bulb.power(True)); await asyncio.sleep(1)
            await everyone(bulb.brightness(100)); await asyncio.sleep(.3)
            await everyone(W); await asyncio.sleep(1.2)
            print(title, flush=True)
            for i in range(6): await everyone(steps[i % 2]); await asyncio.sleep(1)
        print(f"({acks[0]} of {sent} commands confirmed)")
    finally:
        for c in clients:
            try: await c.disconnect()
            except Exception: pass
        await asyncio.sleep(2); await restore.main()

asyncio.run(main())
