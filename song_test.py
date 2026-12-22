"""Hold all bulbs for a full song's length: a color change every beat at 120 BPM,
with 8-second idle breaks, drifting gently through hues. Reports drops and lag."""
import asyncio, colorsys, statistics as st, sys
from link import Link, now
import bulb, restore

async def main(secs):
    links = [Link(n) for n in bulb.BULBS]
    tasks = [asyncio.create_task(l.run()) for l in links]
    try:
        for l in links:
            try: await asyncio.wait_for(l.up.wait(), 40)
            except asyncio.TimeoutError: print(l.name, "never connected", l.errors[-2:], flush=True)
        print("connected:", [l.name for l in links if l.up.is_set()], flush=True)
        t0 = now(); beat = 0
        while (t := beat * 0.5) < secs:
            await asyncio.sleep(max(0, t0 + t - now()))
            if t % 60 < 52:            # idle for the last 8 s of each minute
                for k, l in enumerate(links):
                    l.set([int(255 * x) for x in colorsys.hsv_to_rgb((beat / 64 + k / 3) % 1, 1, 1)])
            if beat and beat % 60 == 0:
                print(f"{t:.0f}s", {l.name: f"{'up' if l.up.is_set() else 'DOWN'} drops={len(l.drops)}" for l in links}, flush=True)
            beat += 1
        await asyncio.sleep(1)
        for l in links:
            g = sorted(x * 1000 for x in l.lags)
            lag = f"median {st.median(g):.0f}, 95% under {g[int(len(g)*.95)]:.0f}, max {g[-1]:.0f} ms" if g else "none"
            print(f"{l.name}: {len(g)} confirmed of {l.requested}, skipped {l.skipped}, unconfirmed tries {l.unconfirmed}, "
                  f"drops at {[round(d - t0) for d in l.drops]}s, down for {[round(o, 1) for o in l.outages]}s, lag {lag}, errors {l.errors[-4:]}", flush=True)
    finally:
        for l in links: await l.stop()
        await asyncio.wait(tasks, timeout=15)
        await asyncio.sleep(2); await restore.main()

asyncio.run(main(float(sys.argv[1]) if len(sys.argv) > 1 else 240))
