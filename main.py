"""Night Shift Operator: a retro-futuristic mission patch.

A deterministic PIL illustration, drawn at 2x and downscaled to
1024x1024. High contrast by design so the emblem reads at sleeve
size: a cream stitched ring on deep navy, a robot operator with a
glowing visor and headset under a crescent moon and an orbiting
satellite, retro horizon stripes, and crisp curved lettering --
NIGHT SHIFT OPERATOR over the top, AUTONOMOUS UNIT under it.
No external assets and no randomness: the starfield is a fixed
arithmetic pattern, so every run is byte-identical.
"""

import math
import os

from PIL import Image, ImageDraw, ImageFont

S = 2
W = H = 1024 * S
NAVY = (13, 18, 43)
NAVY2 = (24, 32, 72)
CREAM = (246, 233, 204)
ORANGE = (240, 138, 62)
RED = (214, 84, 74)
TEAL = (64, 196, 190)
GOLD = (248, 196, 84)


def font(size):
    for name in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size * S)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size * S)
    except TypeError:
        return ImageFont.load_default()


def sc(box):
    return [v * S for v in box]


def ellipse(d, box, **kw):
    d.ellipse(sc(box), **kw)


def rrect(d, box, radius, **kw):
    d.rounded_rectangle(sc(box), radius=radius * S, **kw)


def line(d, pts, fill, width):
    d.line([(x * S, y * S) for x, y in pts], fill=fill, width=width * S,
           joint="curve")


def poly(d, pts, **kw):
    d.polygon([(x * S, y * S) for x, y in pts], **kw)


def arc(d, box, start, end, fill, width):
    d.arc(sc(box), start, end, fill=fill, width=width * S)


def text(d, xy, s, size, fill, anchor="mm"):
    d.text((xy[0] * S, xy[1] * S), s, font=font(size), fill=fill,
           anchor=anchor)


def star(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        t = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(t), cy + rad * math.sin(t)))
    poly(d, pts, fill=fill)


def curved_text(img, centre, radius, s, size, fill, flip=False):
    """Lettering along a circular arc, each glyph rotated to tangent."""
    cx, cy = centre
    total = len(s)
    # Arc the line occupies: glyph advance over radius, capped.
    span = min(2.35, total * size * 0.80 / radius)
    for i, ch in enumerate(s):
        if ch == " ":
            continue
        t = -span / 2 + span * (i / max(1, total - 1))
        if flip:
            angle = math.pi / 2 - t
            rotation = math.degrees(t)
        else:
            angle = -math.pi / 2 + t
            rotation = -math.degrees(t)
        x = cx + radius * math.cos(angle)
        y = cy + radius * math.sin(angle)
        glyph = Image.new("RGBA", (90 * S, 90 * S), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glyph)
        gd.text((45 * S, 45 * S), ch, font=font(size), fill=fill, anchor="mm")
        glyph = glyph.rotate(rotation, resample=Image.BICUBIC, expand=False)
        img.alpha_composite(glyph, (int((x - 45) * S), int((y - 45) * S)))


def dashed_circle(d, centre, radius, fill, width, dash=14, gap=10):
    cx, cy = centre
    circumference = 2 * math.pi * radius
    steps = int(circumference / (dash + gap))
    for i in range(steps):
        a0 = i / steps * 360
        a1 = a0 + 360 * dash / circumference
        arc(d, [cx - radius, cy - radius, cx + radius, cy + radius],
            a0, a1, fill, width)


