"""Vice City sunset show for 'Run Away With Me'. Edit here, then rerun play.py.

Times are beats: beat 0 = 0.384 s, 119 BPM, 4 beats a bar, sections on bar lines.
Fastest pulsing is 2 flashes a second.
"""
import math
from pathlib import Path
from bulb import LEFT as L, RIGHT as R, BACK as B

SONG, T0, PERIOD = str(Path(__file__).parent / "songs" / "runaway.wav"), 0.3841, 60 / 119
SECTIONS = [(0, "Sunset over the bay"), (32, "Night drive, streetlights"), (64, "Neon signs"),
            (96, "Heat rising"), (124, "Hush"), (128, "CHORUS 1: Vice sunset"), (192, "Lights out"),
            (196, "Ocean Drive"), (224, "Wanted level climbing"), (256, "Hush"),
            (260, "CHORUS 2: pink and teal"), (324, "Police chase"), (356, "Moonlit water"),
            (384, "Sunrise"), (392, "FINAL CHORUS"), (456, "Everything at once"), (488, "Sun goes down")]

PINK, ORANGE, TEAL = (255, 20, 110), (255, 80, 0), (0, 230, 170)
PURPLE, MAGENTA, CYAN = (120, 0, 255), (255, 0, 200), (0, 140, 255)
AMBER, DEEP, HOT = (255, 130, 20), (0, 30, 160), (255, 190, 140)
RED, BLUE, OFF = (255, 0, 0), (0, 0, 255), (0, 0, 0)
RING = [L, B, R]                       # circles around the seat
cues = {}                              # (beat, bulb) -> rgb; later calls override

def dim(c, v): return tuple(round(x * max(0, min(1, v))) for x in c)
def mix(a, b, x): return tuple(round(p + (q - p) * x) for p, q in zip(a, b))
def at(beat, **k):                     # l=, r=, b= or all=
    for name, c in k.items():
        for bulb in ((L, R, B) if name == "all" else ({"l": L, "r": R, "b": B}[name],)):
            cues[(beat, bulb)] = c
def spin(start, end, step, lead, base):
    n = 0; beat = start
    while beat < end:
        x = (beat - start) / (end - start)
        for i, bulb in enumerate(RING):
            cues[(beat, bulb)] = lead(x) if i == n % 3 else base(x)
        beat += step; n += 1

def chorus(start, bars, one, two, back):
    for bar in range(bars):
        s, k = start + bar * 4, bar % 8
        if k < 4:                      # sides trade colors every beat, back answers
            for i in range(4):
                a, c = (one, two) if i % 2 == 0 else (two, one)
                at(s + i, l=a, r=c, b=back if i % 2 else dim(PURPLE, .45))
        elif k < 7:                    # whole room pumps with the kick
            for i in range(4):
                c = (one, two, back, MAGENTA)[(i + k) % 4]
                at(s + i, all=c); at(s + i + .5, all=dim(c, .3))
        else:                          # spin into the next phrase
            spin(s, s + 4, .5, lambda x: HOT, lambda x: dim(mix(one, two, x), .3))
    at(start, all=HOT)                 # the hit
    at(start + .5, l=one, r=two, b=back)

# Intro: slow sunset, colors rolling across the room
for i in range(32):
    w = lambda p: .5 + .5 * math.sin(2 * math.pi * (i / 16 + p)); v = .35 + .45 * i / 32
    at(i, l=dim(mix(ORANGE, PINK, w(0)), v), r=dim(mix(ORANGE, PINK, w(.5)), v), b=dim(mix(PURPLE, MAGENTA, w(.25)), v * .6))
