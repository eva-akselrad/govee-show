"""Play the song with the lights in sync, then restore the bulbs. Ctrl+C stops safely.

--start SEC / --end SEC   play part of the song
--lead SEC                send cues this early (raise if lights look late; default 0.15)
--show NAME               runaway (default), intro or prayer
--mute                    run the lights with silent audio
--no-screen               lights and music only, no full-screen visuals (Esc in them stops the show)
"""
import argparse, asyncio, importlib, statistics as st
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import soundfile as sf
import bulb, restore
from link import Link, now
from screen import Screen

# The audio library puts whichever thread loads it in Windows GUI mode, which blocks
# Bluetooth callbacks. So it is loaded, and always used, on a thread of its own.
audio_thread = ThreadPoolExecutor(1)
def on_audio(fn): return asyncio.get_running_loop().run_in_executor(audio_thread, fn)

class Stopped(Exception): pass

async def main(a):
    show = importlib.import_module(a.show + "_show")
    if not bulb.CONFIGURED: raise SystemExit("Your bulbs are not set up yet. Run RUN_CALIBRATE.py first.")
    if not Path(show.SONG).exists(): raise SystemExit(f"Missing song: {show.SONG}. See the README.")
    screen = None if a.no_screen else Screen(show)
    async def wait(sec):               # sleep, unless Esc is pressed in the visuals
        until = now() + sec
        while (left := until - now()) > 0:
            if screen and screen.stopped.is_set(): raise Stopped
            await asyncio.sleep(min(left, .1))
    audio, sr = sf.read(show.SONG, dtype="float32")
    end = min(a.end or getattr(show, "END", 1e9), len(audio) / sr)
    clip = audio[int(a.start * sr):int(end * sr)]
    if a.mute: clip = clip * 0
    links = {n: Link(n) for n in bulb.BULBS}
    tasks = [asyncio.create_task(l.run()) for l in links.values()]
    stream = None
    try:
        if screen and not screen.open(): print("No Chrome or Edge found, so no visuals."); screen.close(); screen = None
        print("Connecting to the bulbs...", flush=True)
        await asyncio.wait([asyncio.create_task(l.up.wait()) for l in links.values()], timeout=45)
        print("Ready:", ", ".join(bulb.POSITION[n] for n, l in links.items() if l.up.is_set()) or "none", flush=True)
        if not any(l.up.is_set() for l in links.values()):
            print("Couldn't connect:", {bulb.POSITION[n]: l.errors[-1:] for n, l in links.items()}); return
        pos, clock, slips = [0], {}, [0]
        latency = [0.2]
        def feed(out, n, t, status):
            if status: slips[0] += 1
            if not clock:              # when sample 0 reaches the speakers, in perf_counter time
                wait = t.outputBufferDacTime - t.currentTime
                clock["zero"] = now() + (wait if 0 < wait < 1 else latency[0])
            part = clip[pos[0]:pos[0] + n]; out[:len(part)] = part; out[len(part):] = 0; pos[0] += n
        cues = show.timeline(); first = {}
        for t, n, c in cues:           # pick up mid-song with the right colors
            if t < a.start: first[n] = c
        for n, c in first.items(): links[n].set(c)
        if not first:
            for l in links.values(): l.set((0, 0, 0))
        if screen and not await asyncio.to_thread(screen.seen.wait, 15): print("The visuals did not load.")
        await wait(1.5)
        for l in links.values(): l.lags.clear(); l.requested = l.skipped = l.unconfirmed = 0
        def open_audio():
            import sounddevice as sd
            o = sd.OutputStream(samplerate=sr, channels=clip.shape[1], callback=feed, latency="high")
            latency[0] = o.latency; o.start(); return o
        stream = await on_audio(open_audio)
        while not clock: await asyncio.sleep(.005)
        base = clock["zero"] - a.start
        if screen: screen.play(base)
        when = getattr(show, "when", lambda b: show.T0 + b * show.PERIOD)
        names = [(when(b), s) for b, s in show.SECTIONS]
        late = []
        for t, n, c in cues:
            if not a.start <= t < end: continue
            while names and names[0][0] <= t + .01:
                s = names.pop(0)
                if s[0] >= a.start - .01: print(f"{int(s[0]) // 60}:{s[0] % 60:04.1f}  {s[1]}", flush=True)
            due = base + t - a.lead
            await wait(due - now())
            late.append(now() - due); links[n].set(c)
        await wait(max(1.0, base + end - now()))
        print(f"\nCue dispatch late by at most {max(late) * 1000:.0f} ms, audio glitches {slips[0]}")
        for n, l in links.items():
            g = sorted((x - a.lead) * 1000 for x in l.lags)
            if g: print(f"{bulb.POSITION[n]:6} {len(g)}/{l.requested} cues confirmed, {l.skipped} skipped, {l.unconfirmed} retried, {len(l.drops)} drops; "
                        f"vs beat: median {st.median(g):+.0f} ms, 90% before {g[int(len(g) * .9)]:+.0f}, worst {g[-1]:+.0f}")
        if screen and screen.stats:
            f, d = sorted(x[0] for x in screen.stats[3:]) or [0], sorted(x[1] * 1000 for x in screen.stats[3:]) or [0]
            print(f"screen {st.median(f):.0f} frames/s (lowest {f[0]:.0f}), ahead of the song by {st.median(d):.0f} ms (range {d[0]:.0f} to {d[-1]:.0f})")
    except Stopped: print("Stopped.")
    finally:
        if screen: await asyncio.to_thread(screen.close)
        if stream: await on_audio(stream.close)
        for l in links.values(): await l.stop()
        await asyncio.wait(tasks, timeout=15)
        print("Putting your lights back...", flush=True)
        await asyncio.sleep(2); await restore.main()

p = argparse.ArgumentParser()
p.add_argument("--show", default="runaway", choices=sorted(p.stem[:-5] for p in Path(__file__).parent.glob("*_show.py")))
p.add_argument("--start", type=float, default=0); p.add_argument("--end", type=float)
p.add_argument("--lead", type=float, default=.15); p.add_argument("--mute", action="store_true"); p.add_argument("--no-screen", action="store_true")
if __name__ == "__main__":
    try: asyncio.run(main(p.parse_args()))
    except KeyboardInterrupt: print("Stopped.")
