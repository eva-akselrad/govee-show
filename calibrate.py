"""Work out which bulb is left, behind and right of you, and save it to bulbs.json.

Lights one bulb at a time and waits for a key: L, B, R, S to skip it, Esc to quit.
Nothing is saved until you confirm at the end.
"""
import asyncio, json, os, sys
from bleak import BleakScanner
import bulb, restore
from link import Link

KEYS = {"l": "left", "b": "behind", "r": "right"}
CHECK = {"left": (255, 0, 0), "behind": (0, 255, 0), "right": (0, 0, 255)}
DARK, LIT = (0, 0, 0), (255, 255, 255)

class Quit(Exception): pass

class CalLink(Link):
    async def _connect(self):          # a bulb switched off in the app would never light up
        await super()._connect()
        await self._write(bulb.power(True)); await asyncio.sleep(1)

async def key(allowed):
    """Wait for one of these keys without blocking Bluetooth. Esc quits."""
    import msvcrt
    while msvcrt.kbhit(): msvcrt.getwch()      # ignore anything pressed early
    while True:
        while msvcrt.kbhit():
            k = msvcrt.getwch().lower()
            if k in ("\x00", "\xe0"): msvcrt.getwch(); continue      # arrow and function keys
            if k in ("\x1b", "\x03"): raise Quit
            if k in allowed: return k
        await asyncio.sleep(.05)

async def find():
    """{name: address}. Your saved bulbs, plus any other H6008 in range if one of yours is missing."""
    saved = dict(bulb.BULBS) if bulb.CONFIGURED else {}
    seen = {}
    for _ in range(3):
        for a, (d, adv) in (await BleakScanner.discover(timeout=6, return_adv=True)).items():
            if a.upper() in saved.values() or "H6008" in (adv.local_name or d.name or "").upper():
                seen[a.upper()] = adv.rssi
        if saved and set(saved.values()) <= set(seen): return saved
        if not saved and len(seen) >= 3: break
    out = {n: a for n, a in saved.items() if a in seen}
    free = [n for n in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if n not in out]
    others = sorted((a for a in seen if a not in out.values()), key=lambda a: -seen[a])    # nearest first
    return out | dict(zip(free, others))

async def assign(links):
    """Ask about each bulb. Returns {position: name}."""
    while True:
        spots = {}
        for n, l in links.items():
            left = {k: p for k, p in KEYS.items() if p not in spots.values()}
            if not left: break
            for m, o in links.items(): o.set(LIT if m == n else DARK)
            print(f"\nOne bulb is lit. Where is it?   {'   '.join(f'{k.upper()} = {p}' for k, p in left.items())}   S = skip", flush=True)
            k = await key([*left, "s"])
            if k == "s": print("  skipped"); continue
            spots[n] = left[k]; print(f"  {left[k]}")
        if len(spots) < 3:
            print("\nThe show needs a left, a behind and a right bulb. Starting over."); continue
        for n, l in links.items(): l.set(CHECK[spots[n]] if n in spots else DARK)
        print("\nCheck: LEFT is red, BEHIND is green, RIGHT is blue. Is that right?   Y = save   N = start over", flush=True)
        if await key("yn") == "y": return {p: n for n, p in spots.items()}

def save(spots, found, known):
    """Write bulbs.json, keeping the A/B/C names of bulbs it already knew and the home look."""
    chosen = {found[n]: p for p, n in spots.items()}
    free = [n for n in "ABC" if n not in [known.get(a) for a in chosen]]
    bulbs = {(known.get(a) or free.pop(0)): {"address": a, "position": p} for a, p in chosen.items()}
    path, tmp = bulb.HERE / "bulbs.json", bulb.HERE / "bulbs.json.tmp"
    tmp.write_text(json.dumps({"bulbs": dict(sorted(bulbs.items())), "home": bulb._config["home"]}, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)

async def main():
    print("Looking for your bulbs...", flush=True)
    found = await find()
    if len(found) < 3:
        print(f"Found {len(found)} of 3 bulbs. Check they have power and the Govee app is closed on your phone, then try again. Nothing was changed.")
        return 1
    known = {a: n for n, a in bulb.BULBS.items()} if bulb.CONFIGURED else {}
    bulb.BULBS = found                 # Link and restore look addresses up here
    links = {n: CalLink(n) for n in found}
    tasks = [asyncio.create_task(l.run()) for l in links.values()]
    try:
        print("Connecting...", flush=True)
        await asyncio.wait([asyncio.create_task(l.up.wait()) for l in links.values()], timeout=45)
        ready = {n: l for n, l in links.items() if l.up.is_set()}
        if len(ready) < 3:
            print(f"Only {len(ready)} bulbs connected. Close the Govee app on your phone and try again. Nothing was changed."); return 1
        save(await assign(ready), found, known)
        print("\nSaved. Your shows will use these positions."); return 0
    except Quit:
        print("\nStopped. Nothing was changed."); return 0
    finally:
        for l in links.values(): await l.stop()
        await asyncio.wait(tasks, timeout=15)
        print("Putting your lights back...", flush=True)
        await asyncio.sleep(2); await restore.main()

if __name__ == "__main__":
    try: sys.exit(asyncio.run(main()))
    except KeyboardInterrupt: print("Stopped.")
