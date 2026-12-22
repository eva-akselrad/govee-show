"""Persistent, self-healing Bluetooth link to one H6008 bulb.

set(rgb) never blocks: only the newest color is kept, so a slow bulb skips
colors instead of falling behind the music. Each write waits for the bulb's
confirmation before the next one goes out.
"""
import asyncio, time
from bleak import BleakClient, BleakScanner
import bulb

now = time.perf_counter
ACK_TIMEOUT = 0.6
KEEPALIVE = 2.0      # an idle bulb hung up after 8.7 s in testing
MIN_GAP = 0.15       # never faster than ~6.6 writes/s
_connecting = asyncio.Lock()   # one scan/connect at a time on this PC's radio

class Link:
    def __init__(self, name):
        self.name, self.addr = name, bulb.BULBS[name]
        self.client = None
        self.want = None            # (rgb, time requested), newest only
        self.last = None            # last color confirmed, resent after a reconnect
        self.wake, self.reply = asyncio.Event(), asyncio.Event()
        self.expect = None
        self.up = asyncio.Event()
        self.lags, self.drops, self.outages = [], [], []
        self.requested = self.skipped = self.unconfirmed = 0
        self.errors = []
        self.running = True

    def set(self, rgb):
        self.requested += 1
        self.skipped += self.want is not None
        self.want = (rgb, now()); self.wake.set()

    def _notify(self, _, data):
        if self.expect and bytes(data[:2]) == self.expect: self.reply.set()

    async def _write(self, pkt):
        self.expect = pkt[:2]; self.reply.clear()
        await self.client.write_gatt_char(bulb.WRITE, pkt, response=False)
        try:
            await asyncio.wait_for(self.reply.wait(), ACK_TIMEOUT); return True
        except asyncio.TimeoutError:
            return False

    async def _connect(self):
        async with _connecting:
            dev = await BleakScanner.find_device_by_address(self.addr, timeout=10)  # always rescan
            if not dev: raise RuntimeError("not advertising")
            self.client = BleakClient(dev, timeout=12, disconnected_callback=lambda _: self.wake.set())
            await self.client.connect()
            await self.client.start_notify(bulb.NOTIFY, self._notify)
        await asyncio.sleep(0.35)

    async def run(self):
        lost_at = None
        while self.running:
            try:
                await self._connect()
                if lost_at: self.outages.append(now() - lost_at); lost_at = None
                if self.last and not self.want: self.want = (self.last, now())
                self.up.set()
                misses = 0
                while self.running and self.client.is_connected:
                    if not self.want:
                        self.wake.clear()
                        try: await asyncio.wait_for(self.wake.wait(), KEEPALIVE)
                        except asyncio.TimeoutError:
                            misses = 0 if await self._write(bulb.query(1)) else misses + 1
                        if misses >= 4: break
                        continue
                    (rgb, asked), self.want = self.want, None
                    t = now()
                    if await self._write(bulb.color(*rgb)):
                        self.lags.append(now() - asked); self.last = rgb; misses = 0
                    else:
                        self.unconfirmed += 1; misses += 1
                        if not self.want: self.want = (rgb, asked)   # retry unless superseded
                    if misses >= 4: break
                    await asyncio.sleep(max(0, MIN_GAP - (now() - t)))
            except Exception as e:
                self.errors.append(f"{type(e).__name__}: {e}"[:90])
            if self.running:
                if lost_at is None and self.up.is_set(): lost_at = now(); self.drops.append(lost_at)
                self.up.clear()
                await self._close(); await asyncio.sleep(0.5)
        if lost_at: self.outages.append(now() - lost_at)
        await self._close()

    async def _close(self):
        try:
            if self.client: await asyncio.wait_for(self.client.disconnect(), 5)
        except Exception: pass

    async def stop(self):
        self.running = False; self.wake.set()
