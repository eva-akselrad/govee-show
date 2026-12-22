"""Arena rock show for "Livin' On A Prayer". Edit here, then rerun.

It starts as a black-and-white film (whites only) and turns to full color at the first chorus.
The band speeds up and slows down, so beats come from a table (songs/prayer.json), not a fixed
tempo. Beat 0 is where the drums come in. The bar before the key change has three beats, so bar
lines fall on multiples of 4 up to beat 384, then on 387, 391, 395...
"""
import json, math
from pathlib import Path
from bulb import LEFT as L, RIGHT as R, BACK as B

HERE = Path(__file__).parent
SONG, PAGE = str(HERE / "songs" / "prayer.wav"), "prayer.html"
BEATS = json.loads((HERE / "songs" / "prayer.json").read_text(encoding="utf-8"))["beats"]
T0, PERIOD, END = BEATS[0], (BEATS[-1] - BEATS[0]) / (len(BEATS) - 1), 244.0

def when(beat):
    """Seconds for a beat. Fractions are fine, and so are beats before or after the drums."""
    i = max(0, min(len(BEATS) - 2, math.floor(beat)))
    return BEATS[i] + (beat - i) * (BEATS[i + 1] - BEATS[i])

SECTIONS = [(-25, "New Jersey, 1986"), (0, "Drums"), (16, "Talk box"), (64, "Verse 1: the docks"),
            (128, "Color creeps in"), (160, "CHORUS 1: the arena"), (192, "Riff"), (200, "Verse 2: the diner"),
            (264, "Building again"), (296, "CHORUS 2"), (336, "SOLO"), (368, "Lighters up"),
            (384, "Three beats..."), (387, "KEY CHANGE"), (419, "Everything, louder"), (451, "Goodnight")]

COOL, WARM, WHITE = (150, 185, 255), (255, 165, 80), (255, 235, 215)
RED, GOLD, BLUE, ORANGE = (255, 0, 15), (255, 150, 0), (0, 40, 255), (255, 60, 0)
PINK, TEAL, PURPLE, CYAN = (255, 0, 130), (0, 220, 170), (120, 0, 255), (0, 180, 255)
OFF, ALL, RING = (0, 0, 0), (L, R, B), [L, B, R]
cues = {}
def dim(c, v): return tuple(round(x * max(0, min(1, v))) for x in c)
def mix(a, b, x): return tuple(round(p + (q - p) * max(0, min(1, x))) for p, q in zip(a, b))
def put(beat, bulbs, c):
    for b in (bulbs if isinstance(bulbs, (tuple, list)) else (bulbs,)): cues[(round(beat, 3), b)] = c
def spin(a, z, step, lead, base):
    b, n = a, 0
    while b < z - 1e-6:
        x = (b - a) / (z - a)
        for j, bulb in enumerate(RING): put(b, bulb, lead(x) if j == n % 3 else base(x))
        b += step; n += 1

# Moonlight on the river, slowly rising
for i in range(-24, 0, 2):
    v = (i + 26) / 26; w = lambda p: .5 + .5 * math.sin(2 * math.pi * (i / 12 + p))
    put(i, L, dim(COOL, .32 * v * w(0))); put(i, R, dim(COOL, .32 * v * w(.5))); put(i, B, dim(COOL, .2 * v))
