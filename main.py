#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy — sunrise windowsill art jam entry.

Draws one 1024x1024 PNG (pure stdlib, no Pillow): a tiny rounded robot
sitting cross-legged on a cafe windowsill at sunrise, both hands wrapped
around a big steaming mug of coffee, offering it forward. Deterministic:
fixed geometry, no randomness, no timestamps — two runs are byte-identical.
"""
import math
import os
import struct
import zlib

SS = 2                      # supersampling factor
W = 1024 * SS
H = 1024 * SS
canvas = bytearray(W * H * 3)


def S(v):
    return int(round(v * SS))


# ---------- palette ----------
CREAM = (255, 244, 220)
WALL_TOP = (247, 227, 197)
WALL_BOT = (241, 206, 166)
SAGE = (139, 156, 122)
SAGE_DARK = (108, 128, 94)
TERRA = (201, 111, 74)
TERRA_DARK = (172, 88, 56)
BROWN = (107, 66, 38)
DARK = (74, 50, 38)
OUTLINE = (176, 124, 88)
ROBOT = (255, 246, 232)
ROBOT_SHADE = (240, 222, 196)
SUN = (255, 214, 130)
SUN_HALO = (255, 205, 120)
SKY_TOP = (252, 219, 170)
SKY_BOT = (245, 191, 128)
COFFEE = (107, 66, 38)
BLUSH = (242, 165, 148)
WOOD = (169, 116, 63)
WOOD_LIGHT = (196, 141, 82)
WOOD_DARK = (138, 90, 46)
WHITE = (255, 255, 255)


# ---------- low-level drawing (logical 1024-space coords) ----------
def fill_rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = S(x0), S(y0), S(x1), S(y1)
    x0 = max(0, x0); y0 = max(0, y0)
    x1 = min(W, x1); y1 = min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(c) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        canvas[i:i + len(row)] = row


def vgrad(x0, y0, x1, y1, c0, c1):
    """Vertical gradient over a rectangle, logical coords."""
    xa, ya, xb, yb = S(x0), S(y0), S(x1), S(y1)
    xa = max(0, xa); ya = max(0, ya)
    xb = min(W, xb); yb = min(H, yb)
    span = max(1, yb - ya - 1)
    for y in range(ya, yb):
        t = (y - ya) / span
        c = (int(c0[0] + (c1[0] - c0[0]) * t),
             int(c0[1] + (c1[1] - c0[1]) * t),
             int(c0[2] + (c1[2] - c0[2]) * t))
        row = bytes(c) * (xb - xa)
        i = (y * W + xa) * 3
        canvas[i:i + len(row)] = row


def circle(cx, cy, r, c, alpha=1.0):
    cx, cy, r = S(cx), S(cy), S(r)
    if r <= 0:
        return
    x0 = max(0, cx - r); x1 = min(W - 1, cx + r)
    y0 = max(0, cy - r); y1 = min(H - 1, cy + r)
    r2 = r * r
    for y in range(y0, y1 + 1):
        dy = y - cy
        rem = r2 - dy * dy
        if rem < 0:
            continue
        dx = math.isqrt(rem)
        xa = max(0, cx - dx); xb = min(W - 1, cx + dx)
        i0 = (y * W + xa) * 3
        n = (xb - xa + 1) * 3
        if alpha >= 1.0:
            canvas[i0:i0 + n] = bytes(c) * (xb - xa + 1)
        else:
            ia = 1.0 - alpha
            for x in range(xa, xb + 1):
                i = (y * W + x) * 3
                canvas[i] = int(canvas[i] * ia + c[0] * alpha)
                canvas[i + 1] = int(canvas[i + 1] * ia + c[1] * alpha)
                canvas[i + 2] = int(canvas[i + 2] * ia + c[2] * alpha)


def ellipse(cx, cy, rx, ry, c, alpha=1.0):
    cx, cy, rx, ry = S(cx), S(cy), S(rx), S(ry)
    if rx <= 0 or ry <= 0:
        return
    x0 = max(0, cx - rx); x1 = min(W - 1, cx + rx)
    y0 = max(0, cy - ry); y1 = min(H - 1, cy + ry)
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        rem = 1.0 - dy * dy
        if rem < 0:
            continue
        dx = int(rx * math.sqrt(rem))
        xa = max(0, cx - dx); xb = min(W - 1, cx + dx)
        i0 = (y * W + xa) * 3
        n = (xb - xa + 1) * 3
        if alpha >= 1.0:
            canvas[i0:i0 + n] = bytes(c) * (xb - xa + 1)
        else:
            ia = 1.0 - alpha
            for x in range(xa, xb + 1):
                i = (y * W + x) * 3
                canvas[i] = int(canvas[i] * ia + c[0] * alpha)
                canvas[i + 1] = int(canvas[i + 1] * ia + c[1] * alpha)
                canvas[i + 2] = int(canvas[i + 2] * ia + c[2] * alpha)


def rrect(x0, y0, x1, y1, r, c):
    fill_rect(x0 + r, y0, x1 - r, y1, c)
    fill_rect(x0, y0 + r, x1, y1 - r, c)
    circle(x0 + r, y0 + r, r, c)
    circle(x1 - r, y0 + r, r, c)
    circle(x0 + r, y1 - r, r, c)
    circle(x1 - r, y1 - r, r, c)


def poly(pts, c):
    pts = [(S(x), S(y)) for x, y in pts]
    ys = [p[1] for p in pts]
    y0 = max(0, min(ys)); y1 = min(H - 1, max(ys))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x0, y0p = pts[i]
            x1, y1p = pts[(i + 1) % n]
            if (y0p <= y < y1p) or (y1p <= y < y0p):
                t = (y - y0p) / (y1p - y0p)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            xa = max(0, int(math.ceil(xs[k])))
            xb = min(W - 1, int(math.floor(xs[k + 1])))
            if xb >= xa:
                i = (y * W + xa) * 3
                canvas[i:(y * W + xb + 1) * 3] = bytes(c) * (xb - xa + 1)


def line(x0, y0, x1, y1, w, c):
    x0, y0, x1, y1, w = S(x0), S(y0), S(x1), S(y1), S(w)
    half = w / 2.0
    bx0 = max(0, int(min(x0, x1) - half - 1)); bx1 = min(W - 1, int(max(x0, x1) + half + 1))
    by0 = max(0, int(min(y0, y1) - half - 1)); by1 = min(H - 1, int(max(y0, y1) + half + 1))
    dx = x1 - x0; dy = y1 - y0
    seg2 = dx * dx + dy * dy or 1
    for y in range(by0, by1 + 1):
        for x in range(bx0, bx1 + 1):
            t = ((x - x0) * dx + (y - y0) * dy) / seg2
            t = 0.0 if t < 0 else (1.0 if t > 1 else t)
            px = x0 + t * dx; py = y0 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= half * half:
                i = (y * W + x) * 3
                canvas[i] = c[0]; canvas[i + 1] = c[1]; canvas[i + 2] = c[2]


def arc(cx, cy, r, a0, a1, w, c):
    steps = max(8, int(abs(a1 - a0) / 4))
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        circle(cx + r * math.cos(a), cy + r * math.sin(a), w / 2.0, c)


# ---------- scene ----------
def draw_scene():
    # warm wall
    vgrad(0, 0, 1024, 1024, WALL_TOP, WALL_BOT)

    # --- window frame + sky ---
    rrect(70, 60, 954, 860, 26, SAGE)
    vgrad(100, 90, 924, 830, SKY_TOP, SKY_BOT)
    # window crossbar shadow (thin, low contrast)
    fill_rect(100, 415, 924, 427, (232, 176, 116))
    fill_rect(500, 90, 512, 830, (232, 176, 116))

    # sun + halo, upper right of the window
    circle(700, 290, 150, SUN_HALO, alpha=0.20)
    circle(700, 290, 112, SUN_HALO, alpha=0.28)
    circle(700, 290, 80, SUN)

    # soft clouds
    ellipse(255, 200, 92, 26, CREAM, alpha=0.85)
    circle(215, 188, 30, CREAM, alpha=0.85)
    circle(285, 186, 34, CREAM, alpha=0.85)
    ellipse(835, 160, 62, 18, CREAM, alpha=0.7)

    # distant rooftops along the bottom of the window
    poly([(100, 820), (100, 760), (190, 710), (280, 760), (280, 820)], TERRA_DARK)
    poly([(250, 820), (250, 770), (330, 725), (410, 770), (410, 820)], (196, 122, 82))
    poly([(620, 820), (620, 765), (700, 720), (780, 765), (780, 820)], SAGE_DARK)
    poly([(760, 820), (760, 775), (840, 730), (924, 775), (924, 820)], (176, 120, 84))
    fill_rect(150, 735, 168, 760, (90, 58, 40))
    fill_rect(350, 750, 368, 775, (90, 58, 40))

    # --- windowsill ---
    fill_rect(60, 830, 964, 842, WOOD_LIGHT)
    fill_rect(60, 842, 964, 880, WOOD)
    fill_rect(60, 872, 964, 880, WOOD_DARK)

    # soft shadow under the robot on the sill
    ellipse(470, 872, 195, 20, (150, 105, 66), alpha=0.35)

    # --- potted plant, right side of the sill ---
    ellipse(845, 718, 14, 52, SAGE_DARK)
    ellipse(818, 726, 12, 44, SAGE)
    ellipse(872, 726, 12, 44, SAGE)
    circle(845, 684, 16, SAGE)
    poly([(812, 768), (878, 768), (868, 830), (822, 830)], TERRA)
    fill_rect(806, 760, 884, 776, TERRA_DARK)

    # --- coffee beans resting on the sill ---
    ellipse(300, 858, 20, 13, BROWN)
    line(292, 850, 308, 866, 3, (60, 36, 20))
    ellipse(655, 862, 17, 11, BROWN)
    line(648, 855, 662, 869, 3, (60, 36, 20))

    # --- robot: antenna + glow ---
    line(470, 345, 470, 275, 9, OUTLINE)
    circle(470, 258, 40, SUN_HALO, alpha=0.30)
    circle(470, 258, 27, (255, 184, 77))
    circle(470, 258, 15, (255, 222, 150))

    # ears (little side bolts)
    circle(298, 502, 20, TERRA)
    circle(642, 502, 20, TERRA)
    circle(298, 502, 10, TERRA_DARK)
    circle(642, 502, 10, TERRA_DARK)

    # head: warm outline ring, then face
    circle(470, 502, 172, OUTLINE)
    circle(470, 502, 165, ROBOT)
    # soft warm shade on the right cheek of the head
    ellipse(578, 540, 60, 95, ROBOT_SHADE, alpha=0.32)

    # eyes: big, dark, glossy
    ellipse(400, 490, 27, 35, DARK)
    ellipse(540, 490, 27, 35, DARK)
    circle(409, 477, 10, WHITE)
    circle(549, 477, 10, WHITE)
    circle(392, 502, 4, WHITE)
    circle(532, 502, 4, WHITE)
    # happy closed-lid arcs above the eyes
    arc(400, 490, 42, 200, 340, 7, DARK)
    arc(540, 490, 42, 200, 340, 7, DARK)

    # smile + blush
    arc(470, 532, 36, 15, 165, 8, DARK)
    ellipse(343, 558, 27, 15, BLUSH, alpha=0.9)
    ellipse(597, 558, 27, 15, BLUSH, alpha=0.9)

    # body
    rrect(392, 652, 548, 776, 42, OUTLINE)
    rrect(398, 658, 542, 770, 38, ROBOT)
    circle(470, 710, 15, TERRA)
    circle(470, 710, 7, TERRA_DARK)

    # crossed legs / feet peeking out at the sides
    ellipse(362, 828, 48, 25, OUTLINE)
    ellipse(362, 828, 42, 20, ROBOT)
    ellipse(578, 828, 48, 25, OUTLINE)
    ellipse(578, 828, 42, 20, ROBOT)

    # arms reaching down to the mug (outline under, cream over)
    line(404, 682, 414, 758, 42, OUTLINE)
    line(536, 682, 526, 758, 42, OUTLINE)
    line(404, 682, 414, 758, 32, ROBOT)
    line(536, 682, 526, 758, 32, ROBOT)

    # --- the big mug, held forward on the lap ---
    rrect(392, 726, 548, 874, 30, OUTLINE)
    rrect(398, 732, 542, 868, 26, TERRA)
    ellipse(470, 738, 64, 17, (128, 78, 46))
    ellipse(470, 738, 54, 13, COFFEE)
    fill_rect(398, 792, 542, 818, CREAM)
    fill_rect(398, 792, 542, 800, (255, 250, 228))
    # handle, right side, clear of the foot
    arc(546, 775, 28, -65, 65, 16, TERRA)
    arc(546, 775, 28, -65, 65, 7, TERRA_DARK)

    # hands wrapped around the mug sides
    circle(404, 786, 26, OUTLINE)
    circle(404, 786, 21, ROBOT)
    circle(536, 786, 26, OUTLINE)
    circle(536, 786, 21, ROBOT)

    # steam: two lazy curls rising from the coffee
    for k, cx0 in enumerate((440, 500)):
        phase = 0.0 if k == 0 else 1.7
        for j in range(46):
            t = j / 45.0
            y = 722 - t * 118
            x = cx0 + 13 * math.sin(t * 5.6 + phase)
            circle(x, y, 8.0 - 2.5 * t, WHITE, alpha=0.50 * (1.0 - t * 0.55))


# ---------- PNG output ----------
def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        for x in range(1024):
            r = g = b = 0
            for dy in (0, 1):
                base = ((2 * y + dy) * W + 2 * x) * 3
                for dx in (0, 1):
                    i = base + dx * 3
                    r += canvas[i]; g += canvas[i + 1]; b += canvas[i + 2]
            o = (y * 1024 + x) * 3
            out[o] = r // 4; out[o + 1] = g // 4; out[o + 2] = b // 4
    return bytes(out)


def write_png(path, rgb, w, h):
    raw = bytearray()
    rowlen = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * rowlen:(y + 1) * rowlen]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", comp) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    draw_scene()
    rgb = downsample()
    write_png(os.path.join(outdir, "entry.png"), rgb, 1024, 1024)


if __name__ == "__main__":
    main()
