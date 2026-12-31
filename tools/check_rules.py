#!/usr/bin/env python3
"""The rules of flags, fights, shields and orders, tried one by one in v32sim with men put by hand."""
import shutil, subprocess, sys, tempfile
import check
import levels as LV
LUA = '''
function tick(n) for i = 1, n do sim_tick(); if gt % 4 == 0 then system.wait() end end end
function fresh(n) level_start(n, 0); r_out = LV.rn; synth.stop(); tick(130) end
function man(team, x, plan)
    local d = 1
    if team == 1 then d = -1; n_rivals = n_rivals + 1 end
    local u = unit_new(team, x, 240, d, 1)
    u.plan = plan
    if team == 0 then men_home = men_home - 1 end
    return u
end
function bearer(x) fresh(8); local u = man(0, x, P_STAY); u.shield = 1; tick(8); return u end
function flat(x, d, team) shot_air = 0; loose(x, 240, d, team) end
function high(u, t)                            -- an arrow that comes down on u in t ticks
    for i = 1, MAXA do
        local a = A[i]
        if a.on == 0 then
            a.on = 1; a.team = 1; a.air = 1; a.d = 1; a.vx = 0
            a.vy = 40; a.px = u.x * 16; a.py = (u.y - 28) * 16 - (40 * t + 3 * t * (t + 1) // 2)
            break
        end
    end
end
function alive(u) if u.on == 1 and u.st < S_LOST then return 1 end return 0 end
function ours_out() local k = 0; for i = 1, MAXU do if U[i].on == 1 and U[i].team == 0 then k = k + 1 end end return k end
function rule_tests()
    fresh(8); men_home = 2                     -- nobody up on the roof
    local r = man(1, 260, P_RAID)
    for i = 1, 900 do tick(1); if FL[1].st == F_CARRIED and r.st == S_WALK then break end end
    tick(80); T[1] = FL[1].st
    local g = man(0, r.x + 50, P_STAY); g.pluck = 3; tick(120); T[2] = FL[1].st; local lx = FL[1].x
    g.on = 0; roster = 1; men_home = 3
    tick(200); T[3] = FL[1].st; if FL[1].x ~= lx then T[3] = 99 end
    order_give(J_CLAIM, lx, 226, 0); tick(900); T[4] = FL[1].st * 100 + ours_out()
    fresh(8); order_give(J_CLAIM, 900, 226, 0); tick(60); FL[2].st = F_LYING; FL[2].x = 700; r = man(1, 900, P_CHASE); tick(800); T[5] = FL[2].st
    local u = bearer(300); flat(465, -1, 1); tick(60); T[6] = alive(u)
    u = bearer(300); high(u, 34); tick(20); T[7] = u.guard * 10; tick(40); T[7] = T[7] + alive(u)
    u = bearer(300); high(u, 30); flat(u.x + 165, -1, 1); tick(70); T[8] = alive(u)
    u = bearer(300); r = man(1, 340, P_RAID); tick(300); T[9] = alive(u) * 10 + alive(r)
    r = man(1, 340, P_RAID); tick(200); T[10] = n_lost
    fresh(8); g = man(0, 300, P_STAY); g.pluck = 3; r = man(1, 340, P_RAID); r.pluck = 2; tick(150); T[11] = g.pluck * 10 + alive(r)
    fresh(8); for k = 1, 4 do set_cell(30, 30 - k, WALL) end r = man(1, 340, P_RAID); tick(200); T[12] = r.st * 10; tick(300); if cell(30, 29) == AIR then T[12] = T[12] + 1 end
    fresh(2); order_give(J_CLAIM, 0, 0, 0); tick(200); T[13] = LV.n - men_home + ORD[1].on * 10
    fresh(17); order_give(J_BOW, 300, 154, 0); tick(700); T[14] = job_left[J_BOW] * 10; recall(LU[1]); tick(600); T[14] = T[14] + job_left[J_BOW]
    fresh(1); order_give(J_DIG, 386, 226, 0); tick(5500); T[15] = LV.n - men_home; if stones > 12 then T[15] = 100 + T[15] end
    fresh(8); order_give(J_CLAIM, 900, 226, 0)
    local a, b, z = 0, 0, 0
    for i = 1, 800 do
        tick(1)
        for k = 1, nu do
            local v = LU[k]
            if v.st == S_PRONE and v.role == 1 and a == 0 and v.x > 180 then
                a = 1; z = k; flat(v.x + 120, -1, 1)
                r = man(1, v.x + 90, P_RAID)
            end
        end
        if a == 1 and i % 10 == 0 and T[17] == 0 and r.x < LU[z].x - 12 then T[17] = alive(LU[z]) * 10 + alive(r) end
    end
    fresh(8); order_give(J_CLAIM, 900, 226, 0); a = 0; b = 0
    for i = 1, 900 do
        tick(1)
        for k = 1, nu do
            local v = LU[k]
            if v.st == S_PRONE and v.at == 0 and v.t == 20 then if v.role == 1 then a = a + 1 else b = b + 1 end end
        end
    end
    T[16] = a * 10 + b
    fresh(8); r = man(1, 260, P_RAID); tick(700); T[18] = FL[1].st * 100 + n_lost * 10 + r_held
    fresh(8); order_give(J_CLAIM, 900, 226, 0); a = 0
    for i = 1, 4000 do tick(1); if n_lost > a then a = n_lost end; if grabbed > 0 then break end end
    T[19] = a * 10 + n_lost + FL[2].st * 100
    fresh(8); n_held = 2; n_lost = 2; men_home = men_home - 2; g = man(0, PR[2].x - 8, P_STAY); tick(100); T[20] = n_held * 100; tick(40); T[20] = T[20] + n_lost * 10 + n_held; tick(1500); T[21] = LV.n - men_home
    fresh(8); n_lost = LV.n; tick(2); T[22] = over * 10 + why
    fresh(8); r_held = 5; r = man(1, PR[1].x + 90, P_CHASE); FL[2].st = F_LYING; FL[2].x = PR[1].x - 60; FL[2].y = 240; tick(500); T[23] = r_held
    fresh(8); r_held = 5; r = man(1, PR[1].x + 40, P_RAID); tick(100); T[24] = r_held * 100
    tick(140); T[24] = T[24] + r_held; g = man(0, 500, P_STAY); FL[2].st = F_LYING; FL[2].x = 460; FL[2].y = 240; tick(700)
    T[24] = T[24] + alive(g) * 10 + FL[2].st * 1000
    fresh(8); r_held = 5; r = man(1, PR[1].x + 40, P_RAID); tick(60); g = man(0, PR[1].x - 30, P_STAY); g.pluck = 3; tick(260); T[30] = r_held
    fresh(8); g = man(0, 300, P_STAY); r = man(1, 340, P_CHASE); r.pluck = 2; taken = gt; tick(2); tick(200); T[28] = over * 100 + n_lost * 10; if g.st == S_IDLE then T[28] = T[28] + 1 end
    fresh(2); men_home = 2; g = man(0, 300, P_HOME); tick(1); order_give(J_LADDER, 432, 230, 0); tick(200); T[29] = g.ladder * 10 + g.role
    for i = 1, nu do if LU[i].ladder > 0 then T[29] = T[29] + 100; recall(LU[i]) end end play_t = 5; draw_world(); tick(2); draw_world(); T[29] = T[29] + 1000
    fresh(8); g = man(0, 500, P_HOME); order_give(J_GUARD, 560, 226, 0); tick(200); T[25] = LV.n - men_home; if g.plan == P_STAY and g.pluck == 3 then T[25] = T[25] + 10 end
    fresh(8); g = man(0, 500, P_HOME); g.spent = 1; order_give(J_GUARD, 560, 226, 0); tick(200); if g.plan == P_HOME then T[26] = 1 end
    fresh(8); g = man(0, 500, P_HOME); order_give(J_ATTACK, 900, 210, 0); tick(200); T[27] = ours_out() * 10 + g.role
    for k = 31, 32 do                          -- level 40 has them back, level 8 does not
        if k == 31 then fresh(40) else fresh(8) end
        r_held = 2; set_free(1); tick(2000); T[k] = r_back * 10 + r_out - LV.rn
    end
    fresh(35); gt = 90000; tick(3); T[33] = over
    level_start(34, 0); T[34] = n_held * 10 + men_home
    fresh(MEADOW); g = man(0, home_x + 60, P_HOME); flag_take(2, g.i); tick(200); T[35] = raid_n * 1000 + (n_all - LV.n) * 100 + (n_march - LV.rn) * 10 + over + FL[2].st
    free_on = 1; level_start(1, 0); T[36] = clock; for j = 1, NJOB do if supplied(j) then T[36] = T[36] + 1 end end
    stones = 0; order_give(J_WALL, 300, 226, 0); tick(900); if cell(37, 29) == WALL or cell(36, 29) == WALL or cell(38, 29) == WALL then T[36] = T[36] + 100 end free_on = 0
    fresh(8); n_held = 2; n_lost = 2; men_home = men_home - 2; g = man(0, PR[2].x - 8, P_STAY); tick(60); r = man(1, PR[2].x + 40, P_CHASE); r.pluck = 2; tick(260); T[37] = n_held
    fresh(8); men_home = 2; r_held = 5; r = man(1, 100, P_RAID); for i = 1, 900 do tick(1); if FL[1].st == F_CARRIED and r.st == S_WALK then break end end
    tick(200); T[38] = r_held * 10 + FL[1].st
    fresh(8); n_held = 2; n_lost = 2; men_home = men_home - 2; g = man(0, 700, P_HOME); flag_take(2, g.i); tick(30); T[39] = n_held * 10 + FL[2].st
    fresh(29); explode(596, 160); tick(8)       -- wherever one points at the crater: across it, not at the step in its side
    for k = 0, 3 do
        local x = 536
        if k == 1 then x = 548 elseif k == 2 then x = 600 elseif k == 3 then x = 660 end
        if spot(J_LADDER, x, 150, 0) and sp_h == 0 and sp_c2 - sp_c > 10 then T[40] = T[40] + 1 end
    end
    -- harpoons.  Level 69 is two banks and a gulf, from column 48 to 78
    fresh(CHASM); order_give(J_HARP, 79 * 8 + 4, 244, 0); tick(420); T[41] = HL[1].st * 100 + HL[1].n
    g = man(0, 330, P_HOME); order_give(J_GUARD, 720, 226, 0); a = 0; b = 0
    for i = 1, 900 do tick(1); for k = 1, nu do if LU[k].hang > 0 then a = 1 end; if LU[k].x > 700 and LU[k].st == S_POST then b = 1 end end end
    T[42] = a * 10 + b
    r = man(1, 660, P_STAY); r.pluck = 3; g = man(0, 330, P_HOME); for i = 1, nu do LU[i].on = 0 end; roster = 1; n_lost = 0
    order_give(J_GUARD, 760, 226, 0); for i = 1, 900 do tick(1); if n_lost > 0 then break end end
    T[43] = n_lost * 10 + alive(r); r.on = 0; roster = 1
    n_lost = 0; order_give(J_GUARD, 760, 226, 0); a = 0
    for i = 1, 900 do tick(1); for k = 1, nu do if LU[k].hang > 0 and LU[k].x > 500 then a = 1 end end; if a == 1 then break end end
    harpoon_light(HL[1], 0); tick(400); T[44] = n_lost * 10 + n_line
    fresh(CHASM); for r = 30, 39 do for c = 79, 90 do set_cell(c, r, STONE) end end
    if order_give(J_HARP, 79 * 8 + 4, 244, 0) == 0 then T[45] = 1 end
    fresh(CHASM); order_give(J_HARP, 79 * 8 + 4, 244, 0); tick(420); T[46] = n_line * 10; crater(79 * 8 + 4, 240, 30, 1); tick(20); T[46] = T[46] + n_line
    fresh(BATS); order_give(J_HARP, 77 * 8 + 4, 260, 0); tick(500); order_give(J_GUARD, 720, 242, 0); a = 0; b = 0
    for i = 1, 1200 do tick(1); for k = 1, nu do local v = LU[k]; if v.wave > 0 then a = 1 end; if v.x > 700 and v.st == S_POST then b = 1 end end end
    T[47] = a * 10 + b
    fresh(CHASM); r_out = 0; r_next = gt; tick(900); for i = 1, MAXL do if HL[i].st == 2 and HL[i].d == -1 then T[48] = 1 end end
    fresh(CHASM); order_give(J_HARP, 79 * 8 + 4, 244, 0); tick(700); set_cell(100, 29, STONE); set_cell(100, 28, STONE); set_cell(100, 27, STONE); set_cell(100, 26, STONE)
    order_give(J_LADDER, 790, 210, 0); tick(300); for k = 1, nu do if LU[k].ladder > 0 then T[49] = 1 end end
    fresh(TOWERS); order_give(J_HARP, 83 * 8 + 4, 140, 0); tick(420); order_give(J_GUARD, 540, 218, 0)
    for i = 1, 1500 do tick(1); for k = 1, nu do if LU[k].st == S_POST and LU[k].y > 200 then T[50] = 1 end end end
    fresh(BELFRIES); tick(200); if dist(FD[FR], LV.sx >> 3, LV.sy >> 3) > 200 and dist(FD[FG], home_x >> 3, home_y >> 3) > 200 then T[51] = 1 end
    order_give(J_ATTACK, 236 * 8 + 4, 106, 0); a = 0; for i = 1, 3600 do tick(1); for k = 1, nu do if LU[k].x > 1800 and LU[k].y < 130 then T[52] = 1 end end end
    fresh(BELFRIES); hop(1); T[53] = (cur_x - keep_x) // keep_d; hop(0); T[53] = T[53] * 100 + (cur_x - home_x) // home_d
    fresh(CHASM); order_give(J_HARP, 207 * 8 + 4, 244, 0); order_give(J_HARP, 79 * 8 + 4, 244, 0); a = J_HARP; tick(10); aim_x = 0; job = J_HARP; job_was = 0; aim_late = 9; draw_cost = 0
    cur_x = 78 * 8; cur_y = 240; aimed = 0; hq_more = 0; for i = 1, 400 do aim_tick(); if i % 2 == 0 then system.wait() end end; T[54] = aimed
    fresh(LAMP1); T[55] = node_at(60, 30) * 10 + order_give(J_CLAIM, 0, 0, 0); tick(120); T[55] = T[55] * 10 + ORD[1].on
    order_give(J_TORCH, 64 * 8 + 4, 230, 0); tick(700); T[56] = node_at(60, 30) * 10 + O[1].st; order_give(J_CLAIM, 0, 0, 0); tick(120); T[56] = T[56] * 10 + ORD[1].on
    fresh(LAMP2); lamp_set(O[1], 1); u = man(1, 440, P_RAID); tick(200); T[57] = O[1].st * 10 + node_at(50, 30)
    fresh(LAMP2); u = man(0, 400, P_HOME); tick(300); T[58] = u.on; if u.on == 1 and u.x < 300 then T[58] = 0 end
    fresh(8); u = man(1, 500, P_STAY); u.pluck = 3; crowd_of(0, 400, 4); tick(60); T[59] = u.scare > 0 and 1 or 0; T[59] = T[59] * 10 + u.pluck
    fresh(8); u = man(1, 460, P_STAY); u.shield = 1; u.guard = -1; crowd_of(0, 400, 4); tick(200); T[60] = alive(u) * 10; if u.plan == P_STAY and U[2].x < 460 then T[60] = T[60] + 1 end
    fresh(8); crowd_of(0, 400, 2); tick(12); T[61] = MB[1].n
    fresh(BELFRIES); u = man(1, 1900, P_STAY); u.y = 240; u.dy = 240; flat(1700, 1, 0); tick(60); T[62] = alive(u)
    fresh(2); FL[2].st = F_LYING; FL[2].x = 54 * 8 + 4; FL[2].y = 37 * 8 + 4; tick(400); T[63] = 0; if solid(FL[2].x >> 3, FL[2].y >> 3) and cell(FL[2].x >> 3, FL[2].y >> 3) ~= MOAT then T[63] = 1 end
    fresh(8); man(0, 500, P_HOME); man(0, 560, P_HOME); for i = 1, MAXU do if U[i].on == 1 and U[i].team == 0 then U[i].d = -1 end end
    tick(20); order_give(J_CLAIM, 900, 226, 0); a = 0; b = 0; c = 0
    for i = 1, 700 do
        tick(1)
        for q = 1, nu do local u = LU[q]; if u.team == 0 and u.st == S_PRONE and u.at ~= 2 then
            local v = dig_man(ORD[u.ord], u.ord, 3 - u.role); local w = 1
            if u.at == 3 and v ~= nil and v.x < u.x then w = -1 end
            if u.at == 3 then a = 10 end
            if u.d ~= w and (v == nil or (v.x - u.x) * (v.x - u.x) > 576) then c = c + 1; if c > 24 then b = 1 end else c = 0 end
        end end
    end
    T[64] = a + b
    fresh(2); job = 1; HAVE[J_LADDER] = true; job_left[J_LADDER] = 0; a = 0; b = 0
    for i = 1, NJOB do next_job(1); if job == J_LADDER then a = 1 end; if job == J_ROPE then b = 10 end end
    job = J_LADDER; next_job(1); T[65] = a + b; if job ~= J_LADDER then T[65] = T[65] + 100 end
    test_end()
end
function crowd_of(team, x, n)
    for i = 1, n do local v = man(team, x + i * 8, P_OUT); v.mob = 1 + team; v.role = i; v.ord = 1 end
    ORD[1].on = 1; ORD[1].job = J_MOB; ORD[1].team = 0; ORD[1].crew = n; ORD[1].out = n; ORD[1].c = 80; ORD[1].r = 30; ORD[1].stage = 0; ORD[1].t = 0
    order_flood(1); MB[1].full = 1
end
T = {}
for i = 1, 65 do T[i] = 0 end
'''
WANT = [("a rival takes our flag", {1}), ("he is stopped and drops it", {2}), ("it stays where it fell", {2}), ("a claim crew walks it home, and goes in", {0}),
        ("their chaser carries theirs back", {0}), ("a shield stops a balloon from the front", {1}), ("it goes up for one from above", {1}),
        ("one of each, together, is too much", {0}), ("it holds one rival, unhurt", {11}), ("two rivals are too much", {1}), ("a guard of three beats a two, with one left", {10}),
        ("a wall holds a rival up, for a while", {131}), ("no way there: nobody goes", {0}), ("a recalled archer brings his bow back", {12}), ("diggers bring stones, and themselves, home", {100}),
        ("a claim is a leapfrog: each in turn lies down with the binoculars", {11, 21, 22, 32, 33}), ("flat on the ground, balloons and rivals go by", {11}),
        ("a lookout on our roof and a rival soak each other; the flag stays", {11}), ("their guard costs one man, whom the other sets free if he comes by later", {110, 111}),
        ("one of us at their camp unties our prisoners, in two seconds", {200}), ("and they go home", {1}), ("all caught: lost at once", {23}),
        ("a chaser who gets to the prison frees them", {0}), ("so does a raider, but it takes a while; the freed leave men and flags alone", {2510}),
        ("the nearest man on his way home takes the order", {11}), ("but one who has thrown his balloons goes home first", {1}), ("a crew is made up of him and men from home", {31}), ("after a win nobody throws any more", {101}), ("one ladder: carried from home, helped by whoever is out, and it can be called back", {1102}), ("soaking whoever is at the knots stops it", {6}),
        ("freed rivals march again where the level says so", {21, 22}), ("and stay at home where it does not", {0}), ("without a clock nobody runs out of time", {0}), ("some levels begin with prisoners", {62}),
        ("endless: their flag home is one more of us, one more of them, and on it goes", {1110}), ("free play: every order, no clock, walls from nothing", {113}),
        ("soaking our man at the knots stops him too", {3}), ("a rival with our flag runs past his friends", {51}), ("taking theirs frees nobody by itself either", {21}),
        ("a ladder at a crater goes across it", {4}),
        ("a harpoon leaves a rope across the gulf", {230, 231}), ("and a man crosses it, hand over hand", {11}), ("a rival with balloons knocks him off it", {11}), ("a burning rope drops whoever hangs there", {10}),
        ("no harpoon goes into stone", {1}), ("it falls when the ground it bit into goes", {10}), ("a bat holds him up, but not for ever", {11}), ("rivals shoot them too", {1}),
        ("two men and a ladder do not cross", {0}), ("he lets go where the ground is near enough", {1}),
        ("a wide level: they know the way from their fourth floor to ours, and we to theirs", {1}), ("up three ladders and in at their door", {1}),
        ("L or R and a direction: the view is there at once", {4040}), ("the mark for a harpoon is found, a few looks at a time", {1}),
        ("nobody of ours goes into a dark hall", {310}), ("a torch at the lamp, and it is a hall like any other", {111}),
        ("a rival who minds puts the lamp out", {3}), ("home we find even in the dark", {0}),
        ("nobody waits for a mob, whatever he has with him", {13}), ("only a shield stops it", {11}), ("two are no mob", {0}),
        ("in a wide level a balloon flies on beyond the middle", {0}), ("a flag in the moat drifts ashore", {1}),
        ("claimers called back on their way home lie facing each other, or the flag", {10}),
        ("L and R pass over what has run out", {110})]
