"""Send a color over Wi-Fi (LAN API), read back over Bluetooth: does the bulb obey?

python lan_check.py THIS_PC_IP A=BULB_IP B=BULB_IP C=BULB_IP"""
import asyncio, json, socket, sys
from bleak import BleakClient, BleakScanner
import bulb, restore
if len(sys.argv) < 3: raise SystemExit(__doc__)
PC, IPS = sys.argv[1], dict(x.split("=") for x in sys.argv[2:])

async def check(name, dev):
    got = []
    try:
        async with BleakClient(dev, timeout=15) as c:
            await c.start_notify(bulb.NOTIFY, lambda _, d: got.append(bytes(d)))
            async def state():
                for _ in range(3):
                    got.clear(); await c.write_gatt_char(bulb.WRITE, bulb.query(5), response=False); await asyncio.sleep(.5)
                    hit = [g for g in got if g[:2] == b"\xaa\x05"]
                    if hit: return hit[-1][2:6].hex()
            before = await state()
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind((PC, 0))
            m = json.dumps({"msg": {"cmd": "colorwc", "data": {"color": {"r": 0, "g": 200, "b": 90}, "colorTemInKelvin": 0}}}).encode()
            for _ in range(4): s.sendto(m, (IPS[name], 4003)); await asyncio.sleep(.25)
            s.close(); after = await state()
            obeyed = "unknown" if not (before and after) else after[2:] == "00c85a"
            return f"{name}: before {before} after {after} -> Wi-Fi color applied: {obeyed}"
    except Exception as e:
        return f"{name}: error {e!r}"

async def main():
    found = await BleakScanner.discover(timeout=6, return_adv=True)
    devs = {a.upper(): d for a, (d, _) in found.items()}
    print("\n".join(await asyncio.gather(*(check(n, devs[a]) for n, a in bulb.BULBS.items() if a in devs and n in IPS))))
    await asyncio.sleep(2); await restore.main()
asyncio.run(main())
