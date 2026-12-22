"""List nearby Govee bulbs over Bluetooth (read-only)."""
import asyncio
from bleak import BleakScanner

async def main():
    found = await BleakScanner.discover(timeout=12, return_adv=True)
    print(len(found), "BLE devices in range")
    for addr, (d, adv) in sorted(found.items(), key=lambda x: -x[1][1].rssi):
        name = adv.local_name or d.name or ""
        if addr.upper().startswith("60:74:F4") or any(k in name.lower() for k in ("govee", "ihoment", "h6008")):
            print(addr, repr(name), "rssi", adv.rssi, {hex(k): v.hex() for k, v in adv.manufacturer_data.items()}, adv.service_uuids)

asyncio.run(main())
