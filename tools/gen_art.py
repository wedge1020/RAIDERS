#!/usr/bin/env python3
"""Paints every texture of RAIDERS with cairo and writes src/art_data.lua."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cairocffi as cairo
from PIL import Image, ImageChops
import figures as F
import levels as LV
from strokefont import G, text, text_width, EXTRA, RISE
from strings import SHOUTS

ROOT = LV.ROOT
INK, PAPER = F.INK, F.PAPER
SKY, FAR, MID = (.885, .86, .80), (.82, .79, .725), (.755, .72, .65)
EARTH, EARTH_HI, EARTH_LO = (.37, .345, .31), (.55, .52, .465), (.235, .215, .19)
BACK, BACK_HI = (.665, .63, .56), (.60, .565, .50)
STONE, STONE_LO = (.72, .70, .655), (.50, .48, .44)
WOOD, WOOD_LO = (.80, .755, .66), (.33, .29, .24)
WATER, WATER_HI = (.20, .20, .205), (.62, .62, .61)
TAU = 2 * math.pi


def surf(w, h):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); c = cairo.Context(s); c.set_line_cap(1); c.set_line_join(1); return s, c

def save(s, name):
    s.write_to_png(os.path.join(ROOT, "assets", name)); print("  assets/" + name, s.get_width(), "x", s.get_height())

def stroke(c, pts, w, col, a=1):
    c.new_path(); c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    c.set_line_width(w); c.set_source_rgba(*col, a); c.stroke()

def fill(c, pts, col, line=None, w=1.6):
    c.new_path(); c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    c.close_path(); c.set_source_rgb(*col)
    if line: c.fill_preserve(); c.set_source_rgb(*line); c.set_line_width(w); c.stroke()
    else: c.fill()

def rnd_line(R, x0, y0, x1, y1, amp=.7, step=9):
    n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
    return [(x0 + (x1 - x0) * i / n + R.uniform(-amp, amp) * (0 < i < n), y0 + (y1 - y0) * i / n + R.uniform(-amp, amp) * (0 < i < n)) for i in range(n + 1)]


# ------------------------------------------------------------------ keeps (painted into the levels)
def keep(c, R, x, y, top, side, mid, ours):
    """a castle front with its door at x, floor y; the heights of its towers and wall are from levels.front()"""
    body, lo, line, win = ((.20, .19, .175), (.33, .315, .29), PAPER, (.93, .75, .42)) if ours else (PAPER, (.80, .775, .72), INK, INK)
    c.save(); c.translate(x, y)
    def tower(x0, x1, top, body=body):
        n = max(3, int((x1 - x0) / 9) | 1); w = (x1 - x0 + 6) / n
        pts = [(x0, 0), (x0, -top + 5), (x0 - 3, -top)]
        for i in range(n):
            a = x0 - 3 + i * w; h = -top - (15 if i % 2 == 0 else 8); pts += [(a, h), (a + w, h)]
        pts += [(x1 + 3, -top), (x1, -top + 5), (x1, 0)]
        fill(c, pts, INK, INK, 4); fill(c, pts, body)
        c.save(); c.new_path(); c.rectangle(x0, -top + 5, x1 - x0, top - 5); c.clip()
        for r in range(int(top / 8)):
            yy = -6 - r * 8
            for i in range(int((x1 - x0) / 14) + 2):
                if R.random() < .42: xx = x0 + i * 14 + (r % 2) * 7 - 6; stroke(c, [(xx, yy), (xx + R.uniform(5, 11), yy)], 1.2, lo); 
        for i in range(8): stroke(c, [(x1 - 2 - i * .2, -8 - i * top / 9), (x1 - 9, -2 - i * top / 9)], 1, lo)
        c.restore(); stroke(c, [(x0 - 1, -top + 5), (x1 + 1, -top + 5)], 1.4, line if ours else INK)
    tower(-14, 14, top); tower(-46, 46, mid); tower(-56, -32, side); tower(32, 56, side)
    for wx, wy in [(-44, 24 - side), (44, 24 - side), (-24, 22 - mid), (24, 22 - mid)] + [(0, 16 - top)] * (top > 70):
        c.new_path(); c.move_to(wx - 3, wy + 6); c.line_to(wx - 3, wy - 2); c.arc(wx, wy - 2, 3, math.pi, 0); c.line_to(wx + 3, wy + 6); c.close_path(); c.set_source_rgb(*win); c.fill()
    for g, col in ((4, line if ours else INK), (0, (.05, .045, .04))):
        c.new_path(); w = 14 + g; c.move_to(-w, 0); c.line_to(-w, -24); c.arc(0, -24, w, math.pi, 0); c.line_to(w, 0); c.close_path(); c.set_source_rgb(*col); c.fill()
    for i in range(-1, 2): stroke(c, [(i * 7, -36 + abs(i) * 3), (i * 7, -29)], 1.6, (.55, .52, .47))
    stroke(c, [(0, -top - 15), (0, -top - 44)], 2, INK)
    c.restore()


def battlement(c, R, x0, x1, top, bottom, ours, n, high):
    body, lo = ((.20, .19, .175), (.33, .315, .29)) if ours else (PAPER, (.80, .775, .72))
    w = (x1 - x0 + 4) / n; pts = [(x0, -bottom), (x0, -top + 4), (x0 - 2, -top)]
    for i in range(n): a = x0 - 2 + i * w; h = -top - (high if i % 2 == 0 else high - 6); pts += [(a, h), (a + w, h)]
    pts += [(x1 + 2, -top), (x1, -top + 4), (x1, -bottom)]
    fill(c, pts, INK, INK, 3.4); fill(c, pts, body)
    c.save(); c.new_path(); c.rectangle(x0, -top + 4, x1 - x0, top - 4 - bottom); c.clip()
    for q in range(int((top - bottom) / 8)):
        for i in range(int((x1 - x0) / 14) + 2):
            if R.random() < .42: xx = x0 + i * 14 + q % 2 * 7 - 6; yy = -bottom - 5 - q * 8; stroke(c, [(xx, yy), (xx + R.uniform(5, 10), yy)], 1.2, lo)
    c.restore(); stroke(c, [(x0 - 1, -top + 4), (x1 + 1, -top + 4)], 1.4, PAPER if ours else INK)

def slit(c, x, y, ours):
    c.new_path(); c.move_to(x - 3, y + 6); c.line_to(x - 3, y - 2); c.arc(x, y - 2, 3, math.pi, 0); c.line_to(x + 3, y + 6); c.close_path(); c.set_source_rgb(*((.93, .75, .42) if ours else INK)); c.fill()

def gate(c, R, ours):
    """the small house round a castle's other door, where it is out of doors: low enough for a ceiling eight cells up, and without a flag"""
    battlement(c, R, -26, 26, 45, 0, ours, 5, 7)
    for a in (-37, 21): battlement(c, R, a, a + 16, 48, 0, ours, 3, 11); slit(c, a + 8, -30, ours)
    for g, col in ((4, PAPER if ours else INK), (0, (.05, .045, .04))):
        w = 13 + g; c.new_path(); c.move_to(-w, 0); c.line_to(-w, -22); c.arc(0, -22, w, math.pi, 0); c.line_to(w, 0); c.close_path(); c.set_source_rgb(*col); c.fill()
    for i in range(-1, 2): stroke(c, [(i * 6, -33 + abs(i) * 3), (i * 6, -27)], 1.6, (.55, .52, .47))

def gate_top(c, R, ours):
    """and a tower behind it, where there is room for one and no castle right beside it"""
    battlement(c, R, -14, 14, 82, 40, ours, 3, 11); slit(c, 0, -65, ours)


def plinth(c, x, y):
    """where our flag stands when it is not at the door"""
    fill(c, [(x - 13, y), (x - 11, y - 5), (x + 11, y - 5), (x + 13, y)], (.2, .19, .175), INK, 2); fill(c, [(x - 8, y - 5), (x - 7, y - 10), (x + 7, y - 10), (x + 8, y - 5)], (.33, .315, .29), INK, 2)
    stroke(c, [(x - 5, y - 2.4), (x + 5, y - 2.4)], 1.2, PAPER)

def door(c, R, x, y, d, ours, loot=True):
    """a strongroom door, inside a castle"""
    c.save(); c.translate(x, y)
    def arch(w, col):
        c.new_path(); c.move_to(-w, 0); c.line_to(-w, -24); c.arc(0, -24, w, math.pi, 0); c.line_to(w, 0); c.close_path(); c.set_source_rgb(*col); c.fill()
    arch(24, INK); arch(22, (.20, .19, .175) if ours else PAPER)
    for i in range(9): a = math.pi + i * math.pi / 8; stroke(c, [(math.cos(a) * 15, -24 + math.sin(a) * 15), (math.cos(a) * 22, -24 + math.sin(a) * 22)], 1.4, PAPER if ours else INK)
    arch(15, INK); arch(13, (.05, .045, .04))
    if not ours and loot:                           # loot, glinting
        for i, (px, py, r) in enumerate(((-6, -3, 3), (0, -3, 3.4), (6, -3, 3), (-3, -8, 3), (3, -8, 3), (0, -12, 2.6))):
            c.new_path(); c.arc(px, py, r, 0, TAU); c.set_source_rgb(*F.FIRE2); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(1); c.stroke()
    fill(c, [(-9, -46), (-9, -56), (-4, -51), (0, -58), (4, -51), (9, -56), (9, -46)], PAPER if not ours else (.2, .19, .175), INK, 2)
    c.restore()

