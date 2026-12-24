#!/usr/bin/env python3
"""The rules of shields, archers and barricades, tried one by one in v32sim on open ground."""
import subprocess, sys, tempfile, shutil
import check
LUA = '''
function tick(n) for i = 1, n do sim_tick() end end
function fresh() level_start(1, 0); n_out = LV.n; n_field = 9; gt = 100; synth.stop() end
function man(team, x, d) local u = unit_new(team, x, 240, d, 1); if team == 1 then n_rivals = n_rivals + 1 end; return u end
function flat(x, d, team) shot_air = 0; loose(x, 240, d, team) end
function high(x, u, team, t)                   -- an arrow that comes down on u in t ticks
    for i = 1, MAXA do
        local a = A[i]
        if a.on == 0 then
            a.on = 1; a.team = team; a.air = 1; a.d = 1; a.vx = 0
            a.vy = 40; a.px = (u.x + u.d * 2 * t // 3) * 16; a.py = (u.y - 28) * 16 - (40 * t + 3 * t * (t + 1) // 2)
            break
        end
    end
end
function alive(u) if u.on == 1 and u.st < S_LOST then return 1 end return 0 end
function shielded(x) fresh(); local u = man(0, x, 1); job_left[J_SHIELD] = 1; give_job(u, J_SHIELD); return u end
function job_tests()
    local u = shielded(150); flat(300, -1, 1); tick(60); T1 = alive(u)
    u = shielded(150); high(0, u, 1, 34); tick(20); T2 = u.guard * 10; tick(40); T2 = T2 + alive(u)
    u = shielded(150); high(0, u, 1, 30); flat(u.x + 165, -1, 1); tick(70); T3 = alive(u)
    u = shielded(150); high(0, u, 1, 30); tick(45); flat(u.x + 185, -1, 1); tick(70); T4 = alive(u)
    u = shielded(150); B[1].on = 1; B[1].t = 0; B[1].vx = 0; B[1].vy = 30; B[1].px = 170 * 16; B[1].py = 60 * 16; tick(90); T5 = alive(u)
    u = shielded(150); local r = man(1, 200, -1); r.fork = 2; tick(60); T6 = alive(u) * 100 + alive(r) * 10 + (r.d + 1)
    u = shielded(150); r = man(1, 140, 1); r.fork = 2; u.st = S_WALK; r.x = u.x - 9; tick(6); T7 = alive(u)
    fresh(); u = man(0, 150, 1); job_left[J_FENCE] = 1; give_job(u, J_FENCE); tick(70); r = man(1, 260, -1); tick(175); T8 = r.st
    tick(220); T8 = T8 * 10; if cell(19, 29) == AIR then T8 = T8 + 1 end
    fresh(); u = man(0, 150, 1); job_left[J_FENCE] = 1; give_job(u, J_FENCE); tick(70); u.on = 0
    u = man(0, 90, 1); job_left[J_BOW] = 1; give_job(u, J_BOW); r = man(1, 260, -1); r.shield = 1; tick(420); T9 = alive(r) * 10 + alive(u)
    fresh(); u = man(0, 150, 1); job_left[J_HALT] = 1; give_job(u, J_HALT); local f = man(0, 100, 1); tick(120); T10 = (f.d + 1) * 10 + u.st
    fresh(); u = man(0, 150, 1); job_left[J_BOW] = 1; give_job(u, J_BOW); tick(5); give_job(u, J_BOW); T11 = u.st * 100 + job_left[J_BOW]; tick(5); give_job(u, J_BOW); T11 = T11 + (u.st == S_BOW and 10 or 0) + job_left[J_BOW]
    test_end()
end
T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11 = 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
'''
WANT = [("a shield stops an arrow from the front", {1}), ("it goes up for one from above", {1}), ("one of each, together, is too much", {0}), ("one of each, apart, is not", {1}),
        ("it stops a boulder", {1}), ("it turns a pitchfork round", {112}), ("it does not help from behind", {0}), ("a barricade holds a rival up, for a while", {131}),
        ("an archer gets a shield bearer who is hacking", {1}), ("a halt turns friends round", {5}), ("an archer keeps his bow", {110})]
d = tempfile.mkdtemp(prefix="jobs_")
try:
    cart = check.build(d, "TEST_LEVEL = 1\nTEST_PLAIN = 1\nTEST_SHOW = 0\nTEST_TRACE = 0\n",
                       main=lambda t: t.replace("function init()", LUA + "\nfunction init()").replace("        test_run()", "        job_tests()"))
    names = ["T%d" % i for i in range(1, 12)]
    cmd = ["v32sim"] + (["-B", check.BIOS] if check.BIOS else []) + ["-r", "-q", "--turbo", "--max-frames=20000"] + ["--dump=1@0x%x" % check.addr(d, v) for v in names] + [cart]
    out = check.run(cmd, stdin=subprocess.DEVNULL); v = [int(x) for x in out.split() if x.lstrip("-").isdigit()][-11:]
    bad = 0
    for (what, want), got in zip(WANT, v): ok = got in want; bad += not ok; print("ok  " if ok else "BAD ", what, "" if ok else (got, want))
    sys.exit(bad > 0 or len(v) < 11)
finally: shutil.rmtree(d)