def draw():
    img = Image.new("RGBA", (W, H), NAVY + (255,))
    d = ImageDraw.Draw(img, "RGBA")

    # Deep-space backdrop: fixed starfield and corner halftone dots.
    for i in range(150):
        x = (i * 173 + 61) % 1024
        y = (i * 269 + 37) % 1024
        r = 1.6 + (i % 4) * 0.9
        colour = CREAM if i % 5 else GOLD
        ellipse(d, [x - r, y - r, x + r, y + r], fill=colour + (190,))
    for corner_x, corner_y in [(0, 0), (1024, 0), (0, 1024), (1024, 1024)]:
        for row in range(6):
            for col in range(6):
                x = corner_x + (1 if corner_x == 0 else -1) * (26 + col * 30)
                y = corner_y + (1 if corner_y == 0 else -1) * (26 + row * 30)
                r = max(1.5, 7 - (row + col) * 0.8)
                ellipse(d, [x - r, y - r, x + r, y + r], fill=TEAL + (70,))

    cx, cy, radius = 512, 448, 372

    # Patch interior on its own layer, clipped to the circle.
    inner = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    idr = ImageDraw.Draw(inner, "RGBA")
    ellipse(idr, [cx - radius, cy - radius, cx + radius, cy + radius],
            fill=NAVY2)
    # Inner stars.
    for i in range(70):
        x = cx - 330 + (i * 211 + 43) % 660
        y = cy - 330 + (i * 157 + 29) % 470
        r = 1.4 + (i % 3)
        ellipse(idr, [x - r, y - r, x + r, y + r],
                fill=(CREAM if i % 4 else TEAL) + (200,))

    # Retro horizon: striped sun sinking behind banded ground.
    sun_x, sun_y, sun_r = cx, cy + 118, 252
    bands = [(RED, 0), (ORANGE, 34), (GOLD, 68), (TEAL, 102)]
    for colour, dy in bands:
        idr.pieslice(sc([sun_x - sun_r, sun_y - sun_r + dy,
                         sun_x + sun_r, sun_y + sun_r + dy]),
                     0, 180, fill=colour)
    arc(idr, [sun_x - sun_r, sun_y - sun_r, sun_x + sun_r, sun_y + sun_r],
        180, 360, CREAM, 5)
    for i, colour in enumerate([TEAL, GOLD, ORANGE, RED]):
        y = cy + 238 + i * 30
        rrect(idr, [cx - radius, y, cx + radius, y + 17], 8, fill=colour)

    # Crescent moon, upper left inside the patch.
    ellipse(idr, [cx - 262, cy - 182, cx - 190, cy - 110], fill=GOLD)
    ellipse(idr, [cx - 238, cy - 194, cx - 166, cy - 122], fill=NAVY2)
    star(idr, cx - 150, cy - 164, 16, CREAM)

    # Orbit ring and satellite, upper right, inside the lettering.
    arc(idr, [cx + 82, cy - 212, cx + 262, cy - 78], 195, 360, TEAL, 5)
    for i in range(9):
        t = math.radians(205 + i * 18)
        x = cx + 172 + 90 * math.cos(t)
        y = cy - 145 + 67 * math.sin(t)
        ellipse(idr, [x - 4, y - 4, x + 4, y + 4], fill=TEAL)
    sx, sy = cx + 192, cy - 178
    rrect(idr, [sx - 26, sy - 18, sx + 26, sy + 18], 7, fill=CREAM)
    poly(idr, [(sx - 26, sy), (sx - 84, sy - 26), (sx - 84, sy + 26)],
         fill=TEAL)
    poly(idr, [(sx + 26, sy), (sx + 84, sy - 26), (sx + 84, sy + 26)],
         fill=TEAL)
    ellipse(idr, [sx - 9, sy - 9, sx + 9, sy + 9], fill=RED)
    line(idr, [(sx, sy + 18), (sx - 18, sy + 48)], CREAM, 5)
    ellipse(idr, [sx - 26, sy + 44, sx - 10, sy + 60], fill=GOLD)

    # ---- The operator ----
    # Shoulders and uniform, badge and chest light.
    poly(idr, [(cx - 168, cy + 330), (cx - 128, cy + 196),
               (cx + 128, cy + 196), (cx + 168, cy + 330)], fill=(18, 26, 58))
    poly(idr, [(cx - 128, cy + 196), (cx + 128, cy + 196),
               (cx + 148, cy + 330), (cx - 148, cy + 330)], fill=(30, 42, 88))
    line(idr, [(cx, cy + 210), (cx, cy + 330)], TEAL, 6)
    star(idr, cx - 76, cy + 252, 24, GOLD)
    ellipse(idr, [cx + 52, cy + 232, cx + 92, cy + 272], fill=TEAL)
    ellipse(idr, [cx + 63, cy + 243, cx + 81, cy + 261], fill=CREAM)
    rrect(idr, [cx - 58, cy + 292, cx + 58, cy + 322], 9, fill=ORANGE)
    text(idr, (cx, cy + 308), "NS-01", 26, NAVY)

    # Neck and head: a friendly rounded robot, cream shell.
    rrect(idr, [cx - 34, cy + 150, cx + 34, cy + 212], 10, fill=(150, 162, 190))
    for i in range(3):
        line(idr, [(cx - 34, cy + 168 + i * 16), (cx + 34, cy + 168 + i * 16)],
             NAVY, 5)
    rrect(idr, [cx - 142, cy - 128, cx + 142, cy + 168], 96, fill=CREAM)
    rrect(idr, [cx - 142, cy - 128, cx + 142, cy + 168], 96,
          outline=NAVY, width=7 * S)

    # Antenna with a tiny moon on top: it works the night shift.
    line(idr, [(cx, cy - 128), (cx, cy - 196)], CREAM, 9)
    ellipse(idr, [cx - 27, cy - 250, cx + 27, cy - 196], fill=GOLD)
    ellipse(idr, [cx - 8, cy - 258, cx + 40, cy - 210], fill=NAVY2)
    ellipse(idr, [cx - 10, cy - 140, cx + 10, cy - 120], fill=ORANGE)

    # Headset: band over the shell, orange ear cups, mic boom.
    arc(idr, [cx - 162, cy - 168, cx + 162, cy + 92], 180, 360, ORANGE, 22)
    rrect(idr, [cx - 178, cy - 30, cx - 126, cy + 66], 22, fill=ORANGE)
    rrect(idr, [cx + 126, cy - 30, cx + 178, cy + 66], 22, fill=ORANGE)
    ellipse(idr, [cx - 166, cy - 2, cx - 138, cy + 38], fill=RED)
    ellipse(idr, [cx + 138, cy - 2, cx + 166, cy + 38], fill=RED)
    line(idr, [(cx + 152, cy + 60), (cx + 96, cy + 128), (cx + 44, cy + 132)],
         ORANGE, 11)
    ellipse(idr, [cx + 28, cy + 118, cx + 58, cy + 148], fill=RED)

    # Visor face: dark glass, glowing teal eyes, calm smile.
    rrect(idr, [cx - 108, cy - 78, cx + 108, cy + 104], 72, fill=(10, 16, 38))
    rrect(idr, [cx - 108, cy - 78, cx + 108, cy + 104], 72,
          outline=TEAL, width=5 * S)
    for ex in (cx - 52, cx + 52):
        ellipse(idr, [ex - 30, cy - 34, ex + 30, cy + 26], fill=TEAL + (70,))
        ellipse(idr, [ex - 17, cy - 22, ex + 17, cy + 14], fill=TEAL)
        ellipse(idr, [ex - 6, cy - 16, ex + 7, cy - 3], fill=CREAM)
    arc(idr, [cx - 42, cy + 18, cx + 42, cy + 82], 25, 155, TEAL, 9)
    ellipse(idr, [cx - 96, cy + 34, cx - 58, cy + 62], fill=RED + (150,))
    ellipse(idr, [cx + 58, cy + 34, cx + 96, cy + 62], fill=RED + (150,))
    # Three status pips on the forehead.
    for i, colour in enumerate([RED, GOLD, TEAL]):
        x = cx - 34 + i * 34
        ellipse(idr, [x - 10, cy - 112, x + 10, cy - 92], fill=colour)

    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse(sc([cx - radius, cy - radius, cx + radius, cy + radius]),
               fill=255)
    img.paste(inner, (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")

    # Patch rings: cream border, stitched seam, teal pinstripe.
    ellipse(d, [cx - radius - 26, cy - radius - 26,
                cx + radius + 26, cy + radius + 26],
            outline=CREAM, width=34 * S)
    ellipse(d, [cx - radius + 8, cy - radius + 8,
                cx + radius - 8, cy + radius - 8],
            outline=TEAL, width=5 * S)
    dashed_circle(d, (cx, cy), radius + 46, RED, 6)

    # Curved lettering: title inside the top, unit name on the cream
    # ring at the bottom where it stays crisp against the border.
    curved_text(img, (cx, cy), radius - 52, "NIGHT SHIFT OPERATOR", 44, CREAM)
    # PIL ellipse outlines grow inward, so the cream ring spans
    # radius-8..radius+26 and its centre line is radius+9.
    curved_text(img, (cx, cy), radius + 9, "AUTONOMOUS UNIT", 22, NAVY,
                flip=True)
    d = ImageDraw.Draw(img, "RGBA")
    star(d, cx - radius + 66, cy + 6, 20, GOLD)
    star(d, cx + radius - 66, cy + 6, 20, GOLD)

    # Ribbon banner under the patch.
    poly(d, [(212, 902), (150, 868), (176, 934), (150, 992), (228, 962)],
         fill=RED)
    poly(d, [(812, 902), (874, 868), (848, 934), (874, 992), (796, 962)],
         fill=RED)
    rrect(d, [212, 884, 812, 968], 18, fill=ORANGE,
          outline=CREAM, width=5 * S)
    text(d, (512, 927), "WHILE YOU SLEEP, I WATCH", 36, NAVY)

    return img.convert("RGB").resize((1024, 1024), Image.LANCZOS)


def main() -> None:
    img = draw()
    assert img.size == (1024, 1024)
    try:
        os.makedirs("/output", exist_ok=True)
        img.save("/output/entry.png", format="PNG", optimize=True)
    except OSError:
        os.makedirs("output", exist_ok=True)
        img.save("output/entry.png", format="PNG", optimize=True)


if __name__ == "__main__":
    main()
