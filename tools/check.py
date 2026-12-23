#!/usr/bin/env python3
"""Plays every level in v32sim and says whether it can be won.

  check.py               every level's solution: must be won, with the gold count
  check.py 4 7           only these
  check.py --plain       no jobs at all: must NOT be won (or there is no puzzle)
  check.py --opt         the same through v32opt
"""
import os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import levels as LV

ROOT = os.path.abspath(LV.ROOT)
BIOS = os.environ.get("BIOS")
NAMES = ["R_IN", "R_LOST", "R_RIVALS", "R_OVER", "R_TICKS", "R_WHY"]
WHY = {0: "", 1: "rivals got in", 2: "out of time", 3: "too few left"}

def run(cmd, **k):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **k)
    if p.returncode and "v32sim" not in cmd[0]: sys.exit("%s\n%s" % (" ".join(cmd), p.stdout))
    return p.stdout

def build(d, cfg, opt=False):
    os.makedirs(d + "/src"); os.makedirs(d + "/obj")
    for f in os.listdir(ROOT + "/src"): shutil.copy(ROOT + "/src/" + f, d + "/src/" + f)
    shutil.copy(ROOT + "/RAIDERS.lua", d)
    for f in ("assets", "music"): os.symlink(ROOT + "/" + f, d + "/" + f)
    open(d + "/src/test_cfg.lua", "w").write(cfg)
    run(["v32lua", "--no-build-scripts", "-o", "obj/RAIDERS.asm", "RAIDERS.lua"], cwd=d)
    for f in os.listdir(ROOT + "/obj"):
        if f.endswith(".vtex"): os.symlink(ROOT + "/obj/" + f, d + "/obj/" + f)
    n = "RAIDERS"
    if opt: n = "RAIDERSOpt"; run(["v32opt", "-L", "lua", "-O3", "-o", "obj/RAIDERSOpt.asm", "obj/RAIDERS.asm"], cwd=d)
    run([os.environ.get("ASSEMBLE", "assemble"), "obj/%s.asm" % n, "-o", "obj/%s.vbin" % n], cwd=d)
    run([os.environ.get("PACKROM", "packrom"), "obj/%s.xml" % n, "-o", "t.v32"], cwd=d)
    return d + "/t.v32"

def addr(d, name):
    return int(re.search(r'%define\s+var_' + name + r'\s+(0x\w+)', open(d + '/obj/RAIDERS.asm').read()).group(1), 16)

def play(a):
    n, plain, opt = a
    d = tempfile.mkdtemp(prefix="raiders%d_" % n)
    try:
        cart = build(d, "TEST_LEVEL = %d\nTEST_PLAIN = %d\nTEST_SHOW = 0\n" % (n, plain), opt)
        cmd = ["v32sim"] + (["-B", BIOS] if BIOS else []) + ["-r", "-q", "--turbo", "--max-frames=40000"] + ["--dump=1@0x%x" % addr(d, v) for v in NAMES] + [cart]
        out = run(cmd, stdin=subprocess.DEVNULL)
        v = [int(x) for x in out.split() if x.lstrip("-").isdigit()][-6:]
        return n, v, out
    finally: shutil.rmtree(d)

if __name__ == "__main__":
    pick = [int(a) for a in sys.argv[1:] if a.isdigit()] or range(1, len(LV.L) + 1)
    plain = int("--plain" in sys.argv); bad = 0
    with ThreadPoolExecutor(2) as ex:
        for n, v, out in ex.map(play, [(n, plain, "--opt" in sys.argv) for n in pick]):
            l = LV.L[n - 1]
            if len(v) < 6: print(n, l.name, "no result:", out[-400:]); bad += 1; continue
            won = v[3] == 1
            ok = (won and v[0] >= l.gold) if not plain else not won
            bad += not ok
            print("%-4s %2d %-18s %-4s in %2d of %2d (quota %d, gold %d)  rivals in %d  %3d s  %s" % ("ok" if ok else "BAD", n, l.name, "won" if won else "lost", v[0], l.n, l.quota, l.gold, v[2], v[4] // 60, WHY[v[5]]), flush=True)
    print("all good" if not bad else "%d not as wanted" % bad); sys.exit(bad > 0)