import re                             # a plain number is what the memory card calls a level (its star number): levels change places
at = {l.id: i for i, l in enumerate(LV.L, 1) if not l.endless}
LUA = re.sub(r"\b(fresh|level_start)\((\d+)", lambda m: "%s(%d" % (m[1], at[int(m[2])]) if not int(m[2]) > 96 else m[0], LUA)
for k, n in ("MEADOW", "THE MEADOW"), ("LAMP1", "LIGHTS OUT"), ("LAMP2", "THEY LIKE IT DARK"), ("CHASM", "THE CHASM"), ("BATS", "THE BAT CAVE"), ("TOWERS", "THE TWO TOWERS"), ("BELFRIES", "THE TWO BELFRIES"):
    LUA = LUA.replace("fresh(%s)" % k, "fresh(%d)" % (next(i for i, l in enumerate(LV.L, 1) if l.name == n)))
d = tempfile.mkdtemp(prefix="rules_")
try:
    out = "".join("    T%d = T[%d]\n" % (i, i) for i in range(1, len(WANT) + 1))
    lua = LUA.replace("    test_end()\nend\n", out + "    test_end()\nend\n")
    cart = check.build(d, "TEST_LEVEL = 1\nTEST_PLAIN = 1\nTEST_SHOW = 0\nTEST_TRACE = 0\n",
                       main=lambda t: t.replace("function init()", lua + "\nfunction init()").replace("        test_run()", "        rule_tests()"))
    v = []
    for a in range(1, len(WANT) + 1, 60):       # v32sim prints 64 numbers at most
        part = range(a, min(a + 60, len(WANT) + 1))
        cmd = ["v32sim"] + (["-B", check.BIOS] if check.BIOS else []) + ["-r", "-q", "--turbo", "--max-frames=30000"] + ["--dump=1@0x%x" % check.addr(d, "T%d" % i) for i in part] + [cart]
        v += [int(x) for x in check.run(cmd, stdin=subprocess.DEVNULL).split() if x.lstrip("-").isdigit()][-len(part):]
    bad = len(v) < len(WANT)
    for (what, want), got in zip(WANT, v): ok = got in want; bad += not ok; print("ok  " if ok else "BAD ", what, "" if ok else (got, want))
    sys.exit(bad > 0)
finally: shutil.rmtree(d)
