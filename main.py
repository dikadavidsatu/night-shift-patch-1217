# SPDX-License-Identifier: MIT
"""Night Shift Operator -- retro-futuristic mission patch.

Pure-stdlib rasteriser: supersampled 2x, box-downscaled, PNG via zlib+struct.
Writes /output/entry.png (OUTPUT_DIR env overrides, for local tests).
"""
import math
import os
import struct
import zlib

S = 2                      # supersampling factor
W = H = 1024               # final size (gate: 1024x1024, <= 1 MiB)
IW, IH = W * S, H * S

# Retro screen-print palette: teal / orange / cream on deep navy.
PAPER  = (247, 235, 203)
CREAM  = (244, 229, 195)
NAVY   = (19, 30, 58)
INK    = (13, 20, 38)
TEAL   = (23, 126, 137)
TEALD  = (17, 75, 90)
TEALL  = (94, 184, 183)
ORANGE = (232, 106, 44)
GOLD   = (242, 165, 65)
PALE   = (168, 218, 220)

buf = bytearray(bytes(PAPER) * (IW * IH))


def px(x, y, c):
    x, y = int(x), int(y)
    if 0 <= x < IW and 0 <= y < IH:
        i = (y * IW + x) * 3
        buf[i:i + 3] = bytes(c)


def span(y, x0, x1, c):
    y = int(y)
    if not (0 <= y < IH):
        return
    x0, x1 = max(0, int(x0)), min(IW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * IW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, c):
    for y in range(int(y0 * S), int(y1 * S) + 1):
        span(y, x0 * S, x1 * S, c)


def circle(cx, cy, r, c):
    cx, cy, r = cx * S, cy * S, r * S
    for y in range(int(cy - r), int(cy + r) + 1):
        d = r * r - (y - cy) ** 2
        if d >= 0:
            w = math.sqrt(d)
            span(y, cx - w, cx + w, c)


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = 1 - ((y - cy) / ry) ** 2
        if t >= 0:
            w = rx * math.sqrt(t)
            span(y, cx - w, cx + w, c)


def poly(pts, c):
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(p)):
            x0, y0 = p[i]
            x1, y1 = p[(i + 1) % len(p)]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], c)


def line(x0, y0, x1, y1, w, c):
    """Thick line with round caps (stamped discs)."""
    d = math.hypot(x1 - x0, y1 - y0)
    n = max(2, int(d * S / 2))
    for i in range(n + 1):
        t = i / n
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, c)


def arc(cx, cy, r, a0, a1, w, c):
    n = max(8, int(abs(a1 - a0) * r * S / 3))
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        circle(cx + r * math.cos(a), cy + r * math.sin(a), w / 2, c)