def room_tex(c, R):
    c.set_source_rgb(.60, .57, .51); c.paint()
    for r in range(40):
        for k in range(-1, 52):
            x = k * 20 + (r % 2) * 10; q = R.random()
            if q < .16: c.set_source_rgba(.52, .49, .44, .8); c.rectangle(x, r * 8, 20, 8); c.fill()
            elif q > .9: c.set_source_rgba(.66, .63, .57, .8); c.rectangle(x, r * 8, 20, 8); c.fill()
            if R.random() < .5: stroke(c, [(x, r * 8 + 1), (x, r * 8 + 7)], 1, (.49, .46, .41), .8)
        stroke(c, [(0, r * 8), (1024, r * 8)], 1, (.49, .46, .41), .55)

def window(c):
    for g, col in ((3, INK), (0, SKY)):
        c.new_path(); c.move_to(-6 - g, 26 + g); c.line_to(-6 - g, 6); c.arc(0, 6, 6 + g, math.pi, 0); c.line_to(6 + g, 26 + g); c.close_path(); c.set_source_rgb(*col); c.fill()
    stroke(c, [(0, 0), (0, 26)], 1.6, INK); stroke(c, [(-6, 13), (6, 13)], 1.6, INK)

def banner(c):
    fill(c, [(-9, -2), (9, -2), (9, 26), (0, 19), (-9, 26)], PAPER, INK, 1.8)
    stroke(c, [(-4, 4), (4, 13)], 1.8, INK); stroke(c, [(4, 4), (-4, 13)], 1.8, INK); stroke(c, [(-12, -2), (12, -2)], 2.4, INK)

def shield(c): fill(c, [(-7, 4), (0, 2), (7, 4), (6, 14), (0, 21), (-6, 14)], STONE, INK, 1.8)

