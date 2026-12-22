"""Draw the whole show as a picture: left / behind / right, 30 s per row."""
from PIL import Image, ImageDraw
import runaway_show as s, bulb
W, H = 1500, 9 * 90; im = Image.new("RGB", (W, H), (25, 25, 30)); d = ImageDraw.Draw(im)
tl = s.timeline()
for k, n in enumerate((bulb.LEFT, bulb.BACK, bulb.RIGHT)):
    ev = [(t, c) for t, b, c in tl if b == n] + [(250, None)]
    for (t, c), (u, _) in zip(ev, ev[1:]):
        while t < u:
            row = int(t // 30); e = min(u, (row + 1) * 30)
            d.rectangle([(t % 30) * 50, row * 90 + 14 + k * 24, (e - row * 30) * 50, row * 90 + 36 + k * 24], fill=c); t = e
for b, name in s.SECTIONS:
    t = s.T0 + b * s.PERIOD; d.text(((t % 30) * 50, int(t // 30) * 90 + 1), name, fill="white")
im.save("preview.png")
gaps = [b[0] - a[0] for n in "ABC" for a, b in zip([x for x in tl if x[1] == n], [x for x in tl if x[1] == n][1:])]
print(len(tl), "cues, closest together on one bulb: %.3f s" % min(gaps))
