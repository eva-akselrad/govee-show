"""Mix the intro soundtrack: songs/src/* -> songs/intro.wav. Beat 0 is where the music starts."""
from pathlib import Path
import numpy as np, scipy.signal as sg, librosa, soundfile as sf
import intro_show as show

SR, SRC = 44100, Path(__file__).parent / "songs" / "src"
rng = np.random.default_rng(7)
LEN = 67.0
def load(p):
    y, sr = sf.read(SRC / p, always_2d=True, dtype="float32") if not str(p).endswith("mp3") else (lambda a: (a[0].T, a[1]))(librosa.load(SRC / p, sr=SR, mono=False))
    if sr != SR: y = librosa.resample(y.T, orig_sr=sr, target_sr=SR).T
    return np.repeat(y, 2, 1) if y.shape[1] == 1 else y
def bus(): return np.zeros((int(LEN * SR), 2), np.float32)
def put(b, x, t, g=1.0, pan=0.0):
    i = int(t * SR); x = x[:max(0, len(b) - i)]
    b[i:i + len(x)] += x * g * np.array([min(1, 1 - pan), min(1, 1 + pan)], np.float32)
def fade(x, a=.004, z=.03):
    x = x.copy(); n, m = int(a * SR), int(z * SR); x[:n] *= np.linspace(0, 1, n)[:, None]; x[-m:] *= np.linspace(1, 0, m)[:, None]; return x
def filt(x, f, kind): return sg.sosfilt(sg.butter(3, f, kind, fs=SR, output="sos"), x, axis=0).astype(np.float32)
def reverb(x, sec, wet, damp=5000):
    n = int(sec * SR); ir = filt(rng.normal(size=(n, 2)) * np.exp(-6.5 * np.arange(n) / n)[:, None], damp, "low"); ir /= np.sqrt((ir ** 2).sum(0))
    return x + wet * sg.fftconvolve(x, ir, axes=0)[:len(x)].astype(np.float32)
def stereo(m): return np.stack([m, m], 1).astype(np.float32)
def boom(sec=2.6, f0=95, f1=30):
    t = np.arange(int(sec * SR)) / SR; f = f1 + (f0 - f1) * np.exp(-t * 7)
    return stereo(np.tanh(1.8 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-t * 2.1))
def braam(sec=2.4, f=49.0):
    t = np.arange(int(sec * SR)) / SR; x = sum(sg.sawtooth(2 * np.pi * f * m * t * (1 + d)) / (1 + i * .35) for i, m in enumerate((1, 2, 3)) for d in (-.004, 0, .005))
    return filt(stereo(np.tanh(x * .5) * np.minimum(1, t * 25) * np.exp(-t * 1.6)), 1500, "low")
def riser(sec):
    n = int(sec * SR); t = np.arange(n) / n; out = np.zeros((n, 2), np.float32); noise = rng.normal(size=(n, 2)).astype(np.float32); k = 24
    for i in range(k):                 # noise swept upward in overlapping bands
        a = i / k; w = np.clip(1 - np.abs(t - a) * k / 1.5, 0, 1)[:, None]; lo = 200 * 2 ** (a * 5)
        out += filt(noise, [lo, min(lo * 2.2, 18000)], "band") * w
    tone = sg.sawtooth(2 * np.pi * np.cumsum(55 * 2 ** (t * 3)) / SR) * .16
    return (out * .7 + stereo(tone)) * (t ** 2.2)[:, None]

nasa = load("nasa_im2_launch.flac")
def voice(a, b, gain=1.0):
    v = filt(filt(nasa[int(a * SR):int(b * SR), :1].repeat(2, 1), 220, "high"), 4200, "low"); v = fade(v, .008, .05)
    r = np.sqrt((v ** 2).mean()); return np.tanh(v / (r + 1e-6) * .28) * gain      # radio-style, even loudness
at = lambda beat: show.T0 + beat * show.PERIOD
vox, fx, mus = bus(), bus(), bus()

# Blackout: hum, then three breakers slam on
hum = np.tile(fade(load("sfx/loop_ambient_01.ogg"), .3, .3), (3, 1))[:int(12.5 * SR)]; put(fx, fade(hum, 1.5, 1.2), .2, 1.3)
for t, pan in zip(show.SLAMS, (-.6, .6, 0)):
    put(fx, load("sfx/slam_02.ogg"), t, .75, pan); put(fx, load("sfx/slam_03.ogg"), t + .02, .6, pan); put(fx, boom(1.8, 80, 32), t, .55); put(fx, braam(2.2), t, .16, pan)
for t, a, b in show.VOICES: put(vox, voice(a, b), t)
for i, t in enumerate(show.GO): put(fx, load("sfx/terminal_04.ogg"), t, .16, (-.6, .6, 0)[i])
# Countdown: a hit under each number, risers into the drop
for i, b in enumerate(range(-6, 14, 2)): put(fx, load("sfx/switch_02.ogg"), at(b), .12); put(fx, boom(.8, 100, 42), at(b), .16 + .02 * i)
put(fx, riser(at(15) - at(-1)), at(-1), .3)
# Drop: sub, explosion and the real rocket roar
def impact(b, g=1):
    put(fx, boom(3.2, 130, 28), at(b), .85 * g); put(fx, load("sfx/explosion_01.ogg"), at(b), .5 * g); put(fx, braam(2.8, 43.65), at(b), .3 * g)
impact(16); roar = filt(nasa[int(101 * SR):int(113 * SR), 1:].repeat(2, 1), 90, "high"); roar *= np.exp(-np.arange(len(roar)) / SR / 4.5)[:, None].astype(np.float32); put(fx, fade(roar, .02, 1), at(16), 1.1)
impact(48, .7); put(fx, riser(at(48) - at(44)), at(44), .25); put(fx, riser(at(80) - at(72)), at(72), .38); impact(80, 1.1)
# Music
r = load("Rocket.mp3"); cut = int((.012 + 80 * show.PERIOD) * SR); m = r[:cut + int(1.2 * SR)].copy()
m[cut:] *= np.exp(-np.arange(len(m) - cut) / SR * 5)[:, None]; put(mus, m, show.T0 - .012)
g = np.where(np.arange(len(mus)) < at(15.5) * SR, .75, 1.5).astype(np.float32); mus *= g[:, None]
duck = 1 - .5 * np.clip(sg.filtfilt(*sg.butter(1, 6 / (SR / 2)), np.abs(vox).max(1)) * 9, 0, 1); mus *= duck[:, None].astype(np.float32)
mix = mus + reverb(vox, 1.6, .22) * 1.0 + reverb(fx, 2.8, .25)
mix = np.tanh(mix * .95); mix *= .93 / np.abs(mix).max(); n = int(2 * SR); mix[-n:] *= np.linspace(1, 0, n)[:, None]
sf.write(show.SONG, mix, SR, subtype="PCM_16")
rms = [round(float(np.sqrt((mix[i * SR:(i + 1) * SR] ** 2).mean())), 2) for i in range(int(LEN))]
print("loudness by second", rms); print("drop at %.2f s, final hit at %.2f s, clipped samples %d" % (at(16), at(80), (np.abs(mix) > .999).sum()))