put(-.5, ALL, OFF)
# Drums: kick from the sides, snare from behind
def kit(a, z, kick, snare, low):
    for i in range(a, z):
        if i % 2 == 0: put(i, (L, R)[(i // 2) % 2], kick); put(i, (R, L)[(i // 2) % 2], dim(kick, low)); put(i, B, dim(snare, low))
        else: put(i, (L, R), dim(kick, low)); put(i, B, snare)
kit(0, 16, dim(WARM, .7), dim(COOL, .55), .1)
kit(16, 32, WARM, WHITE, .15)
# Talk box: the glow wobbles around the room
for i in range(32, 64):
    for j, b in enumerate(RING):
        w = .5 + .5 * math.sin(2 * math.pi * (i / 4 + j / 3)); put(i, b, dim(mix(COOL, WARM, w), .12 + .88 * w * w))
spin(60, 64, .5, lambda x: WHITE, lambda x: dim(WARM, .15))
# Verse 1: cold docks. One warm window, and a welding spark every other bar
for s in range(64, 128, 8):
    put(s, L, dim(COOL, .3)); put(s, R, dim(COOL, .15)); put(s, B, dim(WARM, .3))
    put(s + 2, L, dim(COOL, .12)); put(s + 2, R, dim(COOL, .3))
    put(s + 5, L, WHITE); put(s + 5.5, L, dim(COOL, .12)); put(s + 6, B, dim(WARM, .5)); put(s + 7, R, dim(COOL, .15))
# Before a chorus: circle faster and faster while color bleeds in, then black
def climb(a, c0, c1, c2):
    c = lambda x: mix(c0, c1, x * 2) if x < .5 else mix(c1, c2, x * 2 - 1)
    spin(a, a + 8, 2, lambda x: dim(c(x / 4), .7), lambda x: dim(c(x / 4), .1))
    spin(a + 8, a + 16, 1, lambda x: dim(c(.25 + x / 4), .85), lambda x: dim(c(.25 + x / 4), .12))
    spin(a + 16, a + 30, .5, lambda x: c(.5 + x / 2), lambda x: dim(c(.5 + x / 2), .12 + .3 * x))
    put(a + 30, ALL, dim(c2, .5)); put(a + 31, ALL, OFF)
climb(128, WARM, ORANGE, RED)
# Chorus: four moves, two bars each
def chorus(s, bars, one, two, back):
    for bar in range(bars):
        a, move = s + bar * 4, bar // 2 % 4
        for i in range(4):
            x, y = (one, two) if i % 2 == 0 else (two, one)
            if move == 0: put(a + i, L, x); put(a + i, R, y); put(a + i, B, back if i % 2 else dim(back, .15))
            elif move == 1: c = (one, back, two, back)[i]; put(a + i, ALL, c); put(a + i + .5, ALL, dim(c, .25))
            elif move == 2: put(a + i, (L, R), x); put(a + i, B, y); put(a + i + .5, B, back)
        if move == 3: spin(a, a + 4, .5, lambda x: WHITE, lambda x: dim(mix(one, two, x), .45))
    put(s, ALL, WHITE); put(s + .5, L, one); put(s + .5, R, two); put(s + .5, B, back)
chorus(160, 8, RED, BLUE, GOLD)
kit(192, 200, RED, GOLD, .12)
# Verse 2: the diner sign. Pink and teal neon, headlights going past
for s in range(200, 264, 8):
    put(s, L, dim(PINK, .6)); put(s, R, dim(TEAL, .35)); put(s, B, dim(PURPLE, .2))
    put(s + 2, R, dim(TEAL, .6)); put(s + 3, L, dim(PINK, .25)); put(s + 4, L, dim(PINK, .6))
    put(s + 5, R, WARM); put(s + 6, R, dim(TEAL, .3)); put(s + 6, B, WARM); put(s + 7, B, dim(PURPLE, .2)); put(s + 7, L, WARM)
climb(264, PURPLE, PINK, ORANGE)
chorus(296, 8, ORANGE, PURPLE, RED)
put(328, ALL, GOLD); spin(329, 335.5, .5, lambda x: GOLD, lambda x: dim(RED, .4)); put(335.5, ALL, OFF)
# Solo: lightning circling, then the room catches fire
put(336, ALL, WHITE); spin(337, 352, .5, lambda x: WHITE if x > .5 else CYAN, lambda x: dim(PURPLE, .5))
for i in range(352, 366):
    for j, b in enumerate(RING):
        put(i, b, (RED, ORANGE, GOLD)[(i + j) % 3]); put(i + .5, b, dim((ORANGE, RED, ORANGE)[(i + j) % 3], .35))
put(366, ALL, dim(RED, .3)); put(367, ALL, OFF)
# Lighters: warm flickers, one more every two bars
for i in range(368, 384):
    x = (i - 368) / 16
    for j, b in enumerate((B, L, R)):
        if x >= j * .25: put(i, b, dim(mix(WARM, ORANGE, .5 + .5 * math.sin(i * 2.4 + j * 2)), .16 + .4 * x + .08 * math.sin(i * 1.7 + j * 3)))
# The short bar: one hit each, a breath, then the key change
for i, b in enumerate(RING): put(384 + i, ALL, OFF); put(384 + i, b, WHITE)
put(386.5, ALL, OFF)
chorus(387, 8, GOLD, PINK, CYAN)
# Last chorus: every color at once, always moving
wheel = [RED, GOLD, TEAL, BLUE, PINK, ORANGE]
for bar in range(8):
    a = 419 + bar * 4
    for h in range(8):
        for j, b in enumerate(RING):
            if bar % 2 == 0: put(a + h / 2, b, wheel[(h // 2 + bar + j * 2) % 6] if h % 2 == 0 else dim(wheel[(h // 2 + bar + j * 2) % 6], .3))
            else: put(a + h / 2, b, WHITE if h % 3 == j else wheel[(bar + j * 2) % 6])
put(419, ALL, WHITE)
# Fade out: the crowd leaves, one lighter stays lit behind you
for i in range(451, 459): put(i, (L, R), dim((GOLD, PINK)[i % 2], .6 * (459 - i) / 8)); put(i, B, dim(ORANGE, .7 if i % 2 else .5))
put(459, (L, R), OFF)
for i in range(459, 471): put(i, B, dim(ORANGE, .3 + .08 * math.sin(i * 2.1)))
put(471, ALL, OFF)

def timeline():
    """[(seconds, bulb, rgb)] in order, leaving out repeats of the same color."""
    out, last = [], {}
    for (beat, bulb), c in sorted(cues.items(), key=lambda x: x[0]):
        if last.get(bulb) != c: out.append((max(0, when(beat)), bulb, c)); last[bulb] = c
    return out
