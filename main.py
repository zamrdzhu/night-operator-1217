"""Night Shift Operator: a retro-futuristic mission patch.

Pure standard library -- no Pillow, no fonts, no assets. A small
supersampling rasterizer (polygon / ellipse / rounded-rect /
thick-line fills on a bytearray at 2x, box-downsampled) plus a
hand-built vector stroke font for the lettering, encoded as PNG
with zlib/struct. Deterministic: the starfield is a fixed
arithmetic pattern, so every run is byte-identical.

Concept: high contrast so the emblem reads at sleeve size -- a
cream stitched ring on deep navy, a robot operator with a glowing
visor and headset under a crescent moon and an orbiting satellite,
retro horizon stripes, curved lettering (NIGHT SHIFT OPERATOR over
the top, AUTONOMOUS UNIT on the ring below) and a ribbon reading
WHILE YOU SLEEP, I WATCH.
"""

import math
import os
import struct
import zlib

S = 2                      # supersampling factor
SIZE = 1024                # final image is SIZE x SIZE
W = H = SIZE * S

NAVY = (13, 18, 43)
NAVY2 = (24, 32, 72)
DARK = (10, 16, 38)
CREAM = (246, 233, 204)
ORANGE = (240, 138, 62)
RED = (214, 84, 74)
TEAL = (64, 196, 190)
GOLD = (248, 196, 84)
STEEL = (150, 162, 190)
UNIFORM = (30, 42, 88)
UNIFORM_DARK = (18, 26, 58)