def ring(cx, cy, r, w, c):
    arc(cx, cy, r, 0, 2 * math.pi, w, c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def star4(cx, cy, r, c, squash=0.22):
    pts = []
    for i in range(8):
        a = -math.pi / 2 + i * math.pi / 4
        rad = r if i % 2 == 0 else r * squash
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    poly(pts, c)


def clip_circle_bands(cx, cy, r, bands):
    """Fill a circle with horizontal retro bands [(y_limit, colour), ...]."""
    for yy in range(int((cy - r) * S), int((cy + r) * S) + 1):
        y = yy / S
        d = r * r - (y - cy) ** 2
        if d < 0:
            continue
        w = math.sqrt(d)
        col = bands[-1][1]
        for lim, cc in bands:
            if y < lim:
                col = cc
                break
        span(yy, (cx - w) * S, (cx + w) * S, col)


# --- 5x7 bitmap font (only the glyphs the patch needs) ---------------------
FONT = {
    'A': ".###./#...#/#...#/#####/#...#/#...#/#...#",
    'E': "#####/#..../#..../####./#..../#..../#####",
    'F': "#####/#..../#..../####./#..../#..../#....",
    'G': ".####/#..../#..../#.###/#...#/#...#/.###.",
    'H': "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    'I': "#####/..#../..#../..#../..#../..#../#####",
    'N': "#...#/##..#/#.#.#/#..##/#...#/#...#/#...#",
    'O': ".###./#...#/#...#/#...#/#...#/#...#/.###.",
    'P': "####./#...#/#...#/####./#..../#..../#....",
    'R': "####./#...#/#...#/####./#.#../#..#./#...#",
    'S': ".####/#..../#..../.###./....#/....#/####.",
    'T': "#####/..#../..#../..#../..#../..#../..#..",
    '0': ".###./#..##/#.#.#/##..#/#...#/#...#/.###.",
    '3': "####./....#/....#/.###./....#/....#/####.",
    ':': "...../..#../..#../...../..#../..#../.....",
    ' ': "...../...../...../...../...../...../.....",
}


def curved_text(text, cx, cy, radius, centre_deg, flip, unit, colour):
    """Letters set on a circle. flip=False: top arc; flip=True: bottom arc
    (glyph tops point to the centre so it reads left-to-right)."""
    adv = (5 * unit + 2.2 * unit) / radius          # angular advance / char
    total = adv * (len(text) - 1)
    for k, ch in enumerate(text):
        if flip:
            a = math.radians(centre_deg) + total / 2 - k * adv
        else:
            a = math.radians(centre_deg) - total / 2 + k * adv
        # radial (outward) and tangential unit vectors
        rx, ry = math.cos(a), math.sin(a)
        tx, ty = -ry, rx
        if flip:
            tx, ty = -tx, -ty
        rows = FONT[ch].split('/')
        for gy, row in enumerate(rows):
            for gx, bit in enumerate(row):
                if bit != '#':
                    continue
                # local coords: u along text, v up (away from centre / in)
                u = (gx - 2) * unit
                v = (3 - gy) * unit
                if flip:
                    v = -v
                bx = cx + radius * rx + u * tx + v * rx
                by = cy + radius * ry + u * ty + v * ry
                # one font pixel = a small rotated square
                h = unit * 0.56
                pts = [(bx + h * (sx * tx + sy * rx),
                        by + h * (sx * ty + sy * ry))
                       for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                poly(pts, colour)


def draw():
    cx = cy = 512

    # --- card ground: cream paper, thin teal frame, corner ticks ----------
    rect(0, 0, 1023, 1023, PAPER)
    for (x0, y0, x1, y1) in ((30, 30, 993, 34), (30, 989, 993, 993),
                             (30, 30, 34, 993), (989, 30, 993, 993)):
        rect(x0, y0, x1, y1, TEALD)
    for (x, y) in ((30, 30), (993, 30), (30, 993), (993, 993)):
        circle(x, y, 11, ORANGE)
        circle(x, y, 5, PAPER)

    # --- patch body ---------------------------------------------------------
    circle(cx, cy, 462, INK)                 # drop edge
    circle(cx, cy, 456, ORANGE)              # embroidered rim
    # dashed stitch ring on the rim
    for i in range(72):
        a = i * 2 * math.pi / 72
        if i % 2 == 0:
            arc(cx, cy, 444, a, a + 2 * math.pi / 72 * 0.72, 7, CREAM)
    circle(cx, cy, 432, NAVY)                # lettering band
    ring(cx, cy, 432, 5, CREAM)
    ring(cx, cy, 342, 5, CREAM)

    # lettering
    curved_text("NIGHT SHIFT", cx, cy, 387, -90, False, 8.6, CREAM)
    curved_text("OPERATOR", cx, cy, 387, 90, True, 8.6, GOLD)
    star4(cx - 387, cy, 30, ORANGE)
    star4(cx + 387, cy, 30, ORANGE)
    circle(cx - 387, cy, 7, CREAM)
    circle(cx + 387, cy, 7, CREAM)

    # --- inner scene --------------------------------------------------------
    clip_circle_bands(cx, cy, 338, [(600, TEALD), (9999, NAVY)])

    # retro sunburst rays behind the operator (flat alternating wedges)
    for i in range(24):
        if i % 2:
            continue
        a0 = i * 2 * math.pi / 24
        a1 = a0 + 2 * math.pi / 24
        pts = [(cx, 560)]
        for a in (a0, (a0 + a1) / 2, a1):
            pts.append((cx + 345 * math.cos(a), 560 + 345 * math.sin(a)))
        # keep wedges inside the scene disc by re-clipping with the ring band
        poly(pts, (24, 98, 112))
    # repaint everything outside the scene disc
    ring(cx, cy, 387, 96, NAVY)
    ring(cx, cy, 432, 5, CREAM)
    ring(cx, cy, 342, 5, CREAM)
    curved_text("NIGHT SHIFT", cx, cy, 387, -90, False, 8.6, CREAM)
    curved_text("OPERATOR", cx, cy, 387, 90, True, 8.6, GOLD)
    star4(cx - 387, cy, 30, ORANGE)
    star4(cx + 387, cy, 30, ORANGE)
    circle(cx - 387, cy, 7, CREAM)
    circle(cx + 387, cy, 7, CREAM)

    # stars
    for (x, y, r, c) in ((238, 452, 18, GOLD),
                         (762, 348, 16, CREAM), (782, 430, 15, GOLD),
                         (430, 222, 15, GOLD), (664, 196, 14, CREAM),
                         (252, 600, 14, CREAM), (788, 592, 18, CREAM)):
        star4(x, y, r, c)
    for (x, y) in ((410, 262), (600, 232), (300, 540), (742, 520),
                   (452, 206), (700, 356)):
        circle(x, y, 5, PALE)

    # crescent moon, upper left, behind the helmet (antenna balances right)
    moon = [(338 + 88 * math.cos(a), 330 + 88 * math.sin(a))
            for a in [math.radians(d) for d in range(60, 301, 5)]]
    moon += [(372 + 76 * math.cos(a), 330 + 76 * math.sin(a))
             for a in [math.radians(d) for d in range(300, 59, -5)]]
    poly(moon, CREAM)
    # orbit ring (back half) around the operator
    orbit_back = []
    for d in range(180, 361, 4):
        a = math.radians(d)
        x, y = 288 * math.cos(a), 92 * math.sin(a)
        ca, sa = math.cos(-0.32), math.sin(-0.32)
        orbit_back.append((cx + x * ca - y * sa, 520 + x * sa + y * ca))
    for i in range(len(orbit_back) - 1):
        line(*orbit_back[i], *orbit_back[i + 1], 13, GOLD)

    # --- the operator -------------------------------------------------------
    # shoulders / suit (clipped to the scene disc by the final repaint)
    ellipse(cx, 800, 252, 132, TEAL)
    # collar
    poly([(cx - 84, 676), (cx + 84, 676), (cx + 54, 736), (cx - 54, 736)],
         ORANGE)
    poly([(cx - 84, 676), (cx + 84, 676), (cx + 70, 706), (cx - 70, 706)],
         GOLD)

    # helmet dome
    circle(cx, 478, 196, INK)
    circle(cx, 478, 186, CREAM)
    # dome shading: teal cap band
    arc(cx, 478, 168, math.radians(196), math.radians(344), 34, TEAL)
    # face screen
    ellipse(cx, 492, 146, 128, INK)
    ellipse(cx, 492, 136, 118, NAVY)
    # glowing eyes (awake on shift) + calm mouth
    rrect(cx - 92, 462, cx - 30, 492, 15, GOLD)
    rrect(cx + 30, 462, cx + 92, 492, 15, GOLD)
    circle(cx - 61, 477, 8, CREAM)
    circle(cx + 61, 477, 8, CREAM)
    arc(cx, 516, 44, math.radians(25), math.radians(155), 11, TEALL)
    # cheek lights
    circle(cx - 104, 532, 11, ORANGE)
    circle(cx + 104, 532, 11, ORANGE)
    # forehead lamp
    circle(cx, 352, 24, INK)
    circle(cx, 352, 18, GOLD)
    star4(cx, 352, 13, CREAM)

    # headphones over the dome
    arc(cx, 478, 204, math.radians(180), math.radians(360), 26, ORANGE)
    arc(cx, 478, 204, math.radians(180), math.radians(360), 10, GOLD)
    for sx in (-1, 1):
        rrect(cx + sx * 196 - 34, 448, cx + sx * 196 + 34, 556, 30, ORANGE)
        rrect(cx + sx * 196 - 20, 470, cx + sx * 196 + 20, 534, 18, NAVY)
        circle(cx + sx * 196, 502, 13, GOLD)
    # antenna with star tip
    line(cx + 128, 330, cx + 168, 262, 13, INK)
    star4(cx + 176, 250, 27, ORANGE)
    circle(cx + 176, 250, 7, CREAM)

    # orbit ring (front half) + satellite bead
    orbit_front = []
    for d in range(0, 181, 4):
        a = math.radians(d)
        x, y = 288 * math.cos(a), 92 * math.sin(a)
        ca, sa = math.cos(-0.32), math.sin(-0.32)
        orbit_front.append((cx + x * ca - y * sa, 520 + x * sa + y * ca))
    for i in range(len(orbit_front) - 1):
        line(*orbit_front[i], *orbit_front[i + 1], 13, GOLD)
    bx, by = orbit_front[6]
    circle(bx, by, 22, ORANGE)
    circle(bx, by, 10, CREAM)

    # --- console across the bottom of the scene ----------------------------
    poly([(252, 842), (772, 842), (716, 724), (308, 724)], INK)
    poly([(266, 830), (758, 830), (708, 736), (316, 736)], NAVY)
    # screen with a moon-phase readout (bars, no tiny text)
    rrect(332, 750, 462, 806, 12, TEALD)
    for i, h in enumerate((14, 26, 38, 26, 14)):
        rect(352 + i * 24, 800 - h, 366 + i * 24, 800, TEALL)
    # dial
    circle(505, 778, 27, CREAM)
    circle(505, 778, 20, TEAL)
    line(505, 778, 519, 765, 8, GOLD)
    circle(505, 778, 6, INK)
    # clock readout 03:00 on the console, straight bitmap text
    draw_text("03:00", 624, 778, 4.4, GOLD)

    # final repaint: clip every scene element to the disc, restore the
    # lettering band and rings crisp on top
    ring(cx, cy, 387, 96, NAVY)
    ring(cx, cy, 432, 5, CREAM)
    ring(cx, cy, 342, 5, CREAM)
    curved_text("NIGHT SHIFT", cx, cy, 387, -90, False, 8.6, CREAM)
    curved_text("OPERATOR", cx, cy, 387, 90, True, 8.6, GOLD)
    star4(cx - 387, cy, 30, ORANGE)
    star4(cx + 387, cy, 30, ORANGE)
    circle(cx - 387, cy, 7, CREAM)
    circle(cx + 387, cy, 7, CREAM)


def draw_text(text, x, y, unit, colour):
    """Straight bitmap text; (x, y) is the centre."""
    w = len(text) * 7 * unit - 2 * unit
    x0 = x - w / 2
    for k, ch in enumerate(text):
        rows = FONT[ch].split('/')
        for gy, row in enumerate(rows):
            for gx, bit in enumerate(row):
                if bit == '#':
                    bx = x0 + (k * 7 + gx) * unit
                    by = y + (gy - 3) * unit
                    rect(bx - unit * 0.52, by - unit * 0.52,
                         bx + unit * 0.52, by + unit * 0.52, colour)


def downscale():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * IW * 3
        r1 = (2 * y + 1) * IW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = b''.join(b'\x00' + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))

    def chunk(tag, data):
        return (struct.pack('>I', len(data)) + tag + data +
                struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b'\x89PNG\r\n\x1a\n' +
           chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) +
           chunk(b'IDAT', zlib.compress(raw, 9)) +
           chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


def main():
    draw()
    out_dir = os.environ.get('OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, 'entry.png')
    n = write_png(path, downscale())
    print(f'wrote {path}: {W}x{H}, {n} bytes')


if __name__ == '__main__':
    main()
