"""Serves the full-screen visuals to a browser window on this PC, on the show's own clock.
Run directly (python screen.py [runaway|intro|prayer]) to look at scenes without the bulbs: http://127.0.0.1:8119/?at=70"""
import json, os, subprocess, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import numpy as np, soundfile as sf
import bulb

HERE = Path(__file__).parent
now = time.perf_counter
FPS, BANDS = 30, 24

def spectrum(show):
    """24 loudness bands, 30 times a second, packed one character each."""
    y, sr = sf.read(HERE / show.SONG, dtype="float32"); y = y.mean(1)
    n, hop = 4096, sr / FPS
    edges = np.geomspace(40, 14000, BANDS + 1) * n / sr
    pad = np.pad(y, n // 2); win = np.hanning(n); rows = []
    for i in range(int(len(y) / hop)):
        a = int(i * hop); m = np.abs(np.fft.rfft(pad[a:a + n] * win))
        rows.append([m[int(lo):max(int(lo) + 1, int(hi))].mean() for lo, hi in zip(edges, edges[1:])])
    db = 20 * np.log10(np.array(rows) + 1e-3)
    lo, hi = np.percentile(db, 25, axis=0), np.percentile(db, 98, axis=0)
    v = np.clip((db - lo) / (hi - lo + 1e-6), 0, 1)
    return ["".join(chr(35 + int(x * 80)) for x in r) for r in v]

class Screen:
    def __init__(self, show, port=0):
        self.state, self.zero, self.seen, self.stopped = "wait", 0.0, threading.Event(), threading.Event()
        self.stats = []            # (frames a second, screen minus song in seconds)
        side = {bulb.LEFT: "l", bulb.RIGHT: "r", bulb.BACK: "b"}
        cues = {"l": [], "r": [], "b": []}
        for t, n, c in show.timeline(): cues[side[n]].append([round(t, 4), c])
        data = json.dumps({"t0": show.T0, "period": show.PERIOD, "beats": getattr(show, "BEATS", None), "sections": [b for b, _ in show.SECTIONS],
                           "cues": cues, "spec_fps": FPS, "spec": spectrum(show)}).encode()
        me = self
        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(self, *a): pass
            def reply(self, body, kind="application/json", code=200):
                self.send_response(code); self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store")
                self.end_headers(); self.wfile.write(body)
            def do_GET(self):
                path = self.path.split("?")[0]
                if path == "/": self.reply((HERE / getattr(show, "PAGE", "screen.html")).read_bytes(), "text/html; charset=utf-8")
                elif path == "/show.json": self.reply(data)
                elif path == "/clock":
                    at = now() - me.zero; me.seen.set()
                    if me.state == "play":
                        try:
                            q = dict(x.split("=") for x in self.path.split("?")[1].split("&"))
                            if float(q["t"]) > 0: me.stats.append((float(q["fps"]), float(q["t"]) - at))
                        except (IndexError, KeyError, ValueError): pass
                    self.reply(json.dumps({"state": me.state, "pos": now() - me.zero}).encode())
                else: self.reply(b"{}", code=404)
            def do_POST(self):
                if self.path == "/stop" and self.headers.get("X-Show"): me.stopped.set(); self.reply(b"{}")
                else: self.reply(b"{}", code=403)
        self.server = ThreadingHTTPServer(("127.0.0.1", port), Handler); self.server.daemon_threads = True
        self.server.handle_error = lambda *_: None    # the window closing mid-request is normal
        self.url = f"http://127.0.0.1:{self.server.server_port}/"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.window = None

    def open(self, x=0, y=0):
        """Full-screen browser window with its own throwaway profile, separate from normal browsing."""
        for exe in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"):
            if os.path.exists(exe):
                self.profile = tempfile.TemporaryDirectory(prefix="govee-show-", ignore_cleanup_errors=True)
                self.window = subprocess.Popen([exe, f"--app={self.url}", "--start-fullscreen", f"--window-position={x},{y}",
                    f"--user-data-dir={self.profile.name}", "--no-first-run", "--no-default-browser-check"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
        return False

    def play(self, zero): self.zero, self.state = zero, "play"

    def close(self):
        self.state = "end"
        if self.window and self.window.poll() is None:
            self.window.terminate()
            try: self.window.wait(5)
            except subprocess.TimeoutExpired: pass
        self.server.shutdown()
        if self.window: self.profile.cleanup()

if __name__ == "__main__":
    import importlib, sys
    s = Screen(importlib.import_module((sys.argv[1] if len(sys.argv) > 1 else "runaway") + "_show"), 8119); print("Open", s.url + "?at=30", flush=True)
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt: pass
