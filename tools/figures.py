"""The stick figures: a small skeleton, posed by functions, drawn as ink strokes.

fig(ctx, team, pose) draws one figure with its feet at (0, 0), facing right.
ANIMS lists every animation: name -> (frame count, pose function of 0..1).
"""
import math
S, C, PI = math.sin, math.cos, math.pi
TAU = 2 * PI
INK, PAPER, FIRE1, FIRE2, FIRE3, WATER = (.07, .065, .06), (.985, .97, .935), (.86, .27, .07), (.97, .58, .12), (1, .88, .42), (.42, .66, .80)
LEG, ARM, TORSO, HEAD = 5.9, 4.7, 8.6, 4.1


def ik(a, b, l, bend):
    """joint between a and b for two bones of length l; bend = +1 or -1"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy) or .001
    if d > 2 * l:
        k = 2 * l / d; b = (a[0] + dx * k, a[1] + dy * k); dx *= k; dy *= k; d = 2 * l
    h = math.sqrt(max(0, l * l - d * d / 4))
    return (a[0] + dx / 2 - dy / d * h * bend, a[1] + dy / 2 + dx / d * h * bend), b


class Pen:
    """collects strokes and fills, then draws them outline first"""
    def __init__(s, ctx, ink, edge): s.c, s.ink, s.edge, s.ops = ctx, ink, edge, []
    def line(s, pts, w=2.3, col=None, edge=True): s.ops.append(("l", pts, w, col, edge))
    def dot(s, x, y, r, col=None, edge=True): s.ops.append(("d", (x, y), r, col, edge))
    def poly(s, pts, col=None, edge=True): s.ops.append(("p", pts, 0, col, edge))
    def path(s, o):
        c = s.c; c.new_path()
        if o[0] == "d": c.arc(o[1][0], o[1][1], o[2], 0, TAU)
        else:
            c.move_to(*o[1][0])
            for p in o[1][1:]: c.line_to(*p)
            if o[0] == "p": c.close_path()
    def flush(s):
        c = s.c; c.set_line_cap(1); c.set_line_join(1)
        for o in s.ops:
            if not o[4]: continue
            s.path(o); c.set_source_rgb(*s.edge)
            if o[0] == "l": c.set_line_width(o[2] + 2.4); c.stroke()
            else: c.set_line_width(2.4); c.stroke_preserve(); c.fill()
        for o in s.ops:
            s.path(o); c.set_source_rgb(*(o[3] or s.ink))
            if o[0] == "l": c.set_line_width(o[2]); c.stroke()
            else: c.fill()


def flame(pen, x, y, k, t):
    for r, col, dy in ((1, FIRE1, 0), (.68, FIRE2, 1), (.38, FIRE3, 1.6)):
        h = k * r * (1 + .18 * S(t * TAU * 2 + r * 3)); w = k * .42 * r; sway = S(t * TAU + r) * 1.2
        pen.poly([(x - w, y - dy * .3), (x - w * 1.05, y - h * .4), (x - w * .3 + sway * .5, y - h * .75), (x + sway, y - h * 1.35),
                  (x + w * .55 + sway * .4, y - h * .7), (x + w * 1.05, y - h * .35), (x + w, y - dy * .3)], col, r == 1)


def fig(ctx, team, p):
    ctx.save()
    ink, edge = (INK, PAPER) if team == 0 else (PAPER, INK)
    pen = Pen(ctx, ink, edge)
    if "rot" in p:
        ctx.translate(*p.get("rotc", (0, -14))); ctx.rotate(p["rot"]); a = p.get("rotc", (0, -14)); ctx.translate(-a[0], -a[1])
    if "sq" in p: ctx.scale(*p["sq"])
    hip = p.get("hip", (0, -11)); lean = p.get("lean", 0)
    neck = (hip[0] + S(lean) * TORSO, hip[1] - C(lean) * TORSO)
    sh = (neck[0] - S(lean) * 1.4, neck[1] + C(lean) * 1.4)
    ha = lean + p.get("nod", 0)
    head = (neck[0] + S(ha) * HEAD, neck[1] - C(ha) * HEAD)
    f1, f2 = p.get("f1", (-2, 0)), p.get("f2", (2, 0)); h1, h2 = p.get("h1", (-3, -11)), p.get("h2", (3, -11))
    kb, eb = p.get("kb", -1), p.get("eb", 1)
    if p.get("back"): p["back"](pen, locals())
    k1, f1 = ik(hip, f1, LEG, p.get("kb1", kb)); e1, h1 = ik(sh, h1, p.get("arm", ARM), p.get("eb1", eb))
    t1, t2 = p.get("toe1", (1.6, 0)), p.get("toe2", (1.6, 0))          # from the ankle to the toes
    pen.line([hip, k1, f1, (f1[0] + t1[0], f1[1] + t1[1])]); pen.line([sh, e1, h1], 2)
    pen.line([hip, neck], 2.6); pen.dot(head[0], head[1], HEAD)
    k2, f2 = ik(hip, f2, LEG, p.get("kb2", kb)); e2, h2 = ik(sh, h2, p.get("arm", ARM), p.get("eb2", eb))
    pen.line([hip, k2, f2, (f2[0] + t2[0], f2[1] + t2[1])])
    if p.get("mid"): p["mid"](pen, locals())
    pen.line([sh, e2, h2], 2)
    # face
    look = p.get("look", 1.5); face = p.get("face", "o")
    def at(x, y): return (head[0] + C(ha) * x - S(ha) * y, head[1] + S(ha) * x + C(ha) * y)
    if look > 5: pass            # the back of a head
    elif face == "x":
        for ex in (look - 1.2, look + 1.4):
            pen.line([at(ex - .8, -1.5), at(ex + .8, .1)], .8, edge, False); pen.line([at(ex + .8, -1.5), at(ex - .8, .1)], .8, edge, False)
    else:
        e = at(look - 1.1, -.8); pen.dot(e[0], e[1], .75, edge, False); e = at(look + 1.3, -.8); pen.dot(e[0], e[1], .75, edge, False)
        if face == "!": e = at(look + .1, 1.7); pen.dot(e[0], e[1], 1.15, edge, False)
        if face == "^": pen.line([at(look - 1, 1.2), at(look, 1.9), at(look + 1.2, 1.2)], .8, edge, False)
    if p.get("front"): p["front"](pen, locals())
    pen.flush(); ctx.restore()
    if p.get("zed") is not None:         # snoring goes straight up, whichever way he lies
        z = Pen(ctx, INK, PAPER); q = p["zed"]; x, y, k = -15 - 3 * q, -10 - 9 * q, 1.5 + 1.3 * q
        z.line([(x - k, y - k), (x + k, y - k), (x - k, y + k), (x + k, y + k)], 1.4); z.flush()


# ------------------------------------------------------------------ props
def torch_at(t, key="h2", dx=2, dy=-8):
    def f(pen, v):
        h = v[key]; pen.line([(h[0] - dx * .4, h[1] - dy * .4), (h[0] + dx, h[1] + dy)], 2)
        flame(pen, h[0] + dx, h[1] + dy, 7, t)
    return f

def tool_at(ang, kind, key="h2"):
    def f(pen, v):
        h = v[key]; d = (C(ang), S(ang)); n = (-d[1], d[0])
        q = lambda a, b: (h[0] + d[0] * a + n[0] * b, h[1] + d[1] * a + n[1] * b)
        pen.line([q(-3, 0), q(9, 0)], 1.5)
        if kind == "pick": pen.line([q(7.5, -5.5), q(9.6, -2), q(9.6, 2), q(7.5, 5.5)], 1.9)
    return f

def balloon(pen, x, y, r=4, q=0):   # full of water, and not quite round
    pen.line([(x, y - r - 1.4), (x, y - r)], 2.2); pen.poly([(x + C(a * TAU / 14) * r * (1 + q), y + S(a * TAU / 14) * r * (1.06 - q) + (.8 if S(a * TAU / 14) > .3 else 0)) for a in range(14)], WATER)
    pen.dot(x - r * .35, y - r * .4, r * .24, PAPER, False)
def ball_at(key="h2", dx=1, dy=-4.4, q=0):
    def f(pen, v): h = v[key]; balloon(pen, h[0] + dx, h[1] + dy, 4, q)
    return f
def ropes(k=0):                     # round and round him, arms and all
    def f(pen, v):
        a, b = v["hip"], v["neck"]
        for i in range(3):
            u = .3 + i * .22; x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
            pen.line([(x - 4.4, y + .5 + k), (x + 4.4, y - .5 + k)], 1.7, FIRE2)
        x, y = a[0] + (b[0] - a[0]) * .5, a[1] + (b[1] - a[1]) * .5; pen.line([(x - 4.4, y), (x - 7, y - 2.4)], 1.4, FIRE2); pen.line([(x - 4.4, y), (x - 7.4, y + 1.6)], 1.4, FIRE2)
    return f

def shield(x, y, ang=0):
    def f(pen, v):
        h = v["h2"]; pts = []
        for px, py in ((-1.5, -9), (3, -10), (4, 0), (2.5, 7), (0, 10), (-1.5, 7)):
            pts.append((h[0] + x + px * C(ang) - py * S(ang), h[1] + y + px * S(ang) + py * C(ang)))
        pen.poly(pts); pen.line([pts[0], pts[4]], 1, v["edge"], False); pen.dot(h[0] + x + 1.4, h[1] + y - 1, 1.4, v["edge"], False)
    return f

def coil(pen, v):                   # a coil of rope and its hook, for the badge
    h = v["h2"]
    for r in (4.6, 2.4): pen.line([(h[0] + C(a * TAU / 12) * r, h[1] + S(a * TAU / 12) * r * 1.15) for a in range(13)], 1.5)
    pen.line([(h[0] + 3, h[1] - 4), (h[0] + 6, h[1] - 8), (h[0] + 8.5, h[1] - 5.5)], 1.7)

def flag_at(t, key="h2"):
    def f(pen, v):
        h = v[key]; pen.line([(h[0], h[1] + 2), (h[0], h[1] - 12)], 1.3)
        pts = [(h[0] - i * 2.4, h[1] - 12 + S(t * TAU - i * 1.1) * 1.3 * (i > 0)) for i in range(5)]
        pen.poly(pts + [(x, y + 6) for x, y in reversed(pts)], PAPER)
    return f

def shorts(pen, v):
    hip = v["hip"]
    pen.poly([(hip[0] - 3, hip[1] - 1.5), (hip[0] + 3, hip[1] - 1.5), (hip[0] + 4, hip[1] + 4), (hip[0] + .6, hip[1] + 4), (hip[0], hip[1] + 2.4), (hip[0] - .6, hip[1] + 4), (hip[0] - 4, hip[1] + 4)], PAPER)
    for x, y in ((-1.7, .4), (1.6, .7), (-2.2, 2.7), (2.4, 2.8)): pen.dot(hip[0] + x, hip[1] + y, .75, INK, False)

def stars(t, n=4):
    def f(pen, v):
        for i in range(n):
            a = t * TAU + i * TAU / n; x, y = v["head"][0] + C(a) * 9, v["head"][1] - 6 + S(a) * 2.6
            r = 2.4 if S(a) > 0 else 1.7
            pts = []
            for j in range(10):
                b = j * PI / 5 - PI / 2 + t; q = r * (1.25 if j % 2 == 0 else .5); pts.append((x + C(b) * q, y + S(b) * q))
            pen.poly(pts, PAPER)
    return f

def both(*fs):
    def f(pen, v):
        for g in fs: g(pen, v)
    return f


# ------------------------------------------------------------------ poses, t = 0..1
def legs(t, stride=6.5, lift=3.6):
    def foot(u):
        u %= 1
        if u < .5: return (stride * (1 - 4 * u), 0)
        w = (u - .5) * 2; return (-stride + 2 * stride * w, -lift * S(w * PI))
    return foot(t), foot(t + .5)

def walk(t, **k):
    """each arm swings with the opposite leg; elbows stay behind, forearms lead"""
    f1, f2 = legs(t); s = C(t * TAU); up = lambda q: -11.6 - 2.6 * max(0, q) - .6 * max(0, -q)
    return dict(dict(hip=(0, -11 + .9 * C(2 * t * TAU)), lean=.08 + .03 * S(2 * t * TAU), nod=.08 * S(2 * t * TAU + 1), f1=f1, f2=f2,
                h1=(1.4 - 5.6 * s, up(-s)), h2=(1.4 + 5.6 * s, up(s)), eb=1), **k)

def walk_torch(t): return walk(t, h2=(6.5, -17 + S(2 * t * TAU)), mid=torch_at(t))
def fork_at(dx=1.5, key="h2"):       # held up high, and shaken
    def f(pen, v):
        h = v[key]; top = (h[0] + dx, h[1] - 14); pen.line([(h[0] - dx * .7, h[1] + 9), top], 1.6)
        pen.line([(top[0] - 4, top[1] - 6), (top[0] - 3.6, top[1]), (top[0] + 3.6, top[1]), (top[0] + 4, top[1] - 6)], 1.5); pen.line([top, (top[0], top[1] - 6.5)], 1.5)
    return f
def walk_fork(t): return walk(t, h2=(6, -17 + 1.6 * S(2 * t * TAU)), front=fork_at(1.5 + S(t * TAU)), face="!")
def climb(t):
    s = S(t * TAU); q = C(t * TAU)
    return dict(hip=(-1, -12 - .8 * abs(s)), lean=.12, nod=-.35, f1=(4, -3 - 3.2 * s), f2=(4, -3 + 3.2 * s), h1=(5, -23 + 4 * s), h2=(5, -23 - 4 * s), kb=-1, eb=1)
def fall(t):
    s = S(t * TAU)
    return dict(hip=(0, -12), lean=.1 * s, f1=(-5 + s, -2 - s), f2=(5 + s, -1 + s), h1=(-7, -26 + 3 * s), h2=(7, -26 - 3 * s), eb1=1, eb2=-1, face="!")
def rappel(t):
    """on the rope, facing the wall: t < .5 kicks off and flies, then lands and braces"""
    k = S(min(1, t * 2) * PI) if t < .5 else 0
    q = S((t - .5) * TAU) if t >= .5 else 0             # knees give when he lands
    return dict(hip=(-4 + 1.4 * q - 3 * k, -10 - .6 * k), lean=-.36 + .12 * q + .1 * k, nod=.25, f1=(4.6 - 6 * k, -4.6 + 1.5 * k), f2=(4.6 - 5 * k, -9.6 + 2.4 * k),
                h1=(0, -13.5), h2=(0, -23.5), eb1=1, eb2=1, face="!" if k > .3 else "o")    # his hands are on the real rope, at x = 0
def slide(t):
    """on the rope with no wall to push at"""
    s = S(t * TAU)
    return dict(hip=(-1, -11.5), lean=.05 * s, nod=.15, f1=(1.5, -2 - s), f2=(2.5, -4 + s), h1=(0, -17 - 1.6 * s), h2=(0, -24 + 1.6 * s), eb=1, kb=-1, face="^")
def walk_shield(t):                 # held to the front, eyes over the rim
    return walk(t, lean=.16, h1=(3, -13), h2=(6, -13 + .5 * S(2 * t * TAU)), front=shield(1.5, 0, .03 * S(2 * t * TAU)))
def walk_shield_up(t):              # held flat overhead, like a tray
    b = .6 * S(2 * t * TAU)
    def lid(pen, v):
        y = -29.5 + b; pts = [(-11, y + 1), (-9, y - 2.4), (0, y - 4), (9, y - 2.4), (11, y + 1)]
        pen.poly(pts); pen.line([pts[0], pts[4]], 1, v["edge"], False); pen.dot(0, y - 1.6, 1.4, v["edge"], False)
    return walk(t, nod=-.3, lean=.03, h1=(-4, -28 + b), h2=(5, -28 + b), eb1=1, eb2=-1, front=lid)
def walk_bow(t):
    return walk(t, h2=(6, -12 + .6 * S(2 * t * TAU)), front=bow(0))
def nail(t):
    a = -2.2 + 2.3 * (1 - (1 - min(t / .4, 1)) ** 2) if t < .4 else .1 - 2.3 * ((t - .4) / .6)
    def ham(pen, v):
        h = v["h2"]; d = (C(a), S(a)); n = (-d[1], d[0]); q = lambda k, b: (h[0] + d[0] * k + n[0] * b, h[1] + d[1] * k + n[1] * b)
        pen.line([q(-2, 0), q(7, 0)], 1.5); pen.poly([q(5.4, -3.4), q(9, -3.4), q(9, 3.4), q(5.4, 3.4)])
    return dict(hip=(-2, -9.6), lean=.22, f1=(-6, 0), f2=(3, 0), h1=(7, -10), h2=(2 + 4 * C(a), -15 + 4 * S(a)), eb=1, front=ham)
def walk_ladder(t):
    return walk(t, h1=(-6, -27 + .6 * S(2 * t * TAU)), h2=(6, -27 + .6 * S(2 * t * TAU)), eb1=1, eb2=-1)
def rungs(t):                       # seen from behind, hand over hand
    s = S(t * TAU)
    return dict(hip=(0, -12), lean=.05 * s, f1=(-3, -3 - 3.4 * s), f2=(3, -3 + 3.4 * s), h1=(-4, -24 + 3.6 * s), h2=(4, -24 - 3.6 * s), eb1=1, eb2=-1, kb1=1, kb2=-1, look=9)
def heave(t):                       # up with it, over with it
    return dict(hip=(-1 + 2 * t, -10 - S(t * PI)), lean=-.25 + .75 * t, f1=(-6, 0), f2=(4, 0), h1=(4 + 3 * t, -24 + 13 * t), h2=(6 + 3 * t, -21 + 13 * t), eb=1, face="!")
def bash(t):
    a = -2.2 + 2.9 * (1 - (1 - min(t / .4, 1)) ** 2) if t < .4 else .7 - 2.9 * ((t - .4) / .6)
    return dict(hip=(-1.5 + 1.2 * S(a), -10.4), lean=.12 + .28 * (a + 2.2) / 2.9, f1=(-6, 0), f2=(3.5, 0), h1=(1 + 5 * C(a), -15 + 5 * S(a)), h2=(2 + 6 * C(a), -15 + 6 * S(a)), eb=1,
                front=tool_at(a, "pick"), face="!" if .25 < t < .5 else "o")
def auger(t):
    """round and round: the bar turns about the shaft and he turns with it"""
    a = t * TAU; k = C(a); q = S(a)
    def tool(pen, v):
        pen.line([(0, 0), (0, -13)], 2.2); pen.line([(-10 * k, -13 + 1.6 * q), (10 * k, -13 - 1.6 * q)], 2.6)
        for e in (-1, 1): pen.dot(e * 10 * k, -13 + e * -1.6 * q, 1.7)
    return dict(hip=(-2.5 * k, -9.6 + .8 * abs(q)), lean=.22 * k, nod=.1 * q, f1=(-4 - 2 * k, -1.6 * max(0, q)), f2=(4 - 2 * k, -1.6 * max(0, -q)), h1=(-9 * k, -13 + 1.6 * q), h2=(9 * k, -13 - 1.6 * q),
                eb1=1 if k > 0 else -1, eb2=-1 if k > 0 else 1, look=2.6 * k, mid=tool, face="!" if abs(k) < .4 else "o")
def splat(t):
    if t < .25:
        k = t / .25
        return dict(sq=(1.5 - .5 * k, .35 + .65 * k), hip=(0, -7 - 2 * k), f1=(-7, 0), f2=(7, 0), h1=(-9, -4), h2=(9, -4), kb1=1, face="x")
    u = (t - .25) / .75
    return dict(hip=(-1, -2.4), lean=-.12 + .2 * S(u * TAU), nod=.2 * S(u * TAU + 1), f1=(8, 0), f2=(10, -.6), h1=(-6, -1), h2=(-2, -.5), kb=-1, eb=-1, face="x", front=stars(u))
def flee(t):
    f1, f2 = legs(t, 8.5, 6); s = S(t * TAU * 2)
    return dict(hip=(0, -11.5 + 1.2 * s), lean=.26, nod=-.2, f1=f1, f2=f2, h1=(-5, -26 + 2 * s), h2=(6, -25 - 2 * s), eb1=1, eb2=-1, front=both(shorts, flag_at(t)), face="!")
def tumble(t):
    return dict(rot=t * TAU, hip=(-1, -11), lean=.5, nod=.5, f1=(4, -8), f2=(6, -5), h1=(5, -9), h2=(7, -12), kb=-1, eb=1, face="!" if t < .5 else "^")
def cheer(t):
    s = abs(S(t * TAU))
    return dict(hip=(0, -11 - 4 * s), f1=(-3, -4 * s), f2=(3, -4 * s), h1=(-7, -28 - 3 * s), h2=(7, -28 - 3 * s), eb1=1, eb2=-1, face="^")
def splash(t):
    s = S(t * TAU)
    return dict(hip=(0, -5 + s), lean=.15 * s, f1=(-3, 2), f2=(3, 2), h1=(-7 - s, -20 + 4 * s), h2=(7 - s, -20 - 4 * s), eb1=1, eb2=-1, face="!")
def squash(t):
    if t < .5: return dict(sq=(1.9, .16), hip=(0, -11), f1=(-5, 0), f2=(5, 0), h1=(-8, -18), h2=(8, -18), eb1=1, eb2=-1, face="x")
    k = (t - .5) * 2; w = S(k * TAU * 1.5) * (1 - k) * .3
    return dict(sq=(1.9 - .9 * k - w, .16 + .84 * k + w), hip=(0, -11), f1=(-4, 0), f2=(4, 0), h1=(-7, -14), h2=(7, -14), eb1=1, eb2=-1, face="x")
def bow(k, t=0):                    # a slingshot, big enough for a water balloon; k: drawn
    def f(pen, v):
        h = v["h2"]; pen.line([(h[0], h[1] + 3), (h[0], h[1] - 3)], 2)
        pen.line([(h[0] - 1.4, h[1] - 10), (h[0], h[1] - 3), (h[0] + 3.4, h[1] - 9)], 1.9)
        p = (v["h1"][0], v["h1"][1] - 5) if k else (h[0] - 1.6, h[1] - 5)
        for e in ((h[0] - 1.4, h[1] - 9.6), (h[0] + 3.4, h[1] - 8.6)): pen.line([e, p], .9)
        if k: balloon(pen, p[0] + 1, p[1], 3.8)
    return f
def archer_idle(t):
    s = S(t * TAU)
    return dict(hip=(0, -10.8 + .3 * s), lean=.03, nod=.06 * s, f1=(-4, 0), f2=(3, 0), h1=(-2, -11), h2=(5, -12 + .3 * s), eb=1, front=bow(0))
def archer_draw(t):
    k = min(1, t * 1.3)
    return dict(hip=(0, -10.6), lean=-.06 * k, f1=(-5, 0), f2=(4, 0), h1=(6 - 9 * k, -18), h2=(8, -18), eb=-1, eb1=-1, front=bow(1))
def lever(t):
    a = -1.4 + 1.6 * t
    return dict(hip=(-1, -10.5), lean=.1 + .3 * t, f1=(-5, 0), f2=(3, 0), h1=(3 + 3 * C(a), -13 + 5 * S(a)), h2=(4 + 3 * C(a), -13 + 5 * S(a)), eb=1, face="^")
def idle(t):
    s = S(t * TAU)
    return dict(hip=(0, -11 + .3 * s), nod=.08 * s, f1=(-2.5, 0), f2=(2.5, 0), h1=(-3.6, -11), h2=(3.6, -11), eb1=-1, eb2=1)

def sack(x, y, r=4.4):
    def f(pen, v):
        h = v["h2"]; pen.dot(h[0] + x, h[1] + y, r); pen.dot(h[0] + x - 1.6, h[1] + y + 1.8, r * .8)
        pen.line([(h[0] + x + r * .5, h[1] + y - r * .8), h], 1.6)
        for a, b in ((-2, -1), (1, 1.2), (-1.4, 2.6)): pen.dot(h[0] + x + a, h[1] + y + b, .7, v["edge"], False)
    return f
def walk_sack(t):                   # bent under it
    return walk(t, lean=.42, nod=-.3, h1=(1, -12), h2=(4.5, -19 + .5 * S(2 * t * TAU)), mid=sack(-8.5, .5))
def swing(t):                       # a hook on a rope, round and round overhead
    a = t * TAU
    def f(pen, v):
        h = v["h2"]; e = (h[0] + C(a) * 8, h[1] - 3 + S(a) * 3.2); pen.line([h, e], 1.2)
        pen.line([e, (e[0] + 2.4 * C(a), e[1] - 2), (e[0] + 3.6 * C(a), e[1] + 1)], 1.6)
        g = v["h1"]
        for r in (3.4, 1.8): pen.line([(g[0] + C(b * TAU / 10) * r, g[1] + 2 + S(b * TAU / 10) * r) for b in range(11)], 1.2)
    return dict(hip=(-.5 + .6 * C(a), -11), lean=-.12 + .05 * S(a), nod=-.3, f1=(-5, 0), f2=(4, 0), h1=(-5, -10), h2=(4 + C(a), -26 + .7 * S(a)), eb1=-1, eb2=-1, front=f)
def scoop(t):
    k = S(t * PI)
    return dict(hip=(-2.5, -9.5 + 2 * k), lean=.35 + .75 * k, nod=-.25 * k, f1=(-5, 0), f2=(2.5, 0), h1=(6, -9 + 6 * k), h2=(8, -8 + 5 * k), eb=1)
def sit(t):                         # on the ground, hands to the fire
    s = S(t * TAU)
    return dict(hip=(-2, -2.6), lean=.14 + .03 * s, nod=.05 * s, f1=(4.4, 0), f2=(6.4, 0), h1=(5.4, -7.6 + .5 * s), h2=(7, -8.4 - .5 * s), kb=-1, eb=1, face="^" if t < .5 else "o")
def low(p, dy):                     # the whole pose this much further down
    q = dict(p)
    for k in ("hip", "f1", "f2", "h1", "h2"): q[k] = (p[k][0], p[k][1] + dy)
    return q
def nap(t):                         # flat out, one z at a time
    s = S(t * TAU)
    return dict(hip=(1, -1.2 + .2 * s), lean=-1.5, nod=-.05, f1=(11.5, .4), f2=(12.6, .6), h1=(-2, -3.4 + .4 * s), h2=(0, -3.2 + .4 * s), kb=1, eb=-1, look=0, zed=t)
def guard(t):                       # tossing one up and catching it
    s = S(t * TAU); up = max(0, S(t * TAU)) * 9
    def f(pen, v): h = v["h2"]; balloon(pen, h[0] + .6, h[1] - 4.4 - up, 4, .12 * C(t * TAU * 2))
    return dict(hip=(0, -11 + .3 * s), nod=-.1 * max(0, s), look=1.5, f1=(-3.4, 0), f2=(3.4, 0), h1=(-3.6, -11), h2=(6.4, -13 - .8 * s), eb1=-1, eb2=1, front=f)
def walk_ball(t): return walk(t, h2=(7.5, -13.5 + .8 * S(2 * t * TAU)), h1=(-1, -12), front=ball_at(), look=1.8)
def run_ball(t): return run(t, h2=(9, -14.5 + S(2 * t * TAU)), front=ball_at(dx=.8))
def throw(t):                       # wind up, let go (a third of the way through), follow through
    if t < .32:
        k = t / .32; return dict(hip=(-1 - 1.4 * k, -10.6), lean=-.1 - .22 * k, nod=.1, f1=(-6, 0), f2=(4, -2.4 * k), h1=(6, -15), h2=(-2 - 5 * k, -21 - 2 * k), eb1=1, eb2=-1, front=ball_at(dx=-.6, dy=-4))
    k = min(1, (t - .32) / .3); r = max(0, (t - .7) / .3)
    return dict(hip=(-2 + 3.4 * k - 1.4 * r, -10.4), lean=-.3 + .75 * k - .4 * r, nod=-.1, f1=(-6, 0), f2=(4.5, 0), h1=(-1, -11), h2=(-4 + 12 * k - 4 * r, -24 + 9 * k + 2 * r), eb1=-1, eb2=1, face="!" if k < 1 else "^")
def drops(t, n=7, wide=9):
    def f(pen, v):
        for i in range(n):
            q = (t + i * .37) % 1; pen.dot(-wide + (i * 5.3) % (2 * wide), -25 + (i * 3.1) % 7 + q * 22, 1.1, WATER, False)
        pen.poly([(-9, .4), (-4, -1.2), (5, -1), (10, .6), (3, 1.4), (-5, 1.4)], WATER, False)
    return f
def soaked(t):                      # wet through, holding his arms away from himself
    s = S(t * TAU * 2)
    return dict(hip=(0, -10.6), lean=.05, nod=.18 + .12 * s, f1=(-3.4, 0), f2=(3.4, 0), h1=(-7.4, -12 + .5 * s), h2=(7.4, -12 - .5 * s), eb1=-1, eb2=1, face="!", back=drops(t), look=.6)
def hop(t):                         # tied up, off to join the others
    s = S(t * PI)
    return dict(hip=(0, -10.4 - 5.5 * s), lean=.1 + .1 * s, nod=.1, f1=(-1 - 2 * s, -4.5 * s), f2=(1.4 - 2 * s, -4.5 * s), h1=(-1.6, -13 - 5 * s), h2=(1.6, -13 - 5 * s), eb1=-1, eb2=1, front=ropes(), face="!")
def tied(t):                        # on the ground, going nowhere
    s = S(t * TAU)
    return dict(hip=(-1, -1.2), lean=-.05 + .1 * s, nod=.16 - .1 * s, f1=(7.6, .4), f2=(9.4, .5), h1=(-2.4, -4.6), h2=(1.2, -4.4), kb=-1, eb1=-1, eb2=1, front=ropes(), look=1.4 * C(t * TAU), face="o")
def rope_up(t):                     # hand over hand, walking up the wall
    s = S(t * TAU)
    return dict(hip=(-3.4, -9.5 - .5 * abs(s)), lean=-.34 + .04 * s, nod=-.1, f1=(5.4, -5 - 2.6 * s), f2=(5.4, -5 + 2.6 * s), h1=(0, -20 + 4 * s), h2=(0, -20 - 4 * s), eb1=1, eb2=1, kb=-1, face="!" if t < .5 else "o")
def lying(k, **p):                  # flat on his stomach, propped on his elbows: they and his knees are on the ground
    return dict(dict(hip=(-7, -.9), lean=1.22, nod=-.98 + k, f1=(-18.7, .4), f2=(-18.6, .8), toe1=(-1.3, .4), toe2=(-1.3, .4), h1=(4.8, -5.4), h2=(6, -4.9), kb=1, kb2=-1, eb1=1, eb2=1), **p)
def look(t):                        # binoculars up
    a = .22 * S(t * TAU)
    def eyes(pen, v):
        x, y = v["head"][0] + 3, v["head"][1] - .8; dx, dy = C(a), S(a) * .6
        pen.line([(x + .6, y), (x + 3, y)], 1.6)
        for q in (-1.7, 1.7): pen.line([(x + 2.6, y + q), (x + 2.6 + 6 * dx, y + q + 6 * dy)], 2.7)
        for q in (-1.7, 1.7): pen.dot(x + 2.8 + 6.4 * dx, y + q + 6.4 * dy, 1.3, FIRE3)
    return lying(a * .3, front=eyes, look=6)
def wait(t):                        # nothing to look through: forearms on the ground, he watches the other one and waggles a foot
    s = S(t * TAU); a = .15 + 1.25 * max(0, s)
    return lying(.12 * s, f2=(-12.8 - LEG * C(a), .7 - LEG * S(a)), toe2=(-2 * S(a) - 1.3 * C(a), .4 * C(a) - .5 * S(a)), h1=(5.4, .5), h2=(7.2, .8))
def untie(t):                       # down on one knee: tugging at a knot, first with this hand, then with that
    s = S(t * TAU)
    def rope(pen, v):
        a, b = v["h1"], v["h2"]; pen.line([(12, -3.4), (8.6, -4.6 + .5 * s), a], 1.5, FIRE2); pen.line([(8.6, -4.6 + .5 * s), b, (b[0] - 1.6, b[1] + 3)], 1.5, FIRE2)
    return dict(hip=(-3, -6.2), lean=.42 - .06 * s, nod=.12, f1=(-9, .4), f2=(2.4, .2), h1=(5.6 + 1.4 * s, -7.4 - 1.8 * s), h2=(5.6 - 1.4 * s, -7.4 + 1.8 * s), kb=-1, eb1=1, eb2=1, mid=rope, look=1.8, face="!" if s > .6 else "o")
def signal(t):                      # up on one knee, beckoning behind him
    s = S(t * TAU)
    return dict(hip=(-1, -6.2), lean=-.08, nod=-.05, look=-1.2, f1=(-7, .4), f2=(4, .2), h1=(-6.5 - 3 * s, -19.2 - 2.4 * C(t * TAU)), h2=(4.4, -7.6), kb=-1, eb1=1, eb2=1, face="^")

def run(t, **k):                    # flat out: long stride, both feet off the ground, arms pumping
    f1, f2 = legs(t, 9.5, 6.5); s = C(t * TAU)
    return dict(dict(hip=(0, -11.6 - 1.5 * abs(S(2 * t * TAU))), lean=.36, nod=-.16, f1=f1, f2=f2,
                h1=(3 - 6.5 * s, -14 - 3 * max(0, -s)), h2=(3 + 6.5 * s, -14 - 3 * max(0, s)), eb=1), **k)
def run_torch(t): return run(t, h2=(8, -18 + S(2 * t * TAU)), mid=torch_at(t, dx=-1, dy=-8))
def run_bow(t): return run(t, h2=(7.5, -13 + S(2 * t * TAU)), front=bow(0))
def run_shield(t): return run(t, lean=.28, h1=(4, -13), h2=(7, -13 + S(2 * t * TAU)), front=shield(1.5, 0, .05 * S(2 * t * TAU)))
def run_hook(t):                    # the coil over one arm
    def f(pen, v): w = dict(v); w["h2"] = (v["h2"][0], v["h2"][1] + 2); coil(pen, w)
    return run(t, h2=(6, -13 + S(2 * t * TAU)), front=f)
def hang(t):                        # hand over hand along a rope 28 above his feet, legs swinging
    s = S(t * TAU); a = 2.4 * C(t * TAU); u = lambda q: -28 - 1.6 * max(0, q)
    return dict(arm=5.9, hip=(-.6 * s, -9.4), lean=.03 + .06 * s, nod=.3, f1=(-3.4 - 2.4 * s, .6), f2=(1.4 - 2.8 * s, -.4), h1=(5.6 + a, u(s)), h2=(-5.6 - a, u(-s)), eb1=1, eb2=-1, kb=-1, face="!" if s > .5 else "o")
def shoo(t):                        # one hand on the rope, the other after a bat
    s = S(t * TAU); c = C(t * TAU)
    return dict(arm=5.9, hip=(.8 * s, -9.4), lean=-.14 + .08 * s, nod=.35 + .2 * s, f1=(-4.4 + 2 * s, .4), f2=(3.4 - 2.4 * s, -1), h1=(-5.4, -28), h2=(9.4 + .6 * s, -19 - 6.5 * c), eb1=-1, eb2=1, kb=-1, look=1.6, face="!")
def harpoon(t):                     # at the gun on its post: sights along it, and is pushed back
    i = round(t * 6); k = (0, .5, 1, 1, -1.6, .2)[i % 6]
    return dict(hip=(-10 + .5 * k, -10.8), lean=.12 + .12 * k, nod=-.06, f1=(-15, 0), f2=(-7, 0), h1=(-4.4 + (2 if k < 0 else 0) * k, -18), h2=(-2.4 + (2 if k < 0 else 0) * k, -21), eb=1, eb1=1, face="!" if k < 0 else "o")
ANIMS = [("WALK", 12, walk), ("WTORCH", 12, walk_torch), ("WBALL", 12, walk_ball), ("CLIMB", 8, climb), ("FALL", 6, fall), ("RAPPEL", 12, rappel), ("SLIDE", 8, slide),
         ("WSHIELD", 12, walk_shield), ("WSHUP", 12, walk_shield_up), ("WBOW", 12, walk_bow), ("NAIL", 8, nail), ("WLADDER", 12, walk_ladder), ("RUNGS", 8, rungs), ("HEAVE", 6, heave), ("BASH", 10, bash), ("AUGER", 16, auger), ("SPLAT", 16, splat), ("FLEE", 10, flee),
         ("TUMBLE", 12, tumble), ("SOAKED", 10, soaked), ("CHEER", 8, cheer), ("SPLASH", 8, splash),
         ("SQUASH", 12, squash), ("AIDLE", 6, archer_idle), ("ADRAW", 6, archer_draw), ("LEVER", 6, lever), ("IDLE", 8, idle),
         ("WSACK", 12, walk_sack), ("SWING", 8, swing), ("GUARD", 8, guard), ("SCOOP", 8, scoop), ("SIT", 8, sit), ("NAP", 8, nap),
         ("RUN", 10, run), ("RBALL", 10, run_ball), ("RTORCH", 10, run_torch), ("RBOW", 10, run_bow), ("RSHIELD", 10, run_shield), ("RHOOK", 10, run_hook), ("LOOK", 10, look), ("SIGNAL", 8, signal),
         ("THROW", 8, throw), ("HOP", 10, hop), ("TIED", 8, tied), ("ROPEUP", 8, rope_up), ("WAIT", 8, wait), ("UNTIE", 8, untie), ("HANG", 12, hang), ("SHOO", 8, shoo), ("HARP", 6, harpoon), ("WFORK", 10, walk_fork)]
