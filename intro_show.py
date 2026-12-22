"""Show opener: blackout, NASA countdown, liftoff, laser show. Edit here, then rerun.

Beat 0 is where the music starts; the countdown begins before it. 116 BPM.
Beat 16 is liftoff, 44 the moon break, 48 the second drop, 80 the last hit.
"""
from pathlib import Path
from bulb import LEFT as L, RIGHT as R, BACK as B

SONG, PAGE = str(Path(__file__).parent / "songs" / "intro.wav"), "intro.html"
T0, PERIOD = 17.0, 60 / 116
at = lambda b: T0 + b * PERIOD
SLAMS = [1.5, 2.6, 3.7]                          # breakers: left, right, behind
GO = [10.05, 10.4, 10.75]                        # all systems go: left, right, behind
VOICES = [(4.7, 37.88, 39.78), (7.6, 52.34, 56.45), (at(-8) + .4, 72.85, 73.38)]     # start, clip from, clip to
NUMBERS = [(73.42, 74.12), (74.33, 74.78), (75.14, 75.7), (76.2, 76.68), (77.1, 77.56),
           (77.95, 78.46), (78.62, 79.45), (79.63, 80.4), (80.53, 81.33), (81.46, 82.22)]
VOICES += [(at(2 * i - 6), a, z) for i, (a, z) in enumerate(NUMBERS)]
VOICES += [(at(14), 82.58, 83.3), (at(44.5), 123.12, 124.95), (at(85), 91.72, 92.72)]
sec = lambda t: (t - T0) / PERIOD
SECTIONS = [(sec(0), "Blackout"), (sec(4.7), "L.D., go for launch"), (-6, "Countdown"), (14, "Ignition"),
            (16, "LIFTOFF"), (24, "Laser tunnel"), (44, "Heading to the moon"), (48, "LASER SHOW"), (76, "Overload"),
            (80, "SHOWTIME"), (85, "Beautiful")]

RED, ORANGE, AMBER, WHITE = (255, 0, 0), (255, 70, 0), (255, 140, 20), (255, 235, 215)
GREEN, CYAN, BLUE, MAG, VIOLET = (0, 255, 60), (0, 190, 255), (0, 30, 255), (255, 0, 190), (110, 0, 255)
OFF, RING = (0, 0, 0), [L, B, R]
cues = {}
def dim(c, v): return tuple(round(x * v) for x in c)
def mix(a, b, x): return tuple(round(p + (q - p) * x) for p, q in zip(a, b))
def put(beat, bulbs, c):
    for b in bulbs: cues[(round(beat, 4), b)] = c
ALL = (L, R, B)

put(sec(0.05), ALL, OFF)
for t, b in zip(SLAMS, ALL): put(sec(t), b, RED); put(sec(t + .5), b, dim(RED, .3))
put(sec(6.8), ALL, dim(RED, .1))
for t, b in zip(GO, ALL): put(sec(t), b, GREEN)
put(sec(11.8), ALL, dim(BLUE, .3)); put(sec(13.1), ALL, dim(BLUE, .08))
# Countdown: circles the room, blue heating up to red; the last three hit everything
heat = [BLUE, BLUE, CYAN, CYAN, VIOLET, MAG, AMBER, AMBER, ORANGE, RED]
for i, c in enumerate(heat):
    b = 2 * i - 6; hit = ALL if i >= 7 else (RING[i % 3],)
    put(b, ALL, dim(c, .06)); put(b, hit, c); put(b + 1, ALL, dim(c, .12 + .02 * i))
put(14, ALL, OFF); put(14, B, dim(ORANGE, .4)); put(15, B, OFF)
# Liftoff: white, then fire
put(16, ALL, WHITE); put(17, ALL, ORANGE)
for i in range(18, 24):
    for j, b in enumerate(RING): put(i, b, (ORANGE, RED, AMBER)[(i + j) % 3])
# Laser tunnel: sides trade, back answers, spin every fourth bar
def spin(a, z, step, lead, base):
    n = 0; b = a
    while b < z - 1e-6:
        for j, bulb in enumerate(RING): cues[(b, bulb)] = lead if j == n % 3 else base
        b += step; n += 1
def lasers(a, z, pal):
    for i in range(a, z):
        bar = (i - a) // 4; x, y, w = pal[bar % len(pal)]
        if bar % 4 == 3: 
            if (i - a) % 4 == 0: spin(i, i + 4, .5, WHITE, dim(x, .25))
        elif bar % 4 == 2: put(i, ALL, (x, y)[i % 2]); put(i + .5, ALL, dim((x, y)[i % 2], .25))
        else: put(i, L, (x, y)[i % 2]); put(i, R, (y, x)[i % 2]); put(i, B, w if i % 2 else dim(w, .1))
lasers(24, 44, [(CYAN, MAG, BLUE), (GREEN, VIOLET, CYAN), (MAG, CYAN, WHITE), (CYAN, CYAN, BLUE), (GREEN, MAG, VIOLET)])
put(44, ALL, dim(BLUE, .25)); put(45, B, dim(WHITE, .5)); put(47, ALL, OFF)
lasers(48, 76, [(MAG, CYAN, VIOLET), (GREEN, CYAN, BLUE), (MAG, GREEN, WHITE), (VIOLET, CYAN, BLUE)])
put(48, ALL, WHITE)
spin(76, 79.5, .5, WHITE, dim(RED, .5)); put(79.5, ALL, OFF)
put(80, ALL, WHITE); put(82, ALL, VIOLET); put(83, ALL, dim(BLUE, .5)); put(84, ALL, dim(BLUE, .15))
put(85, ALL, dim(AMBER, .7)); put(88, ALL, dim(AMBER, .3)); put(90, ALL, OFF)

def timeline():
    """[(seconds, bulb, rgb)] in order, leaving out repeats of the same color."""
    out, last = [], {}
    for (beat, bulb), c in sorted(cues.items(), key=lambda x: x[0]):
        if last.get(bulb) != c: out.append((at(beat), bulb, c)); last[bulb] = c
    return out
