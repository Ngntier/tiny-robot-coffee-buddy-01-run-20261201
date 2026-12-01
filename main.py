"""Tiny Robot Coffee Buddy — pure-stdlib PNG art.

Draws one 1024x1024 square PNG of a tiny rounded robot holding a steaming
mug of coffee, warm cozy palette, centred composition. Rendered at 2x and
box-downsampled for clean edges. Fully deterministic: no time, no random.
"""
import os
import struct
import zlib
from math import cos, pi, sin, sqrt

SS = 2
W = 1024 * SS
H = 1024 * SS
OUT = 1024

# --- palette (3-byte RGB) -------------------------------------------------
BG0 = bytes((255, 243, 219))
BG1 = bytes((236, 208, 170))
GLOW1 = bytes((253, 238, 210))
GLOW2 = bytes((255, 246, 228))
TABLE = bytes((226, 180, 130))
TABLE_TOP = bytes((238, 199, 152))
SHADOW = bytes((198, 158, 112))
OUTLINE = bytes((122, 90, 60))
HEAD = bytes((255, 248, 232))
EAR = bytes((210, 120, 70))
SAGE = bytes((158, 184, 146))
SAGE_DARK = bytes((132, 162, 122))
SAGE_OUT = bytes((96, 120, 88))
BELLY = bytes((192, 210, 178))
EYE = bytes((74, 52, 36))
WHITE = bytes((255, 255, 255))
BLUSH = bytes((247, 182, 168))
AMBER = bytes((245, 178, 70))
AMBER_L = bytes((252, 205, 120))
AMBER_XL = bytes((253, 226, 165))
MUG = bytes((206, 112, 66))
MUG_DARK = bytes((160, 84, 48))
COFFEE = bytes((88, 58, 34))
STEAM = bytes((240, 230, 212))
DOT = bytes((240, 200, 150))
BEAN = bytes((120, 84, 54))
BEAN_LINE = bytes((150, 112, 76))

buf = bytearray(W * H * 3)


def build_background():
    """Warm radial gradient, computed at 512px and expanded 4x."""
    n = 512
    cx = cy = 256.0
    maxd2 = 2.0 * 255.0 * 255.0
    for y in range(n):
        dy = y - cy
        row = bytearray()
        for x in range(n):
            dx = x - cx
            t = (dx * dx + dy * dy) / maxd2
            if t > 1.0:
                t = 1.0
            r = int(BG0[0] + (BG1[0] - BG0[0]) * t)
            g = int(BG0[1] + (BG1[1] - BG0[1]) * t)
            b = int(BG0[2] + (BG1[2] - BG0[2]) * t)
            row += bytes((r, g, b)) * 4
        for k in range(4):
            yy = y * 4 + k
            buf[yy * W * 3:(yy + 1) * W * 3] = row


def hline(x0, x1, y, col):
    """Fill one horizontal run in supersampled coords (clamped)."""
    if y < 0 or y >= H:
        return
    if x0 < 0:
        x0 = 0
    if x1 >= W:
        x1 = W - 1
    i = (y * W + x0) * 3
    buf[i:(y * W + x1 + 1) * 3] = col * (x1 - x0 + 1)


def circle(cx, cy, r, col):
    """Filled circle; coords in 1024 space, radius in 1024 space."""
    cx *= SS
    cy *= SS
    r *= SS
    r2 = r * r
    for dy in range(-r, r + 1):
        dx = int(sqrt(r2 - dy * dy))
        hline(cx - dx, cx + dx, cy + dy, col)


def ellipse(cx, cy, rx, ry, col):
    """Filled ellipse; coords in 1024 space."""
    cx *= SS
    cy *= SS
    rx *= SS
    ry *= SS
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        dx = int(rx * sqrt(t)) if t > 0.0 else 0
        hline(cx - dx, cx + dx, cy + dy, col)


def rrect(x0, y0, x1, y1, r, col):
    """Filled rounded rect; coords in 1024 space."""
    x0 *= SS
    y0 *= SS
    x1 *= SS
    y1 *= SS
    r *= SS
    for y in range(y0, y1 + 1):
        if r > 0 and y < y0 + r:
            dy = (y0 + r) - y
            dx = int(sqrt(r * r - dy * dy))
            hline(x0 + r - dx, x1 - r + dx, y, col)
        elif r > 0 and y > y1 - r:
            dy = y - (y1 - r)
            dx = int(sqrt(r * r - dy * dy))
            hline(x0 + r - dx, x1 - r + dx, y, col)
        else:
            hline(x0, x1, y, col)