class Canvas:
    """RGB bytearray canvas; all public coords are in 1024-space."""

    def __init__(self, colour):
        self.px = bytearray(bytes(colour) * (W * H))
        self.clip = None   # (cx, cy, r) in device px, or None

    # -- low level -------------------------------------------------
    def _span(self, y, x0, x1, colour, alpha=255):
        if y < 0 or y >= H or x1 < x0:
            return
        if self.clip is not None:
            ccx, ccy, cr = self.clip
            dy = (y + 0.5) - ccy
            if abs(dy) >= cr:
                return
            dx = math.sqrt(cr * cr - dy * dy)
            x0 = max(x0, int(math.ceil(ccx - dx)))
            x1 = min(x1, int(math.floor(ccx + dx)))
            if x1 < x0:
                return
        x0 = max(x0, 0)
        x1 = min(x1, W - 1)
        if x1 < x0:
            return
        base = (y * W + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.px[base:base + n * 3] = bytes(colour) * n
        else:
            inv = 255 - alpha
            r, g, b = colour
            px = self.px
            for i in range(base, base + n * 3, 3):
                px[i] = (r * alpha + px[i] * inv) // 255
                px[i + 1] = (g * alpha + px[i + 1] * inv) // 255
                px[i + 2] = (b * alpha + px[i + 2] * inv) // 255

    # -- shapes (1024-space coords) --------------------------------
    def ellipse(self, cx, cy, rx, ry, colour, alpha=255):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        y0 = int(math.floor(cy - ry))
        y1 = int(math.ceil(cy + ry))
        for y in range(y0, y1 + 1):
            t = ((y + 0.5) - cy) / ry
            if abs(t) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self._span(y, int(math.ceil(cx - dx)),
                       int(math.floor(cx + dx)), colour, alpha)

    def circle(self, cx, cy, r, colour, alpha=255):
        self.ellipse(cx, cy, r, r, colour, alpha)

    def ring(self, cx, cy, r, width, colour, alpha=255):
        """Circle outline of the given stroke width, centred on r."""
        cx, cy = cx * S, cy * S
        ro = (r + width / 2.0) * S
        ri = max(0.0, (r - width / 2.0) * S)
        for y in range(int(math.floor(cy - ro)),
                       int(math.ceil(cy + ro)) + 1):
            dy = (y + 0.5) - cy
            if abs(dy) >= ro:
                continue
            dxo = math.sqrt(ro * ro - dy * dy)
            xo0 = int(math.ceil(cx - dxo))
            xo1 = int(math.floor(cx + dxo))
            if abs(dy) < ri:
                dxi = math.sqrt(ri * ri - dy * dy)
                self._span(y, xo0, int(math.floor(cx - dxi)), colour, alpha)
                self._span(y, int(math.ceil(cx + dxi)), xo1, colour, alpha)
            else:
                self._span(y, xo0, xo1, colour, alpha)

    def rrect(self, x0, y0, x1, y1, radius, colour, alpha=255):
        x0, y0, x1, y1, radius = (v * S for v in (x0, y0, x1, y1, radius))
        for y in range(int(math.floor(y0)), int(math.ceil(y1)) + 1):
            yc = y + 0.5
            if yc < y0 or yc > y1:
                continue
            inset = 0.0
            if yc < y0 + radius:
                dy = (y0 + radius) - yc
                inset = radius - math.sqrt(max(0.0, radius ** 2 - dy ** 2))
            elif yc > y1 - radius:
                dy = yc - (y1 - radius)
                inset = radius - math.sqrt(max(0.0, radius ** 2 - dy ** 2))
            self._span(y, int(math.ceil(x0 + inset)),
                       int(math.floor(x1 - inset)), colour, alpha)

    def poly(self, pts, colour, alpha=255):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(math.floor(min(ys))),
                       int(math.ceil(max(ys))) + 1):
            yc = y + 0.5
            hits = []
            for i in range(len(pts)):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % len(pts)]
                if (ay <= yc < by) or (by <= yc < ay):
                    hits.append(ax + (yc - ay) * (bx - ax) / (by - ay))
            hits.sort()
            for i in range(0, len(hits) - 1, 2):
                self._span(y, int(math.ceil(hits[i])),
                           int(math.floor(hits[i + 1])), colour, alpha)

    def line(self, pts, width, colour, alpha=255):
        """Thick polyline with round caps/joins (stamped discs)."""
        step = max(1.0, width * 0.3)
        for i in range(len(pts) - 1):
            ax, ay = pts[i]
            bx, by = pts[i + 1]
            dist = math.hypot(bx - ax, by - ay)
            n = max(1, int(dist / step))
            for k in range(n + 1):
                t = k / n
                self.circle(ax + (bx - ax) * t, ay + (by - ay) * t,
                            width / 2.0, colour, alpha)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, colour,
            alpha=255):
        """Elliptical arc stroke; angles clockwise from 3 o'clock."""
        sweep = end_deg - start_deg
        steps = max(2, int(abs(sweep) / 2.0))
        pts = []
        for i in range(steps + 1):
            t = math.radians(start_deg + sweep * i / steps)
            pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
        self.line(pts, width, colour, alpha)

    def dashed_circle(self, cx, cy, r, width, colour, dash=15.0, gap=11.0):
        period = dash + gap
        steps = int(2 * math.pi * r / 2.0)
        for i in range(steps + 1):
            t = 2 * math.pi * i / steps
            if (t * r) % period < dash:
                self.circle(cx + r * math.cos(t), cy + r * math.sin(t),
                            width / 2.0, colour)

    def star(self, cx, cy, r, colour, alpha=255):
        pts = []
        for i in range(10):
            t = -math.pi / 2 + i * math.pi / 5
            rad = r if i % 2 == 0 else r * 0.45
            pts.append((cx + rad * math.cos(t), cy + rad * math.sin(t)))
        self.poly(pts, colour, alpha)

    def band(self, cx, cy, r, y_top, y_bot, colour):
        """Horizontal stripe clipped inside a circle (sunset bands)."""
        for yy in range(int(y_top * S), int(y_bot * S) + 1):
            dy = (yy + 0.5) / S - cy
            if abs(dy) >= r:
                continue
            dx = math.sqrt(r * r - dy * dy)
            self._span(yy, int(math.ceil((cx - dx) * S)),
                       int(math.floor((cx + dx) * S)), colour)