# Verse 1: streetlights pass from the sides to behind you
for s in range(32, 64, 4):
    dark, side = dim(PURPLE, .15), ("l", "r")[(s // 4) % 2]
    at(s, l=dark, r=dark, b=dark); at(s, **{side: AMBER})
    at(s + 1, b=dim(AMBER, .8), **{side: dark}); at(s + 2, b=dark)
# Neon signs flicker either side
for i in range(64, 96):
    at(i, l=PINK if i % 2 == 0 else dim(PINK, .15), r=TEAL if i % 2 else dim(TEAL, .15),
       b=MAGENTA if i % 8 == 7 else dim(PURPLE, .35))
heat = lambda x: mix(PURPLE, PINK, x * 2) if x < .5 else mix(PINK, ORANGE, x * 2 - 1)
spin(96, 112, 1, lambda x: heat(x / 2), lambda x: dim(heat(x / 2), .15))
spin(112, 124, .5, lambda x: heat(.5 + x / 2), lambda x: dim(heat(.5 + x / 2), .15 + .25 * x))
at(124, l=OFF, r=OFF, b=dim(PINK, .3)); at(127, b=OFF)
chorus(128, 16, PINK, ORANGE, TEAL)
at(192, all=OFF); at(194, b=dim(PURPLE, .2))
# Verse 2: Ocean Drive
for i in range(196, 224):
    w = .5 + .5 * math.sin(2 * math.pi * i / 8)
    at(i, l=dim(mix(TEAL, CYAN, w), .55), r=dim(mix(CYAN, TEAL, w), .55), b=PINK if i % 2 else dim(PINK, .15))
# Wanted level: five steps of police color taking over
for i in range(224, 256):
    lvl = (i - 224) * 5 // 32 + 1; v = .15 + .17 * lvl
    a, c = (RED, BLUE) if i % 2 else (BLUE, RED)
    at(i, l=dim(mix(PURPLE, a, lvl / 5), v), r=dim(mix(PURPLE, c, lvl / 5), v), b=dim(PINK, .2 + .12 * lvl) if i % 2 == 0 else dim(PINK, .15))
at(256, l=dim(AMBER, .4), r=OFF, b=OFF); at(257, l=OFF, r=dim(AMBER, .4)); at(258, r=OFF, b=dim(AMBER, .4)); at(259, b=OFF)
chorus(260, 16, PINK, TEAL, ORANGE)
# Police chase
for i in range(324, 356):
    a, c = (RED, BLUE) if i % 2 == 0 else (BLUE, RED)
    at(i, l=a, r=c); at(i + .5, b=c)
at(324, b=OFF)
# Bridge: moonlight on water, then sunrise
for i in range(356, 384, 2):
    w = lambda p: .5 + .5 * math.sin(2 * math.pi * (i / 16 + p))
    at(i, l=dim(mix(DEEP, TEAL, w(0)), .5), r=dim(mix(DEEP, TEAL, w(.33)), .5), b=dim(mix(DEEP, PURPLE, w(.66)), .5))
for i in range(384, 391):
    x = (i - 384) / 6; c = mix(MAGENTA, ORANGE, x)
    at(i, b=dim(c, .3 + .7 * x), l=dim(c, x * .8), r=dim(c, x * .8))
at(391, all=OFF)
chorus(392, 16, ORANGE, PINK, TEAL)
# Last 8 bars: every color, moving
neon = [PINK, ORANGE, TEAL, MAGENTA, CYAN]
for i in range(456, 488):
    if (i // 4) % 2 == 0:
        for j, bulb in enumerate(RING): cues[(i, bulb)] = neon[(i + j) % 5]; cues[(i + .5, bulb)] = dim(neon[(i + j) % 5], .3)
    else:
        for h in (0, .5):
            for j, bulb in enumerate(RING):
                cues[(i + h, bulb)] = HOT if int((i + h) * 2) % 3 == j else neon[(i + j) % 5]
at(488, all=HOT); at(489, all=ORANGE); at(490, all=dim(PINK, .6)); at(491, all=dim(PURPLE, .3)); at(492, all=OFF)

def timeline():
    """[(seconds, bulb, rgb)] in order, leaving out repeats of the same color."""
    out, last = [], {}
    for (beat, bulb), c in sorted(cues.items(), key=lambda x: x[0]):
        if last.get(bulb) != c: out.append((T0 + beat * PERIOD, bulb, c)); last[bulb] = c
    return out