def disc_line(x0, y0, x1, y1, w, col):
    """Thick line as overlapping discs; coords in 1024 space."""
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) / 2) + 1
    for i in range(steps + 1):
        t = i / steps
        x = int(x0 + (x1 - x0) * t)
        y = int(y0 + (y1 - y0) * t)
        circle(x, y, w // 2, col)


def arc(cx, cy, r, a0, a1, w, col):
    """Thick circular arc; angles in radians, y grows down."""
    n = int((a1 - a0) * r / 2) + 1
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        circle(int(cx + r * cos(a)), int(cy + r * sin(a)), w // 2, col)


def steam(x0, y0, cx, cy, x1, y1, w, col):
    """One curling wisp of steam along a quadratic bezier, tapering upward."""
    n = 40
    for i in range(n + 1):
        t = i / n
        mt = 1.0 - t
        x = int(mt * mt * x0 + 2 * mt * t * cx + t * t * x1)
        y = int(mt * mt * y0 + 2 * mt * t * cy + t * t * y1)
        circle(x, y, int(w * (1.0 - 0.55 * t) / 2), col)


def draw():
    build_background()
    # soft warm halo behind the robot
    circle(512, 490, 400, GLOW1)
    circle(512, 490, 320, GLOW2)
    # quiet background dots
    circle(150, 170, 16, DOT)
    circle(880, 140, 12, DOT)
    circle(905, 300, 9, DOT)
    circle(120, 320, 10, DOT)
    # wooden table
    rrect(-40, 830, 1064, 1064, 36, TABLE)
    rrect(-40, 830, 1064, 840, 5, TABLE_TOP)
    ellipse(512, 856, 205, 24, SHADOW)
    # coffee beans resting on the table
    ellipse(310, 905, 26, 17, BEAN)
    steam(296, 900, 310, 908, 324, 900, 4, BEAN_LINE)
    ellipse(720, 910, 26, 17, BEAN)
    steam(706, 905, 720, 913, 734, 905, 4, BEAN_LINE)
    # antenna (stem behind the head, glowing tip above it)
    circle(512, 156, 58, AMBER_XL)
    circle(512, 156, 42, AMBER_L)
    disc_line(512, 252, 512, 172, 14, OUTLINE)
    circle(512, 156, 28, AMBER)
    # ears peeking out at the sides of the head
    circle(330, 470, 34, EAR)
    circle(694, 470, 34, EAR)
    # big rounded head with a warm outline
    rrect(324, 244, 700, 606, 116, OUTLINE)
    rrect(330, 250, 694, 600, 110, HEAD)
    # big bright eyes with sparkles
    circle(448, 440, 46, EYE)
    circle(576, 440, 46, EYE)
    circle(434, 424, 16, WHITE)
    circle(562, 424, 16, WHITE)
    circle(460, 452, 7, WHITE)
    circle(588, 452, 7, WHITE)
    # happy smile and soft blush
    arc(512, 470, 70, 0.44, pi - 0.44, 12, OUTLINE)
    circle(392, 530, 30, BLUSH)
    circle(632, 530, 30, BLUSH)
    # small sage body tucked under the head
    rrect(402, 574, 622, 806, 66, SAGE_OUT)
    rrect(408, 580, 616, 800, 60, SAGE)
    rrect(448, 636, 576, 786, 36, BELLY)
    circle(512, 642, 20, AMBER_L)
    circle(512, 642, 13, AMBER)
    # little feet
    rrect(420, 792, 486, 832, 16, OUTLINE)
    rrect(538, 792, 604, 832, 16, OUTLINE)
    # arms reaching forward to the mug
    disc_line(420, 652, 452, 740, 34, SAGE_DARK)
    disc_line(604, 652, 572, 740, 34, SAGE_DARK)
    # steam curling up from the mug, in front of the head
    steam(492, 682, 462, 625, 496, 560, 13, STEAM)
    steam(534, 682, 566, 620, 538, 556, 13, STEAM)
    # terracotta mug with coffee and a handle
    rrect(442, 686, 582, 810, 28, MUG_DARK)
    rrect(446, 690, 578, 806, 24, MUG)
    ellipse(512, 698, 54, 13, COFFEE)
    circle(600, 748, 28, MUG)
    circle(600, 748, 15, SAGE)
    # both hands wrapped around the mug
    circle(452, 748, 24, HEAD)
    circle(572, 748, 24, HEAD)


def downsample():
    """Average each 2x2 supersampled block into one 1024px pixel."""
    out = bytearray(OUT * OUT * 3)
    for y in range(OUT):
        r0 = (2 * y) * W * 3
        r1 = r0 + W * 3
        for x in range(OUT):
            i0 = r0 + x * 6
            j0 = r1 + x * 6
            o = (y * OUT + x) * 3
            out[o] = (buf[i0] + buf[i0 + 3] + buf[j0] + buf[j0 + 3]) // 4
            out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[j0 + 1] + buf[j0 + 4]) // 4
            out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[j0 + 2] + buf[j0 + 5]) // 4
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = OUT * 3
    for y in range(OUT):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]
    data = zlib.compress(bytes(raw), 9)

    def chunk(tag, payload):
        head = struct.pack(">I", len(payload)) + tag + payload
        return head + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", data)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


draw()
pixels = downsample()
out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
os.makedirs(out_dir, exist_ok=True)
write_png(os.path.join(out_dir, "entry.png"), pixels)
