#!/usr/bin/env python3
"""The rules of the flags, tried one by one in v32sim on level 2: no jobs, raiders put by hand."""
import os, subprocess, sys, tempfile, shutil
import check
LUA = '''
function tick(n) for i = 1, n do sim_tick() end end
function flag_tests()
    level_start(2, 0); n_out = LV.n; n_field = 9; gt = 100
    -- 1 a rival takes ours and makes off, 2 he is stopped: it stays where he fell
    local r = unit_new(1, home_x + 40, 240, -1, 1); n_rivals = 1
    tick(100); T1 = FL[1].st * 10 + (r.d + 1)
    local a = unit_new(0, r.x + 60, 240, -1, 1)
    tick(80); T2 = FL[1].st; local lx = FL[1].x
    tick(200); T3 = FL[1].st; if FL[1].x ~= lx or FL[1].y ~= 240 then T3 = 99 end
    -- 4 one of ours picks it up and walks it back, 5 it is home and he is free
    local b = unit_new(0, lx - 60, 240, 1, 2)
    tick(100); T4 = FL[1].st * 10 + (b.d + 1)
    local n = 0
    while FL[1].st ~= F_BASE and n < 2000 do tick(1); n = n + 1 end
    T5 = FL[1].st * 10 + (b.x - home_x < 5 and home_x - b.x < 5 and 1 or 0)
    -- 6 the one walking it back can be stopped too
    b.on = 0
    FL[1].st = F_LYING; FL[1].x = 250; FL[1].y = 240
    b = unit_new(0, 230, 240, 1, 3); tick(45); T6 = FL[1].st * 10
    r = unit_new(1, b.x - 50, 240, 1, 2); n_rivals = 1; tick(90); T6 = T6 + FL[1].st
    tick(200)
    -- 7 a flag lost in the moat drifts to the bank and stands there
    FL[2].st = F_LYING; FL[2].x = 412; FL[2].y = 200
    tick(300); T7 = FL[2].x; if FL[2].st ~= F_LYING or FL[2].y ~= 240 then T7 = -1 end
    -- 8 a rival carries their own home again
    r = unit_new(1, FL[2].x - 40, 240, 1, 3); n_rivals = 1; if T7 > 480 then r.x = FL[2].x + 40; r.d = -1 end
    tick(57); T8 = FL[2].st * 10 + FL[2].u - r.i
    -- 9 theirs at our door wins, 10 ours at theirs loses
    r.on = 0; flag_home(2); flag_home(1); taken = 0; over = 0
    b = unit_new(0, 120, 240, -1, 4); flag_take(2, b.i); tick(200); T9 = over
    level_start(2, 0); n_out = LV.n; n_field = 9; gt = 100
    r = unit_new(1, keep_x - 60, 240, 1, 1); n_rivals = 1; flag_take(1, r.i); tick(200); T10 = over * 10 + why
    test_end()
end
T1, T2, T3, T4, T5, T6, T7, T8, T9, T10 = 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
'''
WANT = [("a rival takes our flag and turns for home", {12}), ("he is stopped and drops it", {2}), ("it stays where it fell", {2}),
        ("one of ours picks it up and heads back", {10}), ("it is back at its base", {1}), ("he can be stopped on the way", {12}),
        ("a flag in the moat reaches a bank", {372, 492}), ("a rival takes theirs back towards their keep", {10}), ("their flag at our door wins", {1}), ("our flag at their door loses", {21})]
d = tempfile.mkdtemp(prefix="flags_")
try:
    cart = check.build(d, "TEST_LEVEL = 1\nTEST_PLAIN = 1\nTEST_SHOW = 0\nTEST_TRACE = 0\n",
                       main=lambda t: t.replace("function init()", LUA + "\nfunction init()").replace("        test_run()", "        flag_tests()"))
    names = ["T%d" % i for i in range(1, 11)]
    cmd = ["v32sim"] + (["-B", check.BIOS] if check.BIOS else []) + ["-r", "-q", "--turbo", "--max-frames=20000"] + ["--dump=1@0x%x" % check.addr(d, v) for v in names] + [cart]
    out = check.run(cmd, stdin=subprocess.DEVNULL); v = [int(x) for x in out.split() if x.lstrip("-").isdigit()][-10:]
    bad = 0
    for (what, want), got in zip(WANT, v): ok = got in want; bad += not ok; print("ok  " if ok else "BAD ", what, "" if ok else (got, want))
    sys.exit(bad > 0)
finally: shutil.rmtree(d)
