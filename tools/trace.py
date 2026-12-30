#!/usr/bin/env python3
"""Plays one level's solution and shows where everybody went, for tuning levels.

  trace.py 17 [out.png] [--plain] [--quiet]

Prints every raider's changes of state (tick: state x,y; F has the flag) and draws the
paths over the level: ours in blues, rivals in reds, with the tick at every 5 seconds.
"""
import os, shutil, struct, subprocess, sys, tempfile
import cairocffi as cairo
import levels as LV, check
ST = "? walk climb fall idle POST BOW throw ladder pick auger build scoop chop prone fight loaded flung tower splat soaked squash splash blown hop".split()
COL = {0: None, 1: (.72, .55, .35), 2: (.45, .45, .47), 3: (.86, .62, .2), 4: (.86, .62, .2), 5: (.3, .5, .8), 6: (.86, .62, .2), 7: (.8, .3, .2), 8: (.2, .2, .2)}
OB = {1: "CATA", 2: "ARCH", 3: "KEG", 4: "LOB", 5: "LEVER", 6: "lamp"}

def main():
    arg = [a for a in sys.argv[1:] if not a.startswith("--")]; n = int(arg[0]); out = arg[1] if len(arg) > 1 else "/tmp/trace.png"
    LV.main(); l = LV.L[n - 1]
    d = tempfile.mkdtemp(prefix="trace")
    cart = check.build(d, "TEST_LEVEL = %d\nTEST_PLAIN = %d\nTEST_SHOW = 0\nTEST_TRACE = 1\n" % (n, "--plain" in sys.argv))
    card = d + "/t.memc"
    with open(card, "wb") as f: f.write(b"V32-MEMC" + bytes(4 * 256 * 1024))
    r = subprocess.run(["v32sim", "-B", check.BIOS, "-r", "-q", "--turbo", "--max-frames=7000", "-M", card] + ["--dump=1@0x%x" % check.addr(d, v) for v in check.NAMES] + [cart], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout
    v = [int(x) for x in r.split() if x.lstrip("-").isdigit()][-6:]
    w = memoryview(open(card, "rb").read()); w = struct.unpack("<%di" % (len(w) // 4), w)
    k = next(i for i in range(80) if w[i] and w[i] % 12 == 0 and w[i] < 9000 and w[i + 1] > 1000000)
    P, J, last = {}, {}, 0
    while k + 2 < len(w) and w[k] >= last and w[k] % 12 == 0 and w[k]:
        t, a, b = w[k:k + 3]; last = t; k += 3
        J[(a // 100000 % 10, a // 1000000)] = a % 100; P.setdefault((a // 100000 % 10, a // 1000000), []).append((t, a // 1000 % 100, a // 100 % 10, b // 1000, b % 1000))
    S = 1.5 if l.W == LV.W else 1; s = cairo.ImageSurface(cairo.FORMAT_RGB24, int(l.W * 8 * S), int(330 * S)); c = cairo.Context(s); c.scale(S, S)
    c.set_source_rgb(.96, .94, .9); c.paint()
    for r_ in range(40):
        for q in range(l.W):
            if COL[l.g[r_][q]]: c.set_source_rgb(*COL[l.g[r_][q]]); c.rectangle(q * 8, r_ * 8, 7.6, 7.6); c.fill()
    c.set_font_size(9)
    def word(x, y, t, col=(0, 0, 0)): c.set_source_rgb(*col); c.move_to(x, y); c.show_text(t)
    for q in range(0, l.W, 10): word(q * 8, 328, str(q))
    for q in range(0, 40, 5): word(0, q * 8 + 8, str(q))
    for nm, p in (("HOME", l.home), ("KEEP", l.keep), ("BACK", l.back), ("SALLY", l.sally), ("HOME2", l.home2), ("SALLY2", l.sally2), ("POST", l.post)):
        if p: word(p[0] - 10, p[1] - 30 - 8 * (nm > "K"), nm, (.6, 0, .6)); c.rectangle(p[0] - 5, p[1] - 20, 10, 20); c.stroke()
    for o in l.obj: word(o[1] - 10, o[2] - 24, OB[o[0]], (0, .4, 0)); c.rectangle(o[1] - 3, o[2] - 12, 6, 12); c.fill()
    for (tm, u), p in sorted(P.items()):
        h = (u * .381) % 1; col = (.1 + .3 * h, .2 + .5 * (1 - h), 1 - .4 * h) if tm == 0 else (1 - .3 * h, .1 + .4 * h, .1)
        c.set_source_rgb(*col); c.set_line_width(1.2)
        for i, (t, st, f, x, y) in enumerate(p): (c.line_to if i else c.move_to)(x + u % 5 - 2, y - 4 - u % 7)
        c.stroke()
        for t, st, f, x, y in p:
            if t % 600 == 0 and u % 3 == 1: word(x, y - 14 - u % 4 * 6, "%d" % (t // 60), col)
        line, was = [], None
        for t, st, f, x, y in p:
            if (st, f) != was: line.append("%d:%s%s %d,%d" % (t, ST[st] if st < len(ST) else st, "F" if f else "", x, y)); was = (st, f)
        t, st, f, x, y = p[-1]
        if "--quiet" not in sys.argv: print("OT"[tm] + str(u), ("" if tm else LV.JOBS[J[(tm, u)] - 1]), "in %d" % p[0][0], " ".join(w for w in line if not any(k in w for k in ("walk", "idle", "climb", "scoop", "prone")) or "F" in w)[:150], "| last %d:%d,%d" % (t, x, y))
    s.write_to_png(out); shutil.rmtree(d)
    if len(v) == 6: print("%s: %s, standing %d of %d (%d, %d), lost %d, rivals out %d, took flag %d, %d ticks %s" % (l.name, "won" if v[3] == 1 else "LOST", v[0], l.n, l.quota, l.gold, v[1], 0, v[2], v[4], check.WHY[v[5]]))
    else: print("no result", r[-300:])

if __name__ == "__main__": main()