# ------------------------------------------------------------------
# Vector stroke font: glyphs on a 4 x 6 grid, drawn as thick lines.
# ------------------------------------------------------------------
GLYPHS = {
    "A": [[(0, 6), (2, 0), (4, 6)], [(0.9, 4), (3.1, 4)]],
    "C": [[(4, 1.1), (2.9, 0), (1.1, 0), (0, 1.4), (0, 4.6),
           (1.1, 6), (2.9, 6), (4, 4.9)]],
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3.2, 3)]],
    "F": [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3.2, 3)]],
    "G": [[(4, 1.1), (2.9, 0), (1.1, 0), (0, 1.4), (0, 4.6),
           (1.1, 6), (2.9, 6), (4, 4.9), (4, 3.4), (2.5, 3.4)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(2, 0), (2, 6)], [(0.7, 0), (3.3, 0)], [(0.7, 6), (3.3, 6)]],
    "L": [[(0, 0), (0, 6), (4, 6)]],
    "M": [[(0, 6), (0, 0), (2, 2.7), (4, 0), (4, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [[(1.1, 0), (2.9, 0), (4, 1.3), (4, 4.7), (2.9, 6),
           (1.1, 6), (0, 4.7), (0, 1.3), (1.1, 0)]],
    "P": [[(0, 6), (0, 0), (2.9, 0), (4, 1.1), (4, 2.5),
           (2.9, 3.4), (0, 3.4)]],
    "R": [[(0, 6), (0, 0), (2.9, 0), (4, 1.1), (4, 2.5),
           (2.9, 3.4), (0, 3.4)], [(2.2, 3.4), (4, 6)]],
    "S": [[(4, 1), (2.9, 0), (1.1, 0), (0, 1.2), (0, 2.4),
           (1.2, 3.2), (2.9, 3.8), (4, 4.6), (4, 5.3),
           (2.9, 6), (1, 6), (0, 5)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "U": [[(0, 0), (0, 4.7), (1.1, 6), (2.9, 6), (4, 4.7), (4, 0)]],
    "W": [[(0, 0), (0.9, 6), (2, 2.9), (3.1, 6), (4, 0)]],
    "Y": [[(0, 0), (2, 2.9), (4, 0)], [(2, 2.9), (2, 6)]],
    "0": [[(1.1, 0), (2.9, 0), (4, 1.3), (4, 4.7), (2.9, 6),
           (1.1, 6), (0, 4.7), (0, 1.3), (1.1, 0)]],
    "1": [[(1, 1.3), (2.4, 0), (2.4, 6)], [(1, 6), (3.6, 6)]],
    "-": [[(0.6, 3), (3.4, 3)]],
    ",": [[(2.5, 4.9), (1.9, 6.4)]],
}


def draw_glyph(cv, ch, centre, right, down, height, colour):
    strokes = GLYPHS.get(ch)
    if not strokes:
        return
    width = height * 2.0 / 3.0
    stroke = max(2.4, height * 0.17)
    for path in strokes:
        pts = []
        for gx, gy in path:
            lx = (gx / 4.0 - 0.5) * width
            ly = (gy / 6.0 - 0.5) * height
            pts.append((centre[0] + right[0] * lx + down[0] * ly,
                        centre[1] + right[1] * lx + down[1] * ly))
        cv.line(pts, stroke, colour)


def curved_text(cv, text, cx, cy, radius, height, colour, flip=False):
    advance = height * 0.85
    total = (len(text) - 1) * advance
    for i, ch in enumerate(text):
        offset = i * advance - total / 2.0
        if flip:   # along the bottom, upright, reading left to right
            a = math.pi / 2 - offset / radius
            right = (math.sin(a), -math.cos(a))
            down = (math.cos(a), math.sin(a))
        else:      # along the top
            a = -math.pi / 2 + offset / radius
            right = (-math.sin(a), math.cos(a))
            down = (-math.cos(a), -math.sin(a))
        centre = (cx + radius * math.cos(a), cy + radius * math.sin(a))
        draw_glyph(cv, ch, centre, right, down, height, colour)


def straight_text(cv, text, cx, cy, height, colour):
    advance = height * 0.85
    total = (len(text) - 1) * advance
    for i, ch in enumerate(text):
        draw_glyph(cv, ch, (cx - total / 2.0 + i * advance, cy),
                   (1, 0), (0, 1), height, colour)


# ------------------------------------------------------------------
def draw():
    cv = Canvas(NAVY)

    # Deep-space backdrop: fixed starfield, corner halftone dots.
    for i in range(150):
        x = (i * 173 + 61) % 1024
        y = (i * 269 + 37) % 1024
        r = 1.6 + (i % 4) * 0.9
        cv.circle(x, y, r, GOLD if i % 5 == 0 else CREAM, alpha=190)
    for corner_x, corner_y in [(0, 0), (1024, 0), (0, 1024), (1024, 1024)]:
        for row in range(6):
            for col in range(6):
                x = corner_x + (1 if corner_x == 0 else -1) * (26 + col * 30)
                y = corner_y + (1 if corner_y == 0 else -1) * (26 + row * 30)
                cv.circle(x, y, max(1.5, 7 - (row + col) * 0.8), TEAL,
                          alpha=70)

    cx, cy, radius = 512, 448, 372

    # ---- patch interior, clipped to the circle ----
    cv.clip = (cx * S, cy * S, radius * S)
    cv.circle(cx, cy, radius, NAVY2)
    for i in range(70):
        x = cx - 330 + (i * 211 + 43) % 660
        y = cy - 330 + (i * 157 + 29) % 470
        cv.circle(x, y, 1.4 + (i % 3),
                  TEAL if i % 4 == 0 else CREAM, alpha=200)

    # Retro horizon: banded sunset semicircle, striped ground.
    sun_y, sun_r = cy + 118, 252
    for colour, dy in [(RED, 0), (ORANGE, 34), (GOLD, 68), (TEAL, 102)]:
        cv.band(cx, sun_y, sun_r, sun_y + dy, sun_y + dy + 25, colour)
    cv.arc(cx, sun_y, sun_r, sun_r, 180, 360, 5, CREAM)
    for i, colour in enumerate([TEAL, GOLD, ORANGE, RED]):
        y = cy + 238 + i * 30
        cv.rrect(cx - radius, y, cx + radius, y + 17, 8, colour)

    # Crescent moon, upper left (kept clear of the title arc).
    cv.circle(cx - 240, cy - 104, 34, GOLD)
    cv.circle(cx - 218, cy - 116, 34, NAVY2)
    cv.star(cx - 168, cy - 132, 15, CREAM)

    # Orbit track and satellite, upper right, below the title arc.
    cv.arc(cx + 178, cy - 118, 88, 58, 195, 360, 5, TEAL)
    for i in range(9):
        t = math.radians(205 + i * 18)
        cv.circle(cx + 178 + 88 * math.cos(t), cy - 118 + 58 * math.sin(t),
                  4, TEAL)
    sx, sy = cx + 196, cy - 146
    cv.poly([(sx - 24, sy), (sx - 86, sy - 27), (sx - 86, sy + 27)], TEAL)
    cv.poly([(sx + 24, sy), (sx + 86, sy - 27), (sx + 86, sy + 27)], TEAL)
    cv.rrect(sx - 27, sy - 19, sx + 27, sy + 19, 7, CREAM)
    cv.circle(sx, sy, 9, RED)
    cv.line([(sx, sy + 19), (sx - 18, sy + 48)], 5, CREAM)
    cv.circle(sx - 18, sy + 52, 8, GOLD)

    # ---- the operator ----
    # Shoulders / uniform, badge, chest light, nameplate.
    cv.poly([(cx - 170, cy + 335), (cx - 128, cy + 196),
             (cx + 128, cy + 196), (cx + 170, cy + 335)], UNIFORM_DARK)
    cv.poly([(cx - 128, cy + 196), (cx + 128, cy + 196),
             (cx + 150, cy + 335), (cx - 150, cy + 335)], UNIFORM)
    cv.line([(cx, cy + 212), (cx, cy + 335)], 6, TEAL)
    cv.star(cx - 78, cy + 252, 24, GOLD)
    cv.circle(cx + 72, cy + 252, 20, TEAL)
    cv.circle(cx + 72, cy + 252, 9, CREAM)
    cv.rrect(cx - 58, cy + 292, cx + 58, cy + 322, 9, ORANGE)
    straight_text(cv, "NS-01", cx, cy + 307, 19, NAVY)

    # Neck, then the cream robot shell with a navy keyline.
    cv.rrect(cx - 34, cy + 150, cx + 34, cy + 214, 10, STEEL)
    for i in range(3):
        cv.line([(cx - 34, cy + 168 + i * 16),
                 (cx + 34, cy + 168 + i * 16)], 5, NAVY)
    cv.rrect(cx - 146, cy - 132, cx + 146, cy + 172, 100, NAVY)
    cv.rrect(cx - 139, cy - 125, cx + 139, cy + 165, 94, CREAM)

    # Antenna topped with a tiny crescent: it works the night shift.
    cv.line([(cx, cy - 125), (cx, cy - 196)], 9, CREAM)
    cv.circle(cx, cy - 222, 27, GOLD)
    cv.circle(cx + 15, cy - 233, 24, NAVY2)
    cv.circle(cx, cy - 128, 10, ORANGE)

    # Headset: band, orange ear cups, mic boom.
    cv.arc(cx, cy - 38, 162, 130, 180, 360, 22, ORANGE)
    cv.rrect(cx - 180, cy - 30, cx - 126, cy + 66, 22, ORANGE)
    cv.rrect(cx + 126, cy - 30, cx + 180, cy + 66, 22, ORANGE)
    cv.ellipse(cx - 153, cy + 18, 14, 20, RED)
    cv.ellipse(cx + 153, cy + 18, 14, 20, RED)
    cv.line([(cx + 154, cy + 60), (cx + 96, cy + 128),
             (cx + 46, cy + 132)], 11, ORANGE)
    cv.circle(cx + 42, cy + 132, 15, RED)

    # Visor face: dark glass, teal keyline, glowing eyes, calm smile.
    cv.rrect(cx - 108, cy - 78, cx + 108, cy + 104, 72, TEAL)
    cv.rrect(cx - 103, cy - 73, cx + 103, cy + 99, 68, DARK)
    for ex in (cx - 52, cx + 52):
        cv.ellipse(ex, cy - 4, 31, 31, TEAL, alpha=70)
        cv.ellipse(ex, cy - 4, 17, 18, TEAL)
        cv.circle(ex + 1, cy - 10, 6, CREAM)
    cv.arc(cx, cy + 48, 42, 34, 25, 155, 9, TEAL)
    cv.ellipse(cx - 77, cy + 48, 19, 14, RED, alpha=150)
    cv.ellipse(cx + 77, cy + 48, 19, 14, RED, alpha=150)
    for i, colour in enumerate([RED, GOLD, TEAL]):   # status pips
        cv.circle(cx - 34 + i * 34, cy - 102, 10, colour)

    cv.clip = None

    # Patch rings: cream border, teal pinstripe, red stitched seam.
    cv.ring(cx, cy, radius + 9, 34, CREAM)
    cv.ring(cx, cy, radius - 12, 5, TEAL)
    cv.dashed_circle(cx, cy, radius + 46, 6, RED)

    # Lettering and flanking stars.
    curved_text(cv, "NIGHT SHIFT OPERATOR", cx, cy, radius - 52, 42, CREAM)
    curved_text(cv, "AUTONOMOUS UNIT", cx, cy, radius + 9, 21, NAVY,
                flip=True)
    cv.star(cx - radius + 62, cy + 6, 20, GOLD)
    cv.star(cx + radius - 62, cy + 6, 20, GOLD)

    # Ribbon banner under the patch.
    cv.poly([(212, 902), (150, 868), (176, 934), (150, 992),
             (228, 962)], RED)
    cv.poly([(812, 902), (874, 868), (848, 934), (874, 992),
             (796, 962)], RED)
    cv.rrect(212, 884, 812, 968, 18, CREAM)
    cv.rrect(217, 889, 807, 963, 15, ORANGE)
    straight_text(cv, "WHILE YOU SLEEP, I WATCH", 512, 927, 28, NAVY)

    return cv


def downsample(cv):
    """Box-downsample the 2x canvas to 1024x1024 RGB bytes."""
    src = cv.px
    out = bytearray(SIZE * SIZE * 3)
    stride = W * 3
    for y in range(SIZE):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * SIZE * 3
        for x in range(SIZE):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            out[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3] + 2) // 4
            out[o + 1] = (src[i0 + 1] + src[i0 + 4] +
                          src[i1 + 1] + src[i1 + 4] + 2) // 4
            out[o + 2] = (src[i0 + 2] + src[i0 + 5] +
                          src[i1 + 2] + src[i1 + 5] + 2) // 4
            o += 3
    return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    row = SIZE * 3
    for y in range(SIZE):
        raw.append(0)                       # filter: none
        raw += rgb[y * row:(y + 1) * row]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    data = png_bytes(downsample(draw()))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
            fh.write(data)
    except OSError:
        os.makedirs("output", exist_ok=True)
        with open(os.path.join("output", "entry.png"), "wb") as fh:
            fh.write(data)


if __name__ == "__main__":
    main()
