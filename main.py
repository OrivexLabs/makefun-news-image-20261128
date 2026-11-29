#!/usr/bin/env python3
"""news-image-20261128: draw a front page summing up the world news of
Saturday 28 November 2026 as a 1024x640 PNG.

Pure Python 3.13 standard library only. Hand-written 5x7 bitmap font,
own zlib/struct PNG encoder, deterministic output (no timestamps,
no randomness, fixed palette). Writes $MAKEFUN_OUTPUT_DIR/entry.png
(default /output) and chmods it 0644. The repository is mounted
read-only when graded, so nothing is written anywhere else.
"""

import hashlib
import math
import os
import struct
import zlib

W, H = 1024, 640

PAPER = (246, 241, 231)
CARD = (255, 253, 247)
INK = (26, 26, 26)
DECK = (64, 60, 54)
NAVY = (18, 40, 75)
NAVY_LT = (38, 66, 110)
RED = (179, 38, 30)
GOLD = (201, 162, 39)
LINE = (198, 190, 172)
TINT = (233, 228, 213)
WHITE = (255, 255, 255)

# ---------------------------------------------------------------- font
# Each glyph: 7 rows, 5 bits per row (bit 4 = leftmost column).
FONT = {
    'A': (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    'B': (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    'C': (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    'D': (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    'E': (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    'F': (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    'G': (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    'H': (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    'I': (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    'J': (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    'K': (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    'L': (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    'M': (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    'N': (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    'O': (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    'P': (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    'Q': (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    'R': (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    'S': (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    'T': (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    'U': (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    'V': (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    'W': (0x11, 0x11, 0x11, 0x15, 0x15, 0x15, 0x0A),
    'X': (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    'Y': (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    'Z': (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    'a': (0x00, 0x00, 0x0E, 0x01, 0x0F, 0x11, 0x0F),
    'b': (0x10, 0x10, 0x1E, 0x11, 0x11, 0x11, 0x1E),
    'c': (0x00, 0x00, 0x0E, 0x11, 0x10, 0x11, 0x0E),
    'd': (0x01, 0x01, 0x0F, 0x11, 0x11, 0x11, 0x0F),
    'e': (0x00, 0x00, 0x0E, 0x11, 0x1F, 0x10, 0x0E),
    'f': (0x06, 0x08, 0x08, 0x1E, 0x08, 0x08, 0x08),
    'g': (0x00, 0x0F, 0x11, 0x11, 0x0F, 0x01, 0x0E),
    'h': (0x10, 0x10, 0x1E, 0x11, 0x11, 0x11, 0x11),
    'i': (0x04, 0x00, 0x0C, 0x04, 0x04, 0x04, 0x0E),
    'j': (0x02, 0x00, 0x06, 0x02, 0x02, 0x12, 0x0C),
    'k': (0x10, 0x10, 0x12, 0x14, 0x18, 0x14, 0x12),
    'l': (0x0C, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    'm': (0x00, 0x00, 0x1A, 0x15, 0x15, 0x15, 0x15),
    'n': (0x00, 0x00, 0x1E, 0x11, 0x11, 0x11, 0x11),
    'o': (0x00, 0x00, 0x0E, 0x11, 0x11, 0x11, 0x0E),
    'p': (0x00, 0x00, 0x1E, 0x11, 0x11, 0x1E, 0x10),
    'q': (0x00, 0x00, 0x0F, 0x11, 0x11, 0x0F, 0x01),
    'r': (0x00, 0x00, 0x16, 0x19, 0x10, 0x10, 0x10),
    's': (0x00, 0x00, 0x0F, 0x10, 0x0E, 0x01, 0x1E),
    't': (0x08, 0x08, 0x1E, 0x08, 0x08, 0x08, 0x06),
    'u': (0x00, 0x00, 0x11, 0x11, 0x11, 0x13, 0x0D),
    'v': (0x00, 0x00, 0x11, 0x11, 0x11, 0x0A, 0x04),
    'w': (0x00, 0x00, 0x11, 0x15, 0x15, 0x15, 0x0A),
    'x': (0x00, 0x00, 0x11, 0x0A, 0x04, 0x0A, 0x11),
    'y': (0x00, 0x00, 0x11, 0x11, 0x0F, 0x01, 0x0E),
    'z': (0x00, 0x00, 0x1F, 0x02, 0x04, 0x08, 0x1F),
    '0': (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    '1': (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    '2': (0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    '3': (0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E),
    '4': (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    '5': (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    '6': (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    '7': (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    '8': (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    '9': (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    ' ': (0, 0, 0, 0, 0, 0, 0),
    '.': (0, 0, 0, 0, 0, 0x0C, 0x0C),
    ',': (0, 0, 0, 0, 0x0C, 0x04, 0x08),
    ':': (0, 0x0C, 0x0C, 0, 0x0C, 0x0C, 0),
    ';': (0, 0x0C, 0x0C, 0, 0x0C, 0x04, 0x08),
    '!': (0x04, 0x04, 0x04, 0x04, 0x04, 0, 0x04),
    '?': (0x0E, 0x11, 0x01, 0x02, 0x04, 0, 0x04),
    '-': (0, 0, 0, 0x1F, 0, 0, 0),
    '/': (0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10),
    '(': (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ')': (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    "'": (0x04, 0x04, 0x08, 0, 0, 0, 0),
    '&': (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    '%': (0x19, 0x19, 0x02, 0x04, 0x08, 0x13, 0x13),
    '$': (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    '+': (0, 0x04, 0x04, 0x1F, 0x04, 0x04, 0),
    '=': (0, 0, 0x1F, 0, 0x1F, 0, 0),
    '"': (0x0A, 0x0A, 0x0A, 0, 0, 0, 0),
    '\u00b7': (0, 0, 0x0C, 0x0C, 0, 0, 0),   # middle dot
    '\u20ac': (0x0E, 0x11, 0x10, 0x1E, 0x10, 0x11, 0x0E),  # euro
    '\u2014': (0, 0, 0, 0x1F, 0, 0, 0),      # em dash
    '\u2013': (0, 0, 0, 0x1F, 0, 0, 0),      # en dash
    '\u2019': (0x04, 0x04, 0x08, 0, 0, 0, 0),  # right quote
    '\u2022': (0, 0, 0x0E, 0x1F, 0x1F, 0x0E, 0),  # bullet
}
FONT['\u201c'] = FONT['"']


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(px, x, y, s, scale, color):
    """Draw string s with top-left at (x, y); scale 1 = 5x7 px glyphs."""
    cx = x
    for ch in s:
        g = FONT.get(ch, FONT[' '])
        for row in range(7):
            bits = g[row]
            for col in range(5):
                if bits & (1 << (4 - col)):
                    for dy in range(scale):
                        for dx in range(scale):
                            set_px(px, cx + col * scale + dx,
                                   y + row * scale + dy, color)
        cx += 6 * scale


def wrap(s, width_px, scale):
    """Greedy word wrap; returns list of lines fitting width_px."""
    max_chars = max(1, (width_px + scale) // (6 * scale))
    lines = []
    for para in s.split('\n'):
        words = para.split(' ')
        cur = ''
        for w in words:
            trial = w if not cur else cur + ' ' + w
            if len(trial) <= max_chars:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                # long word: hard-split it
                while len(w) > max_chars:
                    lines.append(w[:max_chars])
                    w = w[max_chars:]
                cur = w
        if cur:
            lines.append(cur)
    return lines


def draw_block(px, x, y, s, width_px, scale, color, max_lines=None):
    lines = wrap(s, width_px, scale)
    if max_lines is not None:
        lines = lines[:max_lines]
    for i, ln in enumerate(lines):
        draw_text(px, x, y + i * (7 * scale + 2 * scale), ln, scale, color)
    return y + len(lines) * (7 * scale + 2 * scale)


# ---------------------------------------------------------------- canvas
def new_canvas():
    return bytearray(PAPER * W * H)


def set_px(px, x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i], px[i + 1], px[i + 2] = color


def fill_rect(px, x, y, w, h, color):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    for yy in range(y0, y1):
        base = (yy * W + x0) * 3
        for xx in range(x0, x1):
            i = base + (xx - x0) * 3
            px[i], px[i + 1], px[i + 2] = color


def rect_outline(px, x, y, w, h, color, t=1):
    fill_rect(px, x, y, w, t, color)
    fill_rect(px, x, y + h - t, w, t, color)
    fill_rect(px, x, y, t, h, color)
    fill_rect(px, x + w - t, y, t, h, color)


def hline(px, x0, x1, y, color, t=1):
    fill_rect(px, x0, y, x1 - x0, t, color)


def vline(px, x, y0, y1, color, t=1):
    fill_rect(px, x, y0, t, y1 - y0, color)


def line(px, x0, y0, x1, y1, color, t=1):
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    x, y = x0, y0
    while True:
        fill_rect(px, x, y, t, t, color)
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x += sx
        if e2 < dx:
            err += dx
            y += sy


def disc(px, cx, cy, r, color):
    for dy in range(-r, r + 1):
        dx = int((r * r - dy * dy) ** 0.5)
        fill_rect(px, cx - dx, cy + dy, 2 * dx + 1, 1, color)


def ring(px, cx, cy, r, color, t=2):
    for dy in range(-r, r + 1):
        dx = int((r * r - dy * dy) ** 0.5)
        fill_rect(px, cx - dx, cy + dy, t, 1, color)
        fill_rect(px, cx + dx - t + 1, cy + dy, t, 1, color)


def triangle(px, pts, color):
    (x0, y0), (x1, y1), (x2, y2) = pts
    for yy in range(min(y0, y1, y2), max(y0, y1, y2) + 1):
        xs = []
        for (ax, ay), (bx, by) in (((x0, y0), (x1, y1)),
                                   ((x1, y1), (x2, y2)),
                                   ((x2, y2), (x0, y0))):
            if ay == by:
                continue
            if min(ay, by) <= yy <= max(ay, by):
                xs.append(ax + (bx - ax) * (yy - ay) / (by - ay))
        if len(xs) >= 2:
            fill_rect(px, int(min(xs)), yy, int(max(xs)) - int(min(xs)) + 1, 1,
                      color)


# ---------------------------------------------------------------- icons
def icon_ballot(px, x, y, s):
    # ballot box with a paper slip and a check mark
    u = s
    fill_rect(px, x + 2 * u, y + 8 * u, 12 * u, 8 * u, NAVY)
    fill_rect(px, x + 3 * u, y + 9 * u, 10 * u, 6 * u, CARD)
    hline(px, x + 6 * u, x + 10 * u, y + 10 * u, NAVY, u)
    # paper slip going in
    fill_rect(px, x + 5 * u, y + 2 * u, 6 * u, 6 * u, WHITE)
    rect_outline(px, x + 5 * u, y + 2 * u, 6 * u, 6 * u, NAVY, u)
    line(px, x + 6 * u, y + 6 * u, x + 8 * u, y + 8 * u, RED, u)
    line(px, x + 8 * u, y + 8 * u, x + 11 * u, y + 3 * u, RED, u)


def icon_missile(px, x, y, s):
    u = s
    line(px, x + 3 * u, y + 13 * u, x + 13 * u, y + 3 * u, NAVY, 3 * u)
    triangle(px, [(x + 12 * u, y + 2 * u), (x + 15 * u, y + 5 * u),
                  (x + 11 * u, y + 6 * u)], RED)
    line(px, x + 3 * u, y + 13 * u, x + 1 * u, y + 15 * u, GOLD, 2 * u)
    line(px, x + 5 * u, y + 11 * u, x + 2 * u, y + 15 * u, GOLD, 2 * u)
    disc(px, x + 8 * u, y + 8 * u, 2 * u, WHITE)
    ring(px, x + 8 * u, y + 8 * u, 4 * u, NAVY, u)


def icon_parliament(px, x, y, s):
    u = s
    triangle(px, [(x + 2 * u, y + 6 * u), (x + 8 * u, y + 1 * u),
                  (x + 14 * u, y + 6 * u)], NAVY)
    disc(px, x + 8 * u, y + 4 * u, 1 * u, GOLD)
    for cx in (3, 6, 9, 12):
        fill_rect(px, x + cx * u, y + 7 * u, 2 * u, 6 * u, NAVY)
    fill_rect(px, x + 2 * u, y + 13 * u, 12 * u, 2 * u, NAVY)
    fill_rect(px, x + 1 * u, y + 15 * u, 14 * u, 1 * u, RED)


def icon_drone(px, x, y, s):
    u = s
    fill_rect(px, x + 6 * u, y + 7 * u, 4 * u, 3 * u, NAVY)
    for cx, cy in ((2, 2), (14, 2), (2, 13), (14, 13)):
        line(px, x + 8 * u, y + 8 * u, x + cx * u, y + cy * u, NAVY, u)
        disc(px, x + cx * u, y + cy * u, 2 * u, RED)
        hline(px, x + (cx - 3) * u, x + (cx + 3) * u, y + cy * u, NAVY, u)
    disc(px, x + 8 * u, y + 8 * u, 1 * u, GOLD)


def icon_blast(px, x, y, s):
    u = s
    cx, cy = x + 8 * u, y + 8 * u
    for k in range(8):
        ang = k * math.pi / 4
        dx = int(round(7 * u * math.cos(ang)))
        dy = int(round(7 * u * math.sin(ang)))
        line(px, cx, cy, cx + dx, cy + dy, RED, u)
    disc(px, cx, cy, 4 * u, GOLD)
    disc(px, cx, cy, 2 * u, RED)


def icon_cross(px, x, y, s):
    u = s
    disc(px, x + 8 * u, y + 8 * u, 7 * u, RED)
    fill_rect(px, x + 7 * u, y + 3 * u, 2 * u, 10 * u, WHITE)
    fill_rect(px, x + 3 * u, y + 7 * u, 10 * u, 2 * u, WHITE)


def icon_budget(px, x, y, s):
    u = s
    for i, h in enumerate((4, 7, 10)):
        fill_rect(px, x + (2 + i * 4) * u, y + (14 - h) * u, 3 * u, h * u,
                  NAVY if i < 2 else RED)
    draw_text(px, x + 2 * u, y + 1 * u, '\u20ac', 1, GOLD)


def icon_gavel(px, x, y, s):
    u = s
    line(px, x + 3 * u, y + 13 * u, x + 12 * u, y + 4 * u, NAVY, 2 * u)
    fill_rect(px, x + 9 * u, y + 1 * u, 6 * u, 3 * u, RED)
    fill_rect(px, x + 11 * u, y + 4 * u, 2 * u, 2 * u, RED)
    fill_rect(px, x + 2 * u, y + 14 * u, 8 * u, 1 * u, GOLD)


def icon_storm(px, x, y, s):
    u = s
    disc(px, x + 5 * u, y + 6 * u, 3 * u, NAVY)
    disc(px, x + 10 * u, y + 5 * u, 4 * u, NAVY)
    disc(px, x + 12 * u, y + 8 * u, 3 * u, NAVY)
    fill_rect(px, x + 3 * u, y + 6 * u, 11 * u, 3 * u, NAVY)
    line(px, x + 9 * u, y + 10 * u, x + 6 * u, y + 15 * u, GOLD, 2 * u)
    line(px, x + 6 * u, y + 15 * u, x + 9 * u, y + 15 * u, GOLD, 2 * u)
    line(px, x + 9 * u, y + 15 * u, x + 7 * u, y + 18 * u, GOLD, 2 * u)


def icon_bag(px, x, y, s):
    u = s
    fill_rect(px, x + 3 * u, y + 5 * u, 10 * u, 11 * u, RED)
    fill_rect(px, x + 5 * u, y + 2 * u, 6 * u, 3 * u, NAVY)
    fill_rect(px, x + 6 * u, y + 3 * u, 4 * u, 2 * u, TINT)
    draw_text(px, x + 6 * u, y + 8 * u, '$', 1, WHITE)


# ---------------------------------------------------------------- layout
def card(px, x, y, w, h):
    fill_rect(px, x, y, w, h, CARD)
    rect_outline(px, x, y, w, h, LINE, 1)


def kicker(px, x, y, s):
    draw_text(px, x, y, s, 2, RED)


def headline(px, x, y, s, width_px, scale=2, color=INK):
    return draw_block(px, x, y, s, width_px, scale, color)


def deck(px, x, y, s, width_px, max_lines=None):
    return draw_block(px, x, y, s, width_px, 2, DECK, max_lines)


def draw_page():
    px = new_canvas()

    # ---- masthead
    fill_rect(px, 0, 0, W, 84, NAVY)
    fill_rect(px, 0, 84, W, 3, GOLD)
    title = 'THE WORLD IN ONE DAY'
    draw_text(px, (W - text_width(title, 4)) // 2, 10, title, 4, WHITE)
    date = 'SATURDAY, 28 NOVEMBER 2026'
    draw_text(px, (W - text_width(date, 2)) // 2, 52, date, 2, GOLD)
    draw_text(px, 16, 34, 'ONE DAY', 1, (180, 195, 220))
    draw_text(px, W - 16 - text_width('ONE IMAGE', 1), 34, 'ONE IMAGE', 1,
              (180, 195, 220))

    # ---- row 1: lead story + right column
    # lead
    lx, ly, lw = 16, 96, 624
    card(px, lx, ly, lw, 216)
    kicker(px, lx + 14, ly + 12, 'TAIWAN')
    headline(px, lx + 14, ly + 34, 'TAIWAN VOTES AS CHINA SENDS WARPLANES',
             400, scale=3)
    deck(px, lx + 14, ly + 108,
         'Voters cast ballots in local elections across 22 cities and '
         'counties, plus a referendum on reversing the nuclear-free '
         'energy policy, as China sent 33 warplanes and eight warships '
         'around the island.', 396, max_lines=6)
    # lead icon panel
    ix, iy = lx + 436, ly + 12
    fill_rect(px, ix, iy, 174, 192, TINT)
    rect_outline(px, ix, iy, 174, 192, LINE, 1)
    icon_ballot(px, ix + 62, iy + 62, 4)
    draw_text(px, ix + 14, iy + 168, 'BALLOT DAY IN TAIPEI', 1, NAVY)
    # right column, two cards
    rx, rw = 656, 352
    card(px, rx, 96, rw, 104)
    fill_rect(px, rx + 12, 108, 64, 80, TINT)
    icon_missile(px, rx + 24, 108 + 30, 2)
    kicker(px, rx + 88, 108, 'MIDDLE EAST')
    headline(px, rx + 88, 130, 'MISSILE AT RIYADH INTERCEPTED', 252)
    deck(px, rx + 88, 168,
         'Saudi defences downed a Houthi missile.',
         252, max_lines=2)
    card(px, rx, 208, rw, 104)
    fill_rect(px, rx + 12, 220, 64, 80, TINT)
    icon_parliament(px, rx + 24, 220 + 30, 2)
    kicker(px, rx + 88, 220, 'AUSTRALIA')
    headline(px, rx + 88, 242, 'VICTORIA SWINGS RIGHT', 252)
    deck(px, rx + 88, 280,
         'Conservatives end 12 years of Labor rule.',
         252, max_lines=2)

    # ---- row 2: three cards
    row2 = [
        (16, 'UKRAINE', 'RECORD DRONE NIGHT',
         'Russia says it shot down 1,246 Ukrainian drones overnight, '
         '400+ headed for Moscow.',
         icon_drone),
        (352, 'AFGHANISTAN', 'SCHOOL BLAST KILLS 7',
         'Explosives depot blast beside a school in Asadabad killed 7 '
         'students, injured up to 99.',
         icon_blast),
        (688, 'GAZA', 'MSF STAFF KILLED',
         'An Israeli strike killed two MSF aid workers outside a Gaza '
         'City clinic late on Friday.', icon_cross),
    ]
    for x, kick, head, body, icon in row2:
        card(px, x, 324, 320, 154)
        kicker(px, x + 14, 336, kick)
        headline(px, x + 14, 358, head, 292)
        deck(px, x + 14, 402, body, 292, max_lines=4)
        fill_rect(px, x + 252, 330, 54, 54, TINT)
        icon(px, x + 252 + 11, 330 + 11, 2)

    # ---- row 3: four short cards
    row3 = [
        (16, 'GERMANY', 'RECORD BUDGET PASSES', '\u20ac556BN FOR 2027 \u00b7 317-260',
         icon_budget),
        (272, 'KENYA', 'CULT LEADER GUILTY', '123 DEATHS \u00b7 FAST-TO-DEATH CASE',
         icon_gavel),
        (528, 'UNITED STATES', 'STORM BLACKOUT', '400,000 WITHOUT POWER',
         icon_storm),
        (784, 'BLACK FRIDAY', 'SHOPPERS GO AI', '$13.1BN SPENT ONLINE',
         icon_bag),
    ]
    for x, kick, head, stat, icon in row3:
        card(px, x, 490, 240, 88)
        kicker(px, x + 12, 500, kick)
        headline(px, x + 12, 522, head, 160)
        draw_text(px, x + 12, 556, stat, 1, DECK)
        fill_rect(px, x + 182, 500, 46, 46, TINT)
        icon(px, x + 182 + 7, 500 + 7, 2)

    # ---- ticker
    fill_rect(px, 0, 590, W, 42, RED)
    ticker = ('ALSO TODAY: MYANMAR SCHOOL STRIKE KILLS 30 \u00b7 SPAIN '
              'VOTES SUNDAY \u00b7 OPENAI SUES APPLE')
    draw_text(px, 16, 606, ticker, 2, WHITE)

    return px


# ---------------------------------------------------------------- PNG
def chunk(kind, data):
    out = struct.pack('>I', len(data)) + kind + data
    out += struct.pack('>I', zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(px):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += px[y * stride:(y + 1) * stride]
    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', ihdr)
    png += chunk(b'IDAT', zlib.compress(bytes(raw), 9))
    png += chunk(b'IEND', b'')
    return png


def main():
    outdir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, 'entry.png')
    data = encode_png(draw_page())
    with open(path, 'wb') as f:
        f.write(data)
    os.chmod(path, 0o644)
    print('wrote %s %d bytes sha256=%s'
          % (path, len(data), hashlib.sha256(data).hexdigest()))


if __name__ == '__main__':
    main()