def room_things(l):
    """windows, banners and shields on the back walls, one every few cells of open wall: (which, x, y)"""
    out = []
    for r, k, h in LV.ceilings(l):
        low = l.W > LV.W and h in (4, 5)       # the floors of a castle of several: room for a shield
        if k % 9 != 4 or h < 6 and not low or any(l.g[r + 3][k + j] or not l.inside[r + 3][k + j] for j in (-2, 2)): continue
        x, y = k * 8 + 4, r * 8 + 8
        if any(abs(p[0] - x) < 40 and abs(p[1] - 8 * (r + h)) < 12 for p, st in ((l.home, l.style[0]), (l.keep, l.style[1])) if st == "door"): continue
        name = "shield" if low else ("window", "banner", "shield")[len(out) % 3]
        if name == "window" and any(c0 <= x // 8 <= c1 and r0 <= y // 8 <= r1 for c0, r0, c1, r1 in l.dark): name = "banner"      # or it would not be dark
        out.append((name, x, y - 5 * low))
    return out


# ------------------------------------------------------------------ terrain
def rects(on, W):
    """the cells where on(r, k), as few rectangles as two simple ways find: (column, row, w, h)"""
    best = None
    for A, B, flip in ((LV.H, W, 0), (W, LV.H, 1)):
        done, live = [], {}
        for a in range(A + 1):
            runs, b = [], 0
            while a < A and b < B:
                if on(*((b, a) if flip else (a, b))):
                    b0 = b
                    while b < B and on(*((b, a) if flip else (a, b))): b += 1
                    runs.append((b0, b))
                else: b += 1
            for q in [q for q in live if q not in runs]: done.append((q[0], live.pop(q), q[1] - q[0], a))
            for q in runs: live.setdefault(q, a)
        out = [((a0, b, a1 - a0, w) if flip else (b, a0, w, a1 - a0)) for b, a0, w, a1 in done]
        if best is None or len(out) < len(best): best = out
    return sorted(best, key=lambda q: (q[1], q[0]))

def edges(g, kinds, solid):
    """boundary runs of the cells of `kinds`: (side, x0, y0, x1, y1)"""
    G = lambda r, k: g[r][k] if 0 <= r < LV.H and 0 <= k < len(g[0]) else LV.STONE
    out = []
    for side, dr, dk in (("t", -1, 0), ("b", 1, 0), ("l", 0, -1), ("r", 0, 1)):
        for a in range(LV.H if dr else len(g[0])):
            b0 = None
            for b in range((len(g[0]) if dr else LV.H) + 1):
                r, k = (a, b) if dr else (b, a)
                on = b < (len(g[0]) if dr else LV.H) and G(r, k) in kinds and G(r + dr, k + dk) not in solid
                if on and b0 is None: b0 = b
                if not on and b0 is not None:
                    e = a + (1 if dr + dk > 0 else 0)
                    out.append((side,) + ((b0 * 8, e * 8, b * 8, e * 8) if dr else (e * 8, b0 * 8, e * 8, b * 8))); b0 = None
    return out

def earth_tex(c, R, w, h, base, hi, lo, n):
    c.set_source_rgb(*base); c.paint()
    for _ in range(n):
        x, y, l = R.uniform(0, w), R.uniform(0, h), R.uniform(3, 11)
        for i in range(R.randint(1, 4)): stroke(c, [(x + i * 3, y), (x + i * 3 - l * .5, y + l)], 1.1, hi if R.random() < .55 else lo, .75)
    for _ in range(n // 6):
        x, y, r = R.uniform(0, w), R.uniform(0, h), R.uniform(1.5, 3.6)
        c.new_path(); c.arc(x, y, r, 0, TAU); c.set_source_rgba(*hi, .8); c.set_line_width(1.1); c.stroke()

# Nothing of a level is painted for that level alone.  Earth, stone and back wall are sheets as
# big as the world, and a level shows its cells' part of them, at the place where they are; the
# strips along the edges repeat as well.  pieces() makes the list: (sheet, x, y in it, w, h, x, y).
S_WALL, S_DECO, S_GROUND = 0, 1, 2
G_STONE, G_WOOD, G_WATER, G_TOP, G_SPIKE, G_DECK, G_OVER, G_UNDER, G_SIDE = 324, 648, 716, 752, 768, 780, 792, 800, 810
TOP_UP = 7                     # so much of the turf is above the ground

def ground_sheet():
    s, c = surf(1024, 1024); R = random.Random(100)
    def part(y, h, f): c.save(); c.translate(0, y); c.rectangle(0, 0, 1024, h); c.clip(); f(); c.restore()
    part(0, 320, lambda: earth_tex(c, R, 1024, 320, EARTH, EARTH_HI, EARTH_LO, 1500))
    def stones():
        c.set_source_rgb(*STONE); c.paint()
        for r in range(0, 40, 2):
            stroke(c, rnd_line(R, 0, r * 8, 1024, r * 8, .5), 1.2, STONE_LO)
            for k in range(-1, 65):
                x = k * 16 + (r // 2 % 2) * 8; stroke(c, [(x, r * 8), (x + R.uniform(-.6, .6), r * 8 + 16)], 1.2, STONE_LO)
                if R.random() < .3: stroke(c, [(x + 4, r * 8 + 12), (x + 9, r * 8 + 7)], 1, STONE_LO, .7)
    part(G_STONE, 320, stones)
    def stakes(rows, top):
        c.set_source_rgb(*WOOD); c.paint()
        for r in range(rows):
            for k in range(128):
                stroke(c, [(k * 8 + .6, r * 8), (k * 8 + .6, r * 8 + 8)], 1.3, INK); stroke(c, [(k * 8 + 3 + R.uniform(-1, 2), r * 8 + 1), (k * 8 + 4, r * 8 + 6)], .9, WOOD_LO)
                if r % 4 == 1 and not top: stroke(c, [(k * 8, r * 8 + 4), (k * 8 + 8, r * 8 + 4)], 2, WOOD_LO)
                if top:
                    c.save(); c.set_operator(cairo.OPERATOR_CLEAR)
                    for p in ([(k * 8 - .1, -.1), (k * 8 + 4, -.1), (k * 8 - .1, 6)], [(k * 8 + 8.1, -.1), (k * 8 + 4, -.1), (k * 8 + 8.1, 6)]):
                        c.new_path(); c.move_to(*p[0]); c.line_to(*p[1]); c.line_to(*p[2]); c.fill()
                    c.restore(); stroke(c, [(k * 8 + .3, 6), (k * 8 + 4, .4), (k * 8 + 7.7, 6)], 1.4, INK)
    part(G_WOOD, 64, lambda: stakes(8, False)); part(G_SPIKE, 8, lambda: stakes(1, True))
    def water():
        c.set_source_rgb(*WATER); c.paint()
        for _ in range(420): x, y = R.uniform(0, 1024), R.uniform(0, 32); stroke(c, [(x, y), (x + 4, y - 1.4), (x + 8, y)], 1, WATER_HI, .5)
    part(G_WATER, 32, water)
    def turf():
        y0 = TOP_UP
        stroke(c, rnd_line(R, 0, y0 + 2.4, 1024, y0 + 2.4, .8, 6), 3.4, EARTH_LO); stroke(c, rnd_line(R, 0, y0 + 1.1, 1024, y0 + 1.1, .4), 2.2, INK)
        x = 3
        while x < 1021:
            if R.random() < .5:
                for q in range(R.randint(2, 4)): stroke(c, [(x + q * 1.8, y0 + 1), (x + q * 2.2 + R.uniform(-2, 1), y0 - R.uniform(2.5, 5.5))], 1.1, INK)
            x += R.uniform(6, 26)
    part(G_TOP, 14, turf)
    def deck():
        c.set_source_rgb(*WOOD); c.paint(); stroke(c, [(0, 1), (1024, 1)], 2, INK); stroke(c, [(0, 7), (1024, 7)], 1.4, INK)
        for k in range(128): stroke(c, [(k * 8 + 4, 2), (k * 8 + 4, 6)], 1, WOOD_LO)
    part(G_DECK, 8, deck)
    part(G_OVER, 4, lambda: stroke(c, rnd_line(R, 0, 1.1, 1024, 1.1, .4), 2.2, INK)); part(G_UNDER, 4, lambda: stroke(c, rnd_line(R, 0, 2.9, 1024, 2.9, .4), 2.2, INK))
    for x, at in ((0, 1.1), (8, 2.9)):           # down the left side and the right one: 208 long, a turn is 80
        L = [at + R.uniform(-.4, .4) * (0 < n < 10) for n in range(11)]
        c.save(); c.rectangle(x, G_SIDE, 4, 208); c.clip(); stroke(c, [(x + L[n % 10], G_SIDE + n * 8) for n in range(27)], 2.2, INK); c.restore()
    return s

DECO = {}                      # castles, doors and what hangs on walls: name -> x, y, w, h, and the hot spot in it

def deco_sheet():
    """the castles as high as they are needed, and the doors; the free part below is for the map's pictures"""
    s, c = surf(1024, 1024); at = [0, 0, 0]
    def put(name, w, h, hx, hy, f):
        if at[0] + w > 1024: at[0] = 0; at[1] += at[2] + 2; at[2] = 0
        x, y = at[0], at[1]; c.save(); c.rectangle(x, y, w, h); c.clip(); c.translate(x + hx, y + hy); f(); c.restore()
        DECO[name] = (x, y, w, h, hx, hy); at[0] += w + 2; at[2] = max(at[2], h)
    R = random.Random(5)
    need = sorted({(LV.front(p[1]), ours) for l in LV.L for p, st, ours in ((l.home, l.style[0], True), (l.keep, l.style[1], False)) if st == "front"}, reverse=True)
    for (top, side, mid), ours in need: put((top, ours), 124, top + 46, 62, top + 46, lambda: keep(c, R, 0, 0, top, side, mid, ours))
    put("ours", 52, 60, 26, 60, lambda: door(c, R, 0, 0, 1, True)); put("theirs", 52, 60, 26, 60, lambda: door(c, R, 0, 0, 1, False)); put("back", 52, 60, 26, 60, lambda: door(c, R, 0, 0, 1, False, loot=False))
    put("plinth", 32, 14, 16, 12, lambda: plinth(c, 0, 0))
    put("window", 20, 34, 10, 4, lambda: window(c)); put("banner", 28, 32, 14, 4, lambda: banner(c)); put("shield", 18, 24, 9, 1, lambda: shield(c))
    G = random.Random(9)
    for ours in (True, False): put(("gate", ours), 80, 62, 40, 62, lambda: gate(c, G, ours)); put(("top", ours), 36, 56, 18, 96, lambda: gate_top(c, G, ours))
    return s, at[1] + at[2] + 2

def pieces(l):
    g, out = l.g, []
    sheet = lambda at, r: [out.append((at[0], c * 8, at[1] + y * 8, w_ * 8, h * 8, c * 8, y * 8)) for c, y, w_, h in r]
    def deco(name, x, y): q = DECO[name]; out.append((S_DECO, q[0], q[1], q[2], q[3], x - q[4], y - q[5]))
    sheet((S_WALL, 324), rects(lambda r, k: l.inside[r][k] and g[r][k] in (0, LV.WOOD, LV.LADDER), l.W))
    for name, x, y in room_things(l): deco(name, x, y)
    def way(name, x, y):                         # one more door: inside, just the door; outside there is a house round it
        c0, r0 = x >> 3, y >> 3
        if not l.inside[r0 - 3][c0]:
            room = min(next((h for h in range(1, r0 + 1) if g[r0 - h][k]), 99) for k in range(c0 - 2, c0 + 3))
            wing = any(st == "front" and p[1] == y and p[0] != x and abs(p[0] - x) < 102 for p, st in ((l.home, l.style[0]), (l.keep, l.style[1])))
            if (room >= 12 or room < 3) and not wing: deco(("top", name == "ours"), x, y)
            deco(("gate", name == "ours"), x, y)
            if name != "theirs": return
        deco(name, x, y)
    for p, st, ours in ((l.home, l.style[0], True), (l.keep, l.style[1], False)):
        if st == "front": deco((LV.front(p[1])[0], ours), p[0], p[1])
        else: way("ours" if ours else "theirs", p[0], p[1])
    if l.sally[:2] != l.keep[:2]: way("back", *l.sally[:2])
    if l.home2: way("ours", *l.home2[:2])
    if l.sally2: way("back", *l.sally2[:2])
    if l.back != l.home[:2] and not (l.home2 and l.back == l.home2[:2]): way("ours", *l.back)
    if l.phys: deco("plinth", *l.post)
    ground = lambda sy, x, y, w, h, sx=None: out.append((S_GROUND, x if sx is None else sx, sy, w, h, x, y))
    for k, r, w, h in rects(lambda r, k: g[r][k] == LV.MOAT, l.W):
        for q in range(0, h, 4): ground(G_WATER, k * 8, (r + q) * 8, w * 8, min(4, h - q) * 8)
    sheet((S_GROUND, 0), rects(lambda r, k: g[r][k] == LV.EARTH, l.W))
    sheet((S_GROUND, G_STONE), rects(lambda r, k: g[r][k] == LV.STONE, l.W))
    W = lambda r, k: 0 <= r < 40 and g[r][k] == LV.WOOD
    for k, r, w, h in rects(lambda r, k: W(r, k) and W(r - 1, k), l.W):
        while h > 0: n = min(h, 8 - r % 8); ground(G_WOOD + r % 8 * 8, k * 8, r * 8, w * 8, n * 8); r += n; h -= n
    for k, r, w, h in rects(lambda r, k: W(r, k) and not W(r - 1, k) and W(r + 1, k), l.W):
        for q in range(h): ground(G_SPIKE, k * 8, (r + q) * 8, w * 8, 8)
    for k, r, w, h in rects(lambda r, k: W(r, k) and not W(r - 1, k) and not W(r + 1, k), l.W):
        for q in range(h): ground(G_DECK, k * 8, (r + q) * 8, w * 8, 8)
    solid = (LV.EARTH, LV.STONE, LV.WOOD)
    for kinds in ((LV.WOOD,), (LV.EARTH,), (LV.STONE,)):
        for side, x0, y0, x1, y1 in edges(g, kinds, solid):
            if side in "lr":
                if kinds[0] == LV.WOOD and y1 - y0 > 8: y0 += 6
                while y0 < y1:
                    n = min(y1 - y0, 208 - y0 % 80); ground(G_SIDE + y0 % 80, x0 - (4 if side == "r" else 0), y0, 4, n, 8 if side == "r" else 0); y0 += n
            elif kinds[0] == LV.WOOD: pass
            elif side == "b": ground(G_UNDER, x0, y0 - 4, x1 - x0, 4)
            elif kinds[0] == LV.EARTH: ground(G_TOP, x0, y0 - TOP_UP, x1 - x0, 14)
            else: ground(G_OVER, x0, y0, x1 - x0, 4)
    assert [q[0] for q in out] == sorted(q[0] for q in out)
    if l.W > LV.W:                 # the sheets are 1024 wide: a wide level begins them again half way
        whole, out = out, []
        for t, sx, sy, w, h, x, y in whole:
            if sx != x or t == S_DECO: out.append((t, sx, sy, w, h, x, y)); continue
            while w > 0: n = min(w, 1024 - x % 1024); out.append((t, x % 1024, sy, n, h, x, y)); x += n; w -= n
    return out

def compose(l, sheets):        # the same as the console does it: for the map's little pictures, and to look at
    s, c = surf(l.W * 8, 320)
    for t, sx, sy, w, h, x, y in pieces(l):
        c.save(); c.rectangle(x, y, w, h); c.clip(); c.set_source_surface(sheets[t], x - sx, y - sy); c.paint(); c.restore()
    return s

def over(b, f):                # f has its alpha multiplied in, as cairo keeps it
    n = f.split(); k = ImageChops.invert(n[3])
    return Image.merge("RGB", [ImageChops.add(p, ImageChops.multiply(q, k)) for p, q in zip(n, b.split())])

TH_W, TH_H = 67, 32            # a level's picture on the map
MINI_W, MINI_H = 256, 40       # a wide level's, over the play: a dot a cell


# ------------------------------------------------------------------ backgrounds, 832 x 320
MILL = []                      # where the windmill's hub is; its sails are sprites, and turn

def sails(c, t):               # t = 0..1 is a quarter turn, which looks the same as none
    line, cloth = (.70, .665, .60), (.90, .875, .82)
    for i in range(4):
        c.save(); c.rotate((i + t) * TAU / 4)
        fill(c, [(6, 0), (22, 0), (22, 5.4), (6, 4.2)], cloth, line, 1.2); stroke(c, [(14, 0), (14, 4.8)], 1, line)
        stroke(c, [(0, 0), (23, 0)], 2.2, line); c.restore()
    c.new_path(); c.arc(0, 0, 2.6, 0, TAU); c.set_source_rgb(*line); c.fill()

# what moves in the sky: clouds, the sun's rays, glints on the stars.  They are kept to the right of
# the backgrounds, on the same texture, and drawn by backdrop() in src/draw.lua
SOFT, FLUFF = (.70, .665, .60), (.945, .925, .88)
SUN = (610, 66)
PUFFS = [((-22, 0, 9), (-9, -7, 12), (8, -5, 13), (22, 1, 9)), ((-24, 1, 8), (-12, -4, 10), (3, -9, 13), (19, -1, 10)),
         ((-15, 0, 9), (-2, -6, 11), (13, 0, 9)), ((-30, 1, 8), (-18, -5, 11), (-2, -9, 13), (14, -5, 11), (28, 1, 8))]
CLOUDS = [[], [], []]          # for each background: shape, where it starts, height, speed
STARS = []                     # the ones that twinkle

def cloud(c, shape, s):        # flat below, at y = 8 s
    puffs = PUFFS[shape]; a, b = puffs[0][0] - 3, puffs[-1][0] + 3
    c.save(); c.rectangle(-60, -60, 120, 60 + 8 * s); c.clip()
    for g, col in ((1.6, SOFT), (0, FLUFF)):
        for dx, dy, q in puffs: c.new_path(); c.arc(dx * s, dy * s, q * s + g, 0, TAU); c.set_source_rgb(*col); c.fill()
    c.set_source_rgb(*FLUFF); c.rectangle(a * s, -2, (b - a) * s, 9 * s); c.fill(); c.restore()
    stroke(c, [((a - 2) * s, 8 * s), ((b + 2) * s, 8 * s)], 1.6, SOFT)

def rays(c, t):                # they stretch and shrink in turn, round and round
    for i in range(14):
        a = i * TAU / 14; b = 36.5 + i % 2 * 6 + 3.6 * math.sin((t - i / 7) * TAU)
        stroke(c, [(math.cos(a) * 30.5, math.sin(a) * 30.5), (math.cos(a) * b, math.sin(a) * b)], 1.6, SOFT)

def glint(c, k):
    w = (2.6, 3.8, 5.2)[k]; col = (1, .99, .95)
    for x, y in ((1, 0), (0, 1)): stroke(c, [(-w * x, -w * y), (w * x, w * y)], 1.2, col)
    c.new_path(); c.arc(0, 0, 1 + .35 * k, 0, TAU); c.set_source_rgb(*col); c.fill()

SIZES = (1.0, 1.25, .85, 1.15) # of the four clouds: the bigger, the nearer, the faster

def sky_sprites(c):            # returns their x, y, w, h and hot spot; clouds 1..4, rays 5..16, glints 17..19
    reg = []
    def add(x, y, w, h, hx, hy, f, *a):
        c.save(); c.rectangle(x, y, w, h); c.clip(); c.translate(x + hx, y + hy); f(c, *a); c.restore(); reg.extend((x, y, w, h, hx, hy))
    for i, s in enumerate(SIZES): add(834 + i % 2 * 95, 1 + i // 2 * 44, 93, 42, 46, 29, cloud, i, s)
    for i in range(12): add(834 + i % 2 * 95, 92 + i // 2 * 95, 93, 93, 46, 46, rays, i / 12)
    for i in range(3): add(834 + i * 16, 664, 14, 14, 7, 7, glint, i)
    return reg

def background(c, kind, R):
    c.save(); c.rectangle(0, 0, 832, 320); c.clip()
    top = {0: SKY, 1: (.80, .775, .72), 2: (.86, .85, .83)}[kind]
    for y in range(0, 320, 4):
        k = y / 320; c.set_source_rgb(*[a + (b - a) * k for a, b in zip(top, (.93, .91, .86))]); c.rectangle(0, y, 832, 4); c.fill()
    soft = (.70, .665, .60)
    if kind == 0:
        c.new_path(); c.arc(610, 66, 24, 0, TAU); c.set_source_rgb(.95, .935, .89); c.fill_preserve(); c.set_source_rgb(*soft); c.set_line_width(1.6); c.stroke()
    if kind == 1:
        c.new_path(); c.arc(250, 60, 26, 0, TAU); c.set_source_rgb(.96, .945, .90); c.fill()
        for x, y, r in ((242, 52, 5), (258, 66, 7), (256, 48, 3)): c.new_path(); c.arc(x, y, r, 0, TAU); c.set_source_rgb(.90, .88, .83); c.fill()
        for n in range(46):
            x, y = R.uniform(0, 832), R.uniform(4, 150)
            if math.hypot(x - 250, y - 60) < 34: continue
            if n % 2 == 0 and y < 140: STARS.extend((round(x), round(y))); x, y = round(x) + .5, round(y) + .5
            stroke(c, [(x - 1.6, y), (x + 1.6, y)], 1, (.95, .935, .9)); stroke(c, [(x, y - 1.6), (x, y + 1.6)], 1, (.95, .935, .9))
    for i in range(6 if kind != 1 else 3):
        x, y, s = 60 + i * 150 + R.uniform(-30, 30), R.uniform(30, 105), R.uniform(.8, 1.3)
        q = (i * 3 + kind) % 4                      # not painted here: they drift
        CLOUDS[kind].extend((q, round(x), round(min(y, 98)), round((SIZES[q] - .55) * 14) + i % 3))
    def ridge(base, amp, col, seed, jag):
        q = random.Random(seed); ph = [q.uniform(0, 6) for _ in range(4)]
        def f(x):
            v = math.sin(x / 97 + ph[0]) + .6 * math.sin(x / 41 + ph[1])
            if jag: v = 1.4 * abs(((x / 74 + ph[2]) % 2) - 1) * 2 - 1.4 + .5 * abs(((x / 23 + ph[3]) % 2) - 1)
            return base - amp * v
        pts = [(x, f(x)) for x in range(0, 836, 4)]
        fill(c, [(0, 330)] + pts + [(832, 330)], col); stroke(c, pts, 1.7, soft)
        for _ in range(110): x = q.uniform(0, 832); y = f(x) + q.uniform(5, 70); l = q.uniform(4, 13); stroke(c, [(x, y), (x - l * .6, y + l)], 1, soft, .55)
        return f
    f = ridge(176, 22 if kind != 2 else 34, FAR, 5 + kind, kind == 2)
    if kind == 0:                                   # a windmill
        x, y = 440, round(f(440)); MILL[:] = [x, y - 26]; fill(c, [(x - 9, y + 4), (x - 5, y - 26), (x + 5, y - 26), (x + 9, y + 4)], (.90, .875, .82), soft)
    f = ridge(222, 14, MID, 11 + kind, False)
    for _ in range(34 if kind else 22):             # trees: round, or pines
        x = R.uniform(0, 832); y = f(x) + R.uniform(-2, 24); h = R.uniform(16, 30)
        if kind == 0:
            stroke(c, [(x, y), (x, y - h * .6)], 2, soft); c.new_path(); c.arc(x, y - h * .9, h * .42, 0, TAU); c.set_source_rgb(.79, .755, .69); c.fill_preserve(); c.set_source_rgb(*soft); c.set_line_width(1.5); c.stroke()
        else:
            stroke(c, [(x, y), (x, y - h * .4)], 2, soft)
            for q in range(3): w = h * (.34 - q * .08); fill(c, [(x - w, y - h * (.2 + .27 * q)), (x + w, y - h * (.2 + .27 * q)), (x, y - h * (.62 + .27 * q))], (.70, .665, .60) if kind == 1 else (.80, .775, .72), soft, 1.2)
    c.restore()


# ------------------------------------------------------------------ the prop sheet
class Sheet:
    def __init__(s, w, h): s.s, s.c = surf(w, h); s.w = w; s.y = 0; s.rows = []; s.reg = []; s.names = []
    def add(s, name, w, h, hx, hy, draw, *a):
        # rows are as high as what began them; the lowest one that it fits into, or a new one
        fit = [q for q in s.rows if q[2] >= h and q[0] + w + 2 <= s.w]
        if fit: row = min(fit, key=lambda q: q[2])
        else: row = [0, s.y, h]; s.rows.append(row); s.y += h + 2
        x, y = row[0] + 1, row[1] + 1; c = s.c
        c.save(); c.rectangle(x, y, w, h); c.clip(); c.translate(x + hx, y + hy); draw(c, *a); c.restore()
        row[0] += w + 2
        if name: s.names.append((name, len(s.reg)))
        s.reg.append((x, y, w, h, x + hx, y + hy))

def outlined(c, draw, ink=INK, edge=PAPER):
    pen = F.Pen(c, ink, edge); draw(pen); pen.flush()

GLOW_W, GLOW_H, DARK, DARK_A = 96, 80, (14, 12, 20), 236         # as in src/dark.lua
def glow(c):                                        # the dark round a light, in rings that are not quite round
    c.save(); c.rectangle(0, 648, 2 * GLOW_W, 2 * GLOW_H); c.clip(); c.set_operator(cairo.OPERATOR_SOURCE); R = random.Random(4)
    for k, a in ((9, 1), (1, .74), (.84, .46), (.66, .2), (.48, 0)):
        c.new_path()
        for i in range(48): t = i * TAU / 48; q = k * (1 + R.uniform(-.018, .018)); c.line_to(GLOW_W + math.cos(t) * q * (GLOW_W - 4), 648 + GLOW_H + math.sin(t) * q * (GLOW_H - 4))
        c.close_path(); c.set_source_rgba(*(v / 255 for v in DARK), DARK_A / 255 * a); c.fill()
    c.restore()

def make_props():
    sh = Sheet(1024, 1024); R = random.Random(7); add = sh.add
    # torn edges of a dug cell, strips of 16 cells: mask 1 above, 2 below, 4 left, 8 right is still solid
    def strip(c, m):
        for i in range(16):
            x = i * 8
            if m & 1: stroke(c, [(x, .6), (x + 3, 1.6 + R.uniform(-.6, .8)), (x + 6, .8), (x + 8, .6)], 2, INK)
            if m & 2: stroke(c, [(x, 7.4), (x + 2, 6.6 + R.uniform(-.8, .4)), (x + 5, 7.3), (x + 8, 7.4)], 2.2, INK)
            if m & 4 and i == 0: stroke(c, [(.6, 0), (1.5, 3), (.7, 5.4), (.6, 8)], 2, INK)
            if m & 8 and i == 0: stroke(c, [(7.4, 0), (6.6, 3), (7.3, 5.6), (7.4, 8)], 2, INK)
    for m in range(16): add("EDGE" if m == 0 else None, 128, 8, 0, 0, strip, m)
    def flat(c):                                    # a ladder, on its side: 16 cells
        for w, col in ((3.6, INK), (1.5, WOOD)):
            for i in range(17): stroke(c, [(i * 8 + 3, 1.8), (i * 8 + 3, 6.2)], w * .8, col)
            for y in (1.7, 6.3): stroke(c, [(-4, y), (132, y)], w, col)
    add("LADDER", 112, 8, 0, 0, flat); add(None, 128, 8, 0, 0, flat)
    def upright(c):
        for w, col in ((3.6, INK), (1.5, WOOD)):
            stroke(c, [(1.8, 4), (6.2, 4)], w * .8, col)
            for x in (1.4, 6.6): stroke(c, [(x, -4), (x, 12)], w * .8, col)
    add("RUNGS", 8, 8, 0, 0, upright)
    def block(c, odd):                              # one cell of a wall of ours: a rough stone or two
        c.set_source_rgb(*INK); c.rectangle(0, 0, 8, 8); c.fill()
        for k, (x, w) in enumerate(((.8, 6.4),) if odd else ((.8, 2.6), (4.2, 3))):
            fill(c, [(x, 1.1), (x + w, .9), (x + w - .2, 7), (x + .2, 7.2)], (.74, .72, .66) if k == odd else (.62, .6, .55), INK, .9)
    add("WALL", 8, 8, 0, 0, block, 0); add(None, 8, 8, 0, 0, block, 1)
    def ropes(c):
        c.set_source_rgb(*PAPER); c.rectangle(1.8, 0, 4.4, 8); c.fill(); c.set_source_rgb(*INK); c.rectangle(2.9, 0, 2.2, 8); c.fill()
        c.arc(4, 4, 2.2, 0, TAU); c.fill()
    add("ROPES", 8, 8, 0, 0, ropes)
    def heap(c, k):
        for n, (x, y, r) in enumerate([(-5, -2.4, 3), (1, -2.8, 3.4), (6.4, -2, 2.6), (-2, -6.6, 3), (4, -6.6, 2.8), (1, -10, 2.8), (-9.4, -1.8, 2.4), (10, -1.6, 2.2)][:3 + 2 * k + k // 2]):
            c.arc(x, y, r, 0, TAU); c.set_source_rgb(*((.74, .72, .66) if n % 2 else (.55, .47, .37))); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(1.5); c.stroke()
    for k in range(3): add("HEAP" if k == 0 else None, 28, 18, 14, 16, heap, k)
    def bit(c, t):                                  # the auger in its hole
        c.set_source_rgb(.10, .09, .08); c.rectangle(1, 0, 12, 60); c.fill(); fill(c, [(1, 60), (13, 60), (7, 64)], (.10, .09, .08))
        stroke(c, [(7, 0), (7, 61)], 2.2, PAPER)
        for i in range(-1, 9):
            y = i * 8 + t * 2; stroke(c, [(2.6, y + 3), (7, y + 4.6), (11.4, y)], 1.9, PAPER)
    for t in range(4): add("BIT" if t == 0 else None, 14, 64, 0, 0, bit, t)
    def wave(c, t):
        for i in range(-1, 9): x = i * 16 + t * 4; stroke(c, [(x, 5), (x + 4, 2.4), (x + 8, 5), (x + 12, 3.8), (x + 16, 5)], 2.2, PAPER)
    for t in range(4): add("WAVE" if t == 0 else None, 128, 8, 0, 4, wave, t)
    def fire(c, t): p = F.Pen(c, INK, INK); F.flame(p, 0, 0, 13, t); F.flame(p, -4, 0, 7, t + .4); p.flush()
    for t in range(8): add("FLAME" if t == 0 else None, 20, 26, 10, 23, fire, t / 8)
    def campfire(c, t):                             # up on a pile of rocks, where the men round it do not hide it
        for x, y, r in ((-15, -4, 5), (15, -4, 5), (-6, -4.5, 5.6), (6, -4.5, 5.6), (-10, -10, 4.8), (10, -10, 4.8), (0, -10.5, 5.6)):
            c.new_path(); c.arc(x, y, r, 0, TAU); c.set_source_rgb(*((.74, .72, .66) if (x + y) % 2 else (.60, .575, .52))); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(1.9); c.stroke()
        for a, b in (((-11, -14), (8, -20)), ((11, -14), (-8, -20))): stroke(c, [a, b], 5, INK); stroke(c, [a, b], 2.6, WOOD)
        p = F.Pen(c, INK, INK); F.flame(p, -6.5, -15, 11, t + .3); F.flame(p, 6.5, -15, 11, t + .65); F.flame(p, 0, -15, 20, t); p.flush()
        for k in range(3):
            q = (t + k / 3) % 1; c.new_path(); c.arc(math.sin(k * 2.4 + q * 5) * 7, -40 - q * 13, 1.6 * (1 - q) + .5, 0, TAU); c.set_source_rgb(*F.FIRE2); c.fill()
    for t in range(8): add("CAMPFIRE" if t == 0 else None, 46, 58, 23, 56, campfire, t / 8)
    # catapults: frame, arm at 8 angles
    def cata(c, a, ours):
        ink, edge = (INK, PAPER) if ours else (PAPER, INK)
        def d(p):
            t = math.radians(200 + a * 118); px, py = -2, -14; tip = (px + math.cos(t) * 24, py + math.sin(t) * 24)
            p.line([(-18, -5), (18, -5)], 3); p.line([(-11, -5), (px, py), (9, -5)], 2.4); p.line([(px - math.cos(t) * 8, py - math.sin(t) * 8), tip], 3)
            nx, ny = math.sin(t), -math.cos(t); p.line([(tip[0] + nx * 6 - 3 * math.cos(t), tip[1] + ny * 6 - 3 * math.sin(t)), tip, (tip[0] + nx * 6 + 5 * math.cos(t), tip[1] + ny * 6 + 5 * math.sin(t))], 2)
            p.line([(6, -5), (6, -21)], 2.2); 
            for x in (-12, 12): p.dot(x, -4, 4.6); p.dot(x, -4, 1.6, edge, False)
        outlined(c, d, ink, edge)
    for own in (1, 0):
        for a in range(8): add(("CATA" if own else "LOBBER") if a == 0 else None, 64, 48, 32, 45, cata, a / 7, own)
    def rock(c, t):
        def d(p):
            p.poly([(math.cos(i * TAU / 9 + t) * (7 + (i * 5 % 3) * .7), math.sin(i * TAU / 9 + t) * (7 + (i * 5 % 3) * .7)) for i in range(9)], STONE)
            p.line([(math.cos(t) * 3, math.sin(t) * 3), (math.cos(t + .8) * 5, math.sin(t + .8) * 5)], 1, INK, False)
        outlined(c, d, INK, INK)
    for t in range(4): add("ROCK" if t == 0 else None, 22, 22, 11, 11, rock, t * TAU / 4 / 1.0)
    def ball(c, t, k=1): p = F.Pen(c, INK, INK); c.scale(k, k); F.balloon(p, 0, 0, 4.6, .16 * math.sin(t * TAU)); p.flush()
    for t in range(4): add("BALLOON" if t == 0 else None, 18, 20, 9, 11, ball, t / 4)
    add("DROP", 10, 11, 5, 6, ball, 0, .5)
    def wet(c, t):                                  # a balloon has burst: drops fly, and fall
        for i in range(13):
            a = -math.pi * (i + .5) / 13; q = 5 + 17 * t * (.7 + .3 * (i * 7 % 5) / 4); x, y = math.cos(a) * q, math.sin(a) * q + 16 * t * t; z = (3.1 - i % 3 * .5) * (1 - t * .65)
            for g_, col in ((1.2, INK), (0, F.WATER)): c.new_path(); c.arc(x, y, z + g_ * (1 - t * .5), 0, TAU); c.set_source_rgb(*col); c.fill()
        if t < .3:
            for g_, col in ((1.4, INK), (0, PAPER)): c.new_path(); c.arc(0, 0, 6.4 - 9 * t + g_, 0, TAU); c.set_source_rgb(*col); c.fill()
    for t in range(6): add("WET" if t == 0 else None, 52, 46, 26, 27, wet, t / 6)
    def stake(c):                                   # where prisoners are kept
        for w, col in ((6, INK), (3, WOOD)): stroke(c, [(0, 1), (0, -24)], w, col)
        for y in (-19, -16.4, -13.8): stroke(c, [(-3.6, y), (3.6, y - 1)], 3.6, INK); stroke(c, [(-3.4, y), (3.4, y - 1)], 1.7, F.FIRE2)
        for w, col in ((3.4, INK), (1.6, F.FIRE2)): stroke(c, [(3, -15), (6.4, -9), (5, -4)], w, col)
    add("STAKE", 18, 30, 8, 27, stake)
    def keg(c):
        def d(p):
            p.poly([(-7, 0), (-9, -8), (-7, -16), (7, -16), (9, -8), (7, 0)], WOOD)
            p.line([(-8.6, -4.5), (8.6, -4.5)], 1.8, INK, False); p.line([(-8.6, -11.5), (8.6, -11.5)], 1.8, INK, False); p.line([(0, -16), (2, -20), (5, -21)], 1.4, INK)
        outlined(c, d, INK, INK)
    add("KEG", 24, 28, 12, 25, keg)
    # dust, blast, scuffle cloud
    def puff(c, t):
        r = 3 + 8 * t; 
        for i in range(5):
            a = i * TAU / 5 + .4; x, y, q = math.cos(a) * r, math.sin(a) * r * .7 - 4 * t, 5 * (1 - t) + .6
            for g, col in ((1.5, INK), (0, PAPER)): c.new_path(); c.arc(x, y, q + g * (1 - t * .6), 0, TAU); c.set_source_rgb(*col); c.fill()
    for t in range(6): add("PUFF" if t == 0 else None, 34, 34, 17, 19, puff, t / 6)
    def boom(c, t):
        k = min(1, .45 + t); n = 13
        for s, col in ((1, INK), (.93, F.FIRE1 if t < .55 else (.45, .42, .38)), (.68, F.FIRE2 if t < .5 else (.62, .59, .53)), (.4, PAPER)):
            pts = []
            for i in range(n * 2): a = i * TAU / n / 2 + t; q = 46 * k * s * (1 if i % 2 == 0 else .66 + .1 * (i % 3)); pts.append((math.cos(a) * q, math.sin(a) * q))
            fill(c, pts, col)
        if t > .4:
            c.set_operator(cairo.OPERATOR_CLEAR); c.new_path(); c.arc(0, 0, 46 * (t - .4) * 1.55, 0, TAU); c.fill(); c.set_operator(cairo.OPERATOR_OVER)
    for t in range(8): add("BOOM" if t == 0 else None, 100, 100, 50, 50, boom, t / 8)
    def flag(c, t, ours):
        a, b = (INK, PAPER) if ours else (PAPER, INK)
        top = [(i * 3.6, -9 + math.sin(t * TAU - i * .9) * 2 * i / 7) for i in range(8)]
        fill(c, top + [(x, y + 16 - i * .9) for i, (x, y) in reversed(list(enumerate(top)))], a, INK if not ours else INK, 1.8)
        x, y = top[3][0], top[3][1] + 7                        # crest
        stroke(c, [(x - 4, y + 4), (x + 4, y - 4)], 1.5, b); stroke(c, [(x - 4, y - 4), (x + 4, y + 4)], 1.5, b)
    for own in (1, 0):
        for t in range(8): add(("FLAG1" if own else "FLAG2") if t == 0 else None, 32, 26, 2, 13, flag, t / 8, own)
    def banner(c, t, ours):                         # the flags they fight over, on a pole
        a, b = (INK, PAPER) if ours else (PAPER, INK)
        for w, col in ((4.4, PAPER if ours else INK), (2.2, a)): stroke(c, [(0, 0), (0, -44)], w, col)
        top = [(i * 3.4, -43 + math.sin(t * TAU - i * .9) * 2 * i / 6) for i in range(7)]
        pts = top + [(x, y + 17 - i * .5) for i, (x, y) in reversed(list(enumerate(top)))]
        fill(c, pts, a, PAPER if ours else INK, 3.4); fill(c, pts, a)
        x, y = top[3][0], top[3][1] + 8
        stroke(c, [(x - 4, y + 4), (x + 4, y - 4)], 1.7, b); stroke(c, [(x - 4, y - 4), (x + 4, y + 4)], 1.7, b)
        c.new_path(); c.arc(0, -45, 2.4, 0, TAU); c.set_source_rgb(*F.FIRE2); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(1); c.stroke()
    for own in (1, 0):
        for t in range(6): add(("BANNER1" if own else "BANNER2") if t == 0 else None, 30, 52, 5, 49, banner, t / 6, own)
    def star(c, on):
        pts = [(math.cos(j * math.pi / 5 - math.pi / 2) * (9.5 if j % 2 == 0 else 4.4), math.sin(j * math.pi / 5 - math.pi / 2) * (9.5 if j % 2 == 0 else 4.4)) for j in range(10)]
        fill(c, pts, F.FIRE2 if on else (.70, .665, .60), INK if on else (.5, .47, .42), 2)
    add("STAR", 24, 24, 12, 12, star, 1); add(None, 24, 24, 12, 12, star, 0)
    def big(c, on): c.scale(2.1, 2.1); star(c, on)
    add("BSTAR", 50, 50, 25, 25, big, 1); add(None, 50, 50, 25, 25, big, 0)
    def small(c, on): c.scale(.56, .56); star(c, on)
    add("SSTAR", 14, 14, 7, 7, small, 1); add(None, 14, 14, 7, 7, small, 0)
    # shouts
    for i, w in enumerate(row[l] for l in range(3) for row in SHOUTS):
        tw = text_width(w, 1.5) + 10
        def shout(c, w=w, tw=tw):
            c.rotate(-.06); text(c, w, -tw / 2 + 5, -8, 1.5, PAPER, 5.4); text(c, w, -tw / 2 + 5, -8, 1.5, INK, 2.2)
        add("SHOUT" if i == 0 else None, int(tw) + 8, 34, int(tw) // 2 + 4, 20, shout)
    # HUD: cards and icons
    def card(c, sel, empty=False):
        base = PAPER if sel else ((.60, .57, .51) if empty else (.80, .775, .715))
        fill(c, [(2, 3), (40, 2), (41, 35), (1, 36)], base, INK, 2.4)
        if sel: stroke(c, [(4, 33.4), (38, 32.6)], 2.4, F.FIRE1)
    for s in range(3): add("CARD" if s == 0 else None, 43, 38, 0, 0, card, s == 1, s == 2)
    poses = [F.walk(.1, h2=(5, -15), h1=(1, -12), mid=F.flag_at(.1)), F.guard(.2), F.throw(.2), F.archer_draw(.9), F.walk_shield(.1), F.swing(.05), F.walk_ladder(.1), F.bash(.65), F.auger(.03), F.nail(.35), F.walk_torch(.1), F.harpoon(.34)]
    poses.append(F.walk_fork(.1))
    def icon(c, p, i):
        c.scale(.8, .8)
        if i == 6:                                  # a short one, to fit the card
            for w, col in ((3.4, INK), (1.4, WOOD)):
                for x in (-9, -3, 3, 9): stroke(c, [(x, -35), (x, -30)], w * .8, col)
                for y in (-35.5, -30): stroke(c, [(-14, y), (18, y)], w, col)
        if i == 9:
            for k in range(3): fill(c, [(9, -7 * k), (17, -7 * k), (17, -7 * k - 6), (9, -7 * k - 6)], (.74, .72, .66), INK, 1.6)
        if i == 11: gun(c); dart(c, 13, -26)
        if i == 12: c.save(); c.translate(-7, 0); F.fig(c, 0, F.walk_torch(.4)); c.restore()
        F.fig(c, 0, p)
    def gun(c):                                     # what a harpoon is shot from: a bow on a post, and the rope stays tied to it
        def d(p):
            p.line([(0, 0), (0, -25)], 2.6); p.line([(-4.5, 0), (0, -7), (4.5, 0)], 2); p.line([(-6, -24), (6, -26)], 2.6)
            p.line([(2.5, -32), (5.5, -26), (3.5, -20)], 1.9)
        outlined(c, d)
    def dart(c, x=0, y=0):                          # its head is in the wall already
        outlined(c, lambda p: (p.line([(x - 9, y), (x + 1, y)], 2), p.line([(x - 5, y - 3.4), (x, y), (x - 5, y + 3.4)], 1.7)))
    for i, p in enumerate(poses):
        add("ICON" if i == 0 else None, 30, 34, 13, 33, icon, p, i)
    def cursor(c, on):
        for sx in (-1, 1):
            for sy in (-1, 1):
                pts = [(sx * 13, sy * 9), (sx * 13, sy * 17), (sx * 7, sy * 17)]
                stroke(c, pts, 5, INK if on else PAPER); stroke(c, pts, 2.4, F.FIRE2 if on else INK)
        if not on: stroke(c, [(-3, 0), (3, 0)], 1.6, INK); stroke(c, [(0, -3), (0, 3)], 1.6, INK)
    add("CURSOR", 34, 42, 17, 21, cursor, 0); add(None, 34, 42, 17, 21, cursor, 1)
    def rope(c):
        c.set_source_rgb(*PAPER); c.rectangle(0, 0, 4, 8); c.fill(); c.set_source_rgb(*INK); c.rectangle(1, 0, 2, 8); c.fill()
    add("ROPE", 4, 4, 0, 0, rope)
    def cord(c):                                    # 64 pixels of rope, laid from post to wall
        c.set_source_rgb(*PAPER); c.rectangle(0, 0, 64, 5); c.fill(); c.set_source_rgb(*INK); c.rectangle(0, 1, 64, 3); c.fill()
        for i in range(16): stroke(c, [(i * 4 + .6, 3.4), (i * 4 + 2.6, 1.6)], .8, F.FIRE2)
    add("CORD", 64, 5, 0, 2, cord); add("GUN", 18, 38, 9, 35, gun); add("DART", 16, 12, 11, 6, dart)
    def hook(c):                                    # bites the edge; the rope hangs to the right
        def d(p): p.line([(1, 2), (-2, -3), (-7, -3.5), (-9, 0)], 1.8); p.line([(-4, -3.5), (-6, 1)], 1.6); p.dot(1, 1, 1.7)
        outlined(c, d)
    add("HOOK", 18, 14, 13, 8, hook)
    def dot(c): c.arc(0, 0, 2.6, 0, TAU); c.set_source_rgb(*INK); c.fill(); c.arc(0, 0, 1.4, 0, TAU); c.set_source_rgb(*F.FIRE2); c.fill()
    add("DOT", 8, 8, 4, 4, dot)
    def panel(c): 
        c.set_source_rgb(.235, .22, .20); c.paint(); stroke(c, rnd_line(R, 0, 1.4, 640, 1.4, .4, 12), 2.8, INK)
        for _ in range(170): x, y = R.uniform(0, 640), R.uniform(5, 40); stroke(c, [(x, y), (x - 4, y + 7)], 1, (.30, .285, .26))
    add("PANEL", 640, 44, 0, 0, panel)
    def cross(c): stroke(c, [(-5, -5), (5, 5)], 5, INK); stroke(c, [(-5, 5), (5, -5)], 5, INK); stroke(c, [(-5, -5), (5, 5)], 2.6, F.FIRE1); stroke(c, [(-5, 5), (5, -5)], 2.6, F.FIRE1)
    add("CROSS", 18, 18, 9, 9, cross)
    def lever(c, on):
        def d(p): t = -.7 if not on else .7; p.line([(0, -3), (math.sin(t) * 17, -3 - math.cos(t) * 17)], 2.6); p.dot(math.sin(t) * 17, -3 - math.cos(t) * 17, 3, F.FIRE1); p.poly([(-8, 0), (-6, -6), (6, -6), (8, 0)])
        outlined(c, d)
    for on in (0, 1): add("LEVER" if on == 0 else None, 34, 28, 17, 26, lever, on)
    def gate(c):
        for x in (2.5, 7, 11.5): stroke(c, [(x, 0), (x, 60), (x, 63)], 3, INK)
        for y in range(4, 60, 8): stroke(c, [(1, y), (13, y)], 2, INK)
        for x in (2.5, 7, 11.5): stroke(c, [(x, 0), (x, 58)], .9, (.6, .57, .52))
    add("GATE", 14, 64, 0, 0, gate)
    def lamp(c, t):                                 # a bracket on the wall and a bowl; t: burning
        outlined(c, lambda p: (p.line([(0, 12), (0, 3)], 2.6), p.line([(-4, 12), (4, 12)], 2.2), p.poly([(-6, -1), (6, -1), (3.6, 4), (-3.6, 4)])))
        if t is not None: q = F.Pen(c, INK, INK); F.flame(q, 0, -1, 12, t); F.flame(q, -3, -1, 7, t + .4); q.flush()
    for t in range(5): add("LAMP" if t == 0 else None, 20, 38, 10, 23, lamp, None if t == 0 else (t - 1) / 4)
    def spark(c, t):
        for i in range(7): a = i * TAU / 7 + t; stroke(c, [(math.cos(a) * 2, math.sin(a) * 2), (math.cos(a) * (5 + i % 3), math.sin(a) * (5 + i % 3))], 1.5, F.FIRE2 if i % 2 else F.FIRE1)
    for t in range(3): add("SPARK" if t == 0 else None, 18, 18, 9, 9, spark, t * .5)
    def bat(c, t):                                  # 0 asleep, 1 with an eye open, 2.. on the wing
        def d(p):
            if t < 2:                               # wrapped up in its wings, head down
                for q in (-1, 1): p.line([(q * 1.2, 0), (q * 1.2, 3)], 1.1); p.poly([(0, 2.5), (q * 3.4, 3), (q * 5, 7), (q * 4, 12), (q * 1, 14.5), (0, 13)]); p.line([(q * 1.5, 17), (q * 2.6, 20)], 1.5)
                p.dot(0, 15.8, 2.5)
            else:
                up, out = ((-8, 9), (-3, 12.5), (5, 10), (0, 12))[t - 2]
                for q in (-1, 1):
                    p.poly([(0, -1.6), (q * out * .45, up * .7 - 2), (q * out, up), (q * out * .8, up * .55 + 3.2), (q * out * .55, up * .4 + 1.4), (q * out * .32, up * .2 + 4), (0, 2.6)])
                    p.line([(q * 1.3, -1.5), (q * 2.2, -5)], 1.4)
                p.dot(0, 0, 2.9)
        outlined(c, d)
        if t < 2:
            for q in (-1, 1): stroke(c, [(q * .9, 4), (q * 1.6, 8), (q * .8, 12.4)], .7, (.45, .43, .40))
        if t > 0:
            for q in (-1, 1): c.new_path(); c.arc(q * 1.15, 16.2 if t == 1 else -.4, .75, 0, TAU); c.set_source_rgb(*PAPER); c.fill()
    for t in range(6): add("BAT" if t == 0 else None, 30, 28, 15, 14 if t > 1 else 3, bat, t)
    for t in range(24): add("SAILS" if t == 0 else None, 50, 50, 25, 25, sails, t / 24)
    # the title: letters made of planks, nailed by somebody in a hurry
    def logo(c):
        q = random.Random(3)
        plain = G["A"]; G["A"] = (5, ["0,6 1.5,0 3.5,0 5,6", "0.4,4.5 4.6,4.5"])   # wide enough for a hole in it
        text(c, "RAIDERS", 6, 10, 9.6, INK, 27, jitter=q); 
        text(c, "RAIDERS", 6, 10, 9.6, PAPER, 19, jitter=random.Random(3)); text(c, "RAIDERS", 6, 10, 9.6, WOOD, 15, jitter=random.Random(3))
        text(c, "RAIDERS", 6, 10, 9.6, WOOD_LO, 1.4, jitter=random.Random(3), nails=True)
        G["A"] = plain
    add("LOGO", 470, 88, 235, 44, lambda c: (c.translate(-235 + 16, -44 + 4), logo(c)))
    # fonts, glyphs 32..96 and then the accented letters: small (x1.35) and big (x2.7), each in ink and in paper
    for name, k, w in (("FONTS", 1.35, 1.9), ("FONTB", 2.7, 3.6)):
        for col, ed in ((INK, None), (PAPER, None)):
            for n, ch in enumerate([chr(q) for q in range(32, 97)] + list(EXTRA)):
                up = int(RISE * k) if n > 64 else 0     # room for the accent; the letter stays on its line
                cw = int(text_width(ch, k) + 2 * w)
                add((name + ("I" if col is INK else "P")) if n == 0 else None, max(cw, 4), int(8 * k + 2 * w) + up, 0, up,
                    lambda c, ch=ch, col=col, k=k, w=w: text(c, ch, w, w, k, col, w))
    return sh


FIG_W, FIG_H, FIG_X, FIG_Y, FIG_ACROSS = 45, 46, 23, 41, 22          # a figure's place on its sheet, where in it his feet are, and how many in a row

def main():
    out = ["-- made by tools/gen_art.py: do not edit"]
    n = 0
    for team, name in ((0, "figures_black.png"), (1, "figures_white.png")):
        s, c = surf(1024, 1024); n = 0
        for nm, k, f in F.ANIMS:
            if team == 0: out.append("A_%s = %d" % (nm, n)); out.append("N_%s = %d" % (nm, k))
            for j in range(k):
                x, y = n % FIG_ACROSS * FIG_W, n // FIG_ACROSS * FIG_H; c.save(); c.rectangle(x, y, FIG_W, FIG_H); c.clip(); c.translate(x + FIG_X, y + FIG_Y); F.fig(c, team, f(j / k)); c.restore(); n += 1
        save(s, name)
    assert n <= FIG_ACROSS * (1024 // FIG_H), "no room on the sheet for %d figures" % n
    out.append("FIG_COUNT = %d" % n)
    out.append("FIG_W, FIG_H, FIG_X, FIG_Y, FIG_ACROSS = %d, %d, %d, %d, %d" % (FIG_W, FIG_H, FIG_X, FIG_Y, FIG_ACROSS))
    sh = make_props(); assert sh.y < 1024, sh.y; save(sh.s, "props.png")
    out += ["P_%s = %d" % p for p in sh.names]
    out.append("PROP_COUNT = %d" % len(sh.reg)); out.append("system.wait()\nPROPS = { " + ", ".join(str(int(r[k]) + 1024 | int(r[k + 1]) + 1024 << 12) for r in sh.reg for k in (0, 2, 4)) + " }")
    s, c = surf(1024, 1024)
    for k in range(3): c.save(); c.translate(0, k * 324); background(c, k, random.Random(40 + k)); c.restore()
    out.append("SKY_R = { " + ", ".join(map(str, sky_sprites(c))) + " }")
    out.append("CLOUDS = { " + ", ".join("{ " + ", ".join(map(str, q)) + " }" for q in CLOUDS) + " }   -- shape, start, height, speed")
    out.append("STARRY = { " + ", ".join(map(str, STARS)) + " }"); out.append("SUN_X, SUN_Y = %d, %d" % SUN)
    save(s, "backs.png"); out.append("MILL_X, MILL_Y = %d, %d" % tuple(MILL))
    s, c = surf(1024, 1024); glow(c); c.save(); c.rectangle(0, 0, 1024, 320); c.clip(); earth_tex(c, random.Random(9), 1024, 320, BACK, BACK_HI, (.74, .705, .635), 1000); c.restore()
    c.save(); c.translate(0, 324); c.rectangle(0, 0, 1024, 320); c.clip(); room_tex(c, random.Random(77)); c.restore(); cw = cairo.Context(s)
    ground = ground_sheet(); save(ground, "ground.png"); deco, y0 = deco_sheet(); backs = os.path.join(ROOT, "assets", "backs.png")
    sky = cairo.ImageSurface.create_from_png(backs); sheets = (s, deco, ground); c = cairo.Context(deco); rows = []; heads = []; small = wide = 0; mini_y = y0 + (TH_H + 1) * -(-(len(LV.L) - 90) // 15)       # the first 90 thumbnails are under the glow on backwall.png, the others here
    for l in LV.L:
        lay = pieces(l); at = len(rows); rows += lay
        heads.append([at + len(LV.L)] + [sum(q[0] == k for q in lay) for k in range(3)] + [0, 0, 0])
        w, h = TH_W, TH_H
        x, y = small % 15 * (TH_W + 1), (650 + 2 * GLOW_H + small // 15 * (TH_H + 1)) if small < 90 else y0 + (small - 90) // 15 * (TH_H + 1); small += 1
        assert y + h <= 1024
        pic = lambda q: Image.frombuffer("RGBA", (q.get_width(), q.get_height()), bytes(q.get_data()), "raw", "BGRA", q.get_stride(), 1)
        q = compose(l, sheets); q.flush(); b = pic(sky).crop((0, l.bg * 324, 832, l.bg * 324 + 296)).convert("RGB").resize((l.W * 8, 296)); f = pic(q).crop((0, 24, l.W * 8, 320))
        big = over(b, f)
        t = big.resize((w, h), Image.LANCZOS).convert("RGBA"); data = bytearray(t.tobytes("raw", "BGRA"))
        def paste(c, data, w, h, x, y): ts = cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, w, h, w * 4); c.set_source_surface(ts, x, y); c.rectangle(x, y, w, h); c.fill()
        paste(cw if small <= 90 else c, data, w, h, x, y)
        if l.W > LV.W:             # plain: ground dark, rooms grey, the rest paper, for the dots to be seen on
            data = bytearray()
            tone = {LV.AIR: (238, 232, 218), LV.EARTH: (104, 97, 86), LV.STONE: (74, 71, 66), LV.WOOD: (190, 134, 60), LV.MOAT: (92, 132, 170), LV.LADDER: (150, 120, 80)}
            for r in range(LV.H):
                for k in range(l.W):
                    p = tone[l.g[r][k]] if l.g[r][k] or not l.inside[r][k] else (196, 186, 166); data += bytes((p[2], p[1], p[0], 255))
            x, y = wide % 3 * (MINI_W + 2), mini_y + wide // 3 * (MINI_H + 2); wide += 1; heads[-1][4] = wide
            assert y + MINI_H <= 1024, "no room for so many wide levels"
            paste(c, data, MINI_W, MINI_H, x, y)
    save(deco, "deco.png"); save(s, "backwall.png")
    out.append("GLOW_X, GLOW_Y, TW_Y = 0, 648, %d" % (650 + 2 * GLOW_H))
    out.append("G_TOP, TOP_UP, TH_Y, MINI_Y = %d, %d, %d, %d" % (G_TOP, TOP_UP, y0, mini_y))
    with open(os.path.join(ROOT, "assets", "pieces.csv"), "w") as f: f.writelines(",".join(map(str, q)) + "\n" for q in heads + rows)      # first where each level's begin, and how many of each sheet
    print("pieces: %d, most in a level %d; deco sheet used to %d" % (len(rows), max(sum(h[1:4]) for h in heads), mini_y + (MINI_H + 2) * -(-wide // 3)))
    with open(os.path.join(ROOT, "src", "art_data.lua"), "w") as f: f.write("\n".join(out) + "\n")


if __name__ == "__main__": main()
