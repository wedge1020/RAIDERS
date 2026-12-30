-- units.lua: raiders (team 0, ink) and rivals (team 1, paper)
--
-- Everybody is a table from one pool, made once.  x, y are the feet in level pixels; dy is
-- the height they are drawn at, which follows y smoothly up steps.  A unit has a state (what
-- his body does) and a plan (what he is out for); think() turns the plan into the next step,
-- from node to node, by the fields in path.lua.

S_WALK, S_CLIMB, S_FALL, S_IDLE, S_POST, S_BOW, S_THROW, S_LADDER, S_PICK, S_AUGER, S_BUILD, S_SCOOP, S_CHOP, S_PRONE = 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14
S_FIGHT, S_LOADED, S_FLUNG, S_TOWER = 15, 16, 17, 18       -- S_TOWER: inside a castle, or up on its roof
S_LOST = 19                     -- from here on he is caught, and will turn up in the other side's prison
S_SPLAT, S_SOAK, S_SQUASH, S_SPLASH, S_BLOWN, S_HOP = 19, 20, 21, 22, 23, 24

-- plans: to the place of his order; staying there; home; to our flag; after their own flag
P_OUT, P_STAY, P_HOME, P_RAID, P_CHASE = 1, 2, 3, 4, 5

W_NONE, W_BONK, W_SOAKED, W_TWANG, W_CLANG, W_SPLOSH, W_HEY, W_SPLAT, W_OOF, W_BOOM, W_HISS, W_WHEE, W_PLINK, W_SHORT, W_POP, W_OURS, W_THIEF, W_PHEW, W_CRACK, W_NOWAY, W_AYE, W_EMPTY, W_PSST, W_FREE, W_SHOO, W_DARK, W_RUN, W_RABBLE, W_STOVE = -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27

MAXU = 40
BIT = 8                         -- cells an auger bores
SAFE_FALL = 90                  -- pixels; more than this and it is stars and birdies
U = {}

function units_init()
    for i = 1, MAXU do
        U[i] = { i = i, on = 0, team = 0, st = 0, t = 0, x = 0, y = 0, d = 1, dy = 0, tx = 0, ty = 0, sub = 0, fell = 0, soft = 0, n = 0,
                 plan = 0, ord = 0, job = 0, role = 0, load = 0, pluck = 1, foe = 0, wait = 0, bricks = 0, run = 0, free = 0, spent = 0, roof = 0, off = 0, up = 0,
                 torch = 0, ladder = 0, shield = 0, guard = 1, gc = 0, bow = 0, aim = 0, at = 0,
                 px = 0, py = 0, vx = 0, vy = 0, by = 0, hang = 0, wave = 0, calm = 0, hit = 0, mob = 0, scare = 0 }
        breathe()
    end
end

function units_clear()
    for i = 1, MAXU do U[i].on = 0 end
    na = 0; nu = 0; nr = 0; roster = 1
end

function unit_new(team, x, y, d, n)
    for i = 1, MAXU do
        local u = U[i]
        if u.on == 0 then
            roster = 1
            u.on = 1; u.team = team; u.st = S_WALK; u.t = 0; u.x = (x >> 3) * 8 + 4; u.y = y; u.dy = y; u.d = d
            u.tx = u.x; u.ty = y; u.sub = 0; u.fell = 0; u.soft = 0; u.n = n
            u.plan = P_HOME; u.ord = 0; u.job = 0; u.role = 0; u.load = 0; u.pluck = 1; u.foe = 0; u.wait = 0; u.bricks = 0; u.run = 0; u.free = 0; u.spent = 0; u.roof = 0; u.off = 0; u.up = 0
            u.torch = 0; u.ladder = 0; u.shield = 0; u.guard = d; u.gc = 0; u.bow = 0; u.aim = 0; u.at = 0; u.by = 0
            u.hang = 0; u.wave = 0; u.calm = 0; u.hit = 0; u.mob = 0; u.scare = 0
            return u
        end
    end
    return nil
end

function go(u, st) u.st = st; u.t = 0 end

function gone(u)                               -- caught: one man fewer
    if u.team == 0 then n_lost = n_lost + 1 else n_rivals = n_rivals - 1 end
end

function held(u)                               -- and now he sits in the other side's prison
    u.on = 0; roster = 1
    if u.team == 0 then n_held = n_held + 1 else r_held = r_held + 1 end
end

function lose(u, st, word)
    if u.st >= S_LOST then return end
    gone(u)
    u.torch = 0; u.ladder = 0; u.shield = 0; u.bow = 0; u.hang = 0
    go(u, st)
    if word >= 0 then shout(word, u.x, u.y - 36) end
end

function snap(u)                               -- onto the middle of his cell
    u.x = (u.x >> 3) * 8 + 4
    if u.x < 12 then u.x = 12 elseif u.x > WIDE - 12 then u.x = WIDE - 12 end
    u.tx = u.x; u.ty = u.y
end

function start_fall(u, soft) u.hang = 0; u.fell = 0; u.soft = soft; go(u, S_FALL) end

function field_of(u)
    local f = carries(u)
    if f == 1 and u.team == 0 then return FD[FP] end
    if f > 0 or u.load > 0 then return FD[FH + u.team] end
    if u.plan == P_OUT then return FD[u.ord] end
    if u.plan == P_RAID then return FD[FR] end
    if u.plan == P_CHASE or (u.job == J_CLAIM and FL[2].st == F_LYING and u.team == 0) then return FD[FC] end      -- go back for it
    return FD[FH + u.team]
end

-- on a node, hands free: what next?
function think(u)
    local c, r = u.x >> 3, u.y >> 3
    if not solid(c, r) and not climbable(c, r) and not climbable(c, r - 1) and cell(c, r) ~= LINE then start_fall(u, 0); return end
    if u.run > 0 then                          -- a lit keg behind him
        u.run = u.run - 1
        local to = way_on(c, r, u.d)
        if to > 0 then
            u.tx = u.x + u.d * 8; u.ty = to * 8
            if u.st ~= S_WALK then go(u, S_WALK) end
            return
        end
        u.run = 0
    end
    if u.plan == P_STAY then
        if u.bow > 0 then go(u, S_BOW); u.aim = 0; u.at = 0 else go(u, S_POST) end
        return
    end
    local f = field_of(u)
    if arrived(u, f, dist(f, c, r)) then return end
    if u.on == 0 or u.st > S_IDLE then return end
    f = field_of(u)
    local k = step_from(f, u)
    if k == 0 then
        if u.st ~= S_IDLE then go(u, S_IDLE) end
        if LV.endless == 1 and u.team == 1 and u.plan == P_HOME and u.t > 900 and f.st == 3 and dist(f, c, r) < 0 and carries(u) == 0 then
            shout(W_OOF, u.x, u.y - 40)        -- no way home, and nobody comes to make one: he gives himself up
            gone(u); held(u)
            return
        end
        if f.st == 3 and u.t % 240 == 60 and u.team == 0 and dist(f, c, r) < 0 then shout(W_NOWAY, u.x, u.y - 40) end
        return
    end
    if k == 5 then board(u, O[go_o]); return end
    if k == 6 then start_fall(u, 0); return end
    if go_x > u.x then u.d = 1 elseif go_x < u.x then u.d = -1 end
    if k == 4 then go(u, S_CHOP); return end
    u.tx = go_x; u.ty = go_y
    u.hang = 0
    if n_line > 0 and k == 1 then              -- hand over hand from here, or to there?
        if cell(go_x >> 3, go_y >> 3) == LINE then u.hang = line_at(go_x >> 3, go_y >> 3)
        elseif cell(c, r) == LINE then u.hang = line_at(c, r) end
    end
    if k == 2 then
        if u.st ~= S_CLIMB then go(u, S_CLIMB) end
    elseif u.st ~= S_WALK then go(u, S_WALK) end
end

-- how fast, in twelfths of a pixel a tick.  Whoever has been given something to do runs to it;
-- the men with the sacks do not, and two with a ladder manage a trot.  Home again is a stroll,
-- except with a flag
function pace(u)
    if u.hang > 0 then return 6 end
    if u.free > 0 then return 14 end
    if u.mob > 0 then return 9 end
    if u.scare > 0 then return 18 end
    if u.load > 0 then return 6 end
    if u.team == 1 then
        if u.plan == P_CHASE then return 14 end
        if carries(u) > 0 then return 10 end
        return 8
    end
    if u.run > 0 then return 16 end
    if carries(u) > 0 then return 13 end
    if u.job == J_CLAIM then
        if u.plan == P_OUT then return 16 end
        if FL[2].st > F_BASE then return 13 end
        return 8
    end
    if u.plan ~= P_OUT then return 8 end
    if u.job == J_LADDER and u.ladder > 0 then return 11 end
    if u.job == J_DIG and u.role > 1 then return 8 end
    return 16
end

-- one foot over the edge, or just coming up over it: he hangs on to the rope (or ladder), he
-- does not stroll out into the air.  1 going out, -1 coming in, 0 neither
function on_edge(u)
    if u.st ~= S_WALK then return 0 end
    local tx, ty = u.tx, u.ty
    if u.x == tx and u.y == ty then return 0 end
    local c, d = tx >> 3, u.d
    if CLIMB[c + 2] == 0 and CLIMB[c - d + 2] == 0 then return 0 end      -- no rope here, nor ever was: that is nearly everywhere
    local r = ty >> 3
    if not solid(c, r) and climbable(c, r) then return 1 end
    c = c - d
    if solid(tx >> 3, r) and not solid(c, r) and climbable(c, r) then return -1 end
    return 0
end

function walk_on(u)
    if u.wave > 0 then                         -- a bat
        u.wave = u.wave - 1
        if u.hang > 0 then return end
        u.wave = 0
    end
    if u.x == u.tx then
        u.y = u.ty
        think(u)
        return
    end
    if on_edge(u) ~= 0 then u.sub = u.sub + 6 else u.sub = u.sub + pace(u) end
    while u.sub >= 12 do
        u.sub = u.sub - 12
        u.x = u.x + u.d
        if (u.x & 7) == 0 or (u.x & 7) == 7 then u.y = u.ty end
        if u.x == u.tx then u.y = u.ty; think(u); return end
    end
end

function climb_on(u)                           -- down a rope is quicker than up it
    if u.t % 2 == 1 and (u.ty < u.y or cell(u.x >> 3, u.y >> 3) ~= ROPE) then return end
    if u.y > u.ty then u.y = u.y - 1 elseif u.y < u.ty then u.y = u.y + 1 end
    if u.y == u.ty then think(u) end
end

function do_fall(u, speed)
    local y = u.y + speed
    u.y = y
    u.fell = u.fell + speed
    local c, r = u.x >> 3, y >> 3
    if y > 352 then
        if u.st < S_LOST then gone(u) end
        held(u)
        return
    end
    if cell(c, r) == MOAT and (y & 7) >= 4 then
        lose(u, S_SPLASH, W_SPLOSH)
        synth.sfx(tunes.splash)
        return
    end
    if (y & 7) == 0 and solid(c, r) then
        if u.soft == 0 and u.fell > SAFE_FALL then
            lose(u, S_SPLAT, W_OOF)
            synth.sfx(tunes.thud)
        else
            snap(u)
            go(u, S_WALK)
        end
    end
end

function do_flung(u)
    local d, ox = u.d, u.x
    u.vy = u.vy + 3
    if u.vy > 110 then u.vy = 110 end
    u.px = u.px + u.vx
    u.py = u.py + u.vy
    local x, y = u.px // 16, u.py // 16
    if x < 6 then x = 6 end
    if x > WIDE - 7 then x = WIDE - 7 end
    local c, r = x >> 3, y // 8
    if u.vy > 0 and cell(c, r) == MOAT then
        u.x = x; u.y = r * 8 + 4
        lose(u, S_SPLASH, W_SPLOSH); synth.sfx(tunes.splash)
        return
    end
    if u.vy > 0 and solid(c, r) and not solid(c, r - 1) then
        u.x = x; u.y = r * 8; u.dy = u.y; snap(u)
        fx_add(P_PUFF, 6, 4, x, u.y - 4, 0, 0)
        synth.sfx(tunes.thud)
        go(u, S_WALK)
        return
    end
    if solid((x + d * 5) >> 3, (y - 12) // 8) or solid(c, (y - 4) // 8) or (u.vy < 0 and solid(c, (y - 24) // 8)) then
        u.x = ox; u.y = ((y + 7) // 8) * 8; u.dy = u.y
        u.d = -d
        shout(W_BONK, ox, u.y - 36); synth.sfx(tunes.thud)
        snap(u)
        start_fall(u, 1)                       -- the landing is soft: it was only a wall
        return
    end
    u.x = x; u.y = y; u.dy = y
end

function flee_dir(u)                           -- the way to where he will be sitting
    if PR[2 - u.team].x < u.x then return -1 end
    return 1
end

function unit_tick(u)
    local st = u.st
    local t = u.t + 1
    u.t = t
    if st == S_WALK then walk_on(u)
    elseif st == S_CLIMB then climb_on(u)
    elseif st == S_FALL then
        if u.fell < 8 then do_fall(u, 2) else do_fall(u, 4) end
    elseif st == S_IDLE then
        if u.wait > 0 then u.wait = u.wait - 1 elseif t % 6 == 0 then think(u) end
    elseif st == S_POST then
        if t % 4 == 0 and not solid(u.x >> 3, u.y >> 3) then start_fall(u, 0) end
    elseif st == S_BOW then
        if t % 4 == 0 and not solid(u.x >> 3, u.y >> 3) then start_fall(u, 0) else do_bow(u) end
    elseif st == S_CHOP then do_chop(u)
    elseif st == S_PRONE then do_prone(u)
    elseif st < S_CHOP then
        if t % 4 == 1 and not solid(u.x >> 3, u.y >> 3) and not climbable(u.x >> 3, u.y >> 3) then start_fall(u, 0) else work(u) end
    elseif st == S_FIGHT then do_fight(u)
    elseif st == S_FLUNG then do_flung(u)
    elseif st == S_SPLAT then
        if t > 90 then u.d = flee_dir(u); go(u, S_HOP) end
    elseif st == S_TOWER then do_tower(u)
    elseif st == S_SOAK then
        if u.up > 0 then if t > 50 then held(u) end
        elseif t > 64 then u.d = flee_dir(u); go(u, S_HOP) end
    elseif st == S_SQUASH then
        if t > 72 then u.d = flee_dir(u); go(u, S_HOP) end
    elseif st == S_SPLASH then
        if t > 80 then held(u) end
    elseif st == S_HOP then
        if t % 20 > 3 then u.x = u.x + u.d end
        if t > 70 or u.x < 0 or u.x > WIDE then held(u) end
    elseif st == S_BLOWN then
        u.vy = u.vy + 3
        u.px = u.px + u.vx; u.py = u.py + u.vy
        u.x = u.px // 16; u.y = u.py // 16; u.dy = u.y
        if u.y > 370 then held(u) end
    end
    if u.shield > 0 and u.st < S_CHOP then guard_tick(u) end
    local dy = u.dy
    if dy ~= u.y then                          -- ease the drawn height towards the feet
        local e = u.y - dy
        if e > 16 or e < -16 or st == S_FALL then dy = u.y
        elseif e > 0 then dy = dy + 1
        else dy = dy - 1 end
        u.dy = dy
    end
end

-- the shield: guard is 0 held overhead, or 1 / -1 held to that side.  He watches what is in
-- the air and turns it to whatever lands first, but needs SWING ticks between two moves:
-- an arrow in front and a rock from above, close together, are one too many
SWING = 18

function guard_tick(u)
    local x, y = u.x, u.y
    local best, want = 34, 9
    for i = 1, MAXA do
        local a = A[i]
        if a.on == 1 and a.team ~= u.team then
            if a.air == 0 then
                local dy = y - (a.py >> 4)
                if dy > 2 and dy < 28 then
                    local t = (x - (a.px >> 4)) * a.d // 5
                    if t >= -1 and t < best then best = t; want = -a.d end
                end
            elseif a.vy > 0 then
                local t = (y - 16) * 16 - a.py
                t = t // a.vy
                if t >= -1 and t < best then
                    local dx = (a.px + a.vx * t) // 16 - x
                    if dx > -16 and dx < 16 then best = t; want = 0 end
                end
            end
        end
    end
    if u.team == 0 then
        for i = 1, MAXB do
            local b = B[i]
            if b.on == 1 and b.vy > 0 then
                local t = ((y - 24) * 16 - b.py) // b.vy
                if t >= -1 and t < best then
                    local dx = (b.px + b.vx * t) // 16 - x
                    if dx > -22 and dx < 22 then best = t; want = 0 end
                end
            end
        end
    end
    local since = gt - u.gc
    if want == 9 then
        if since > 40 then u.guard = u.d end
    elseif want ~= u.guard and since >= SWING then
        u.guard = want
        u.gc = gt
    elseif want == u.guard and best < 8 then
        u.gc = gt - SWING + 8                  -- the blow lands on the shield: a moment to recover
    end
end

function covered(u, from)                      -- from: 0 above, 1 / -1 the side it comes from
    return u.shield > 0 and u.st < S_CHOP and u.hang == 0 and u.guard == from        -- nobody can hack and hide
end

-- on guard with a bow: aim is 0 watching, 1 drawing, 2 resting -----------------------------
function do_bow(u)
    u.at = u.at + 1
    if u.aim == 0 then
        if u.at % 6 == 0 and find_shot(u.x, u.y, u.team, 0, true) then
            if shot_x < u.x then u.d = -1 else u.d = 1 end
            u.aim = 1; u.at = 0
            synth.sfx(tunes.creak)
        end
    elseif u.aim == 1 then
        if u.at >= 32 then
            u.aim = 2; u.at = 0
            if find_shot(u.x, u.y, u.team, 0, true) then
                if shot_x < u.x then u.d = -1 else u.d = 1 end
                loose(u.x, u.y, u.d, u.team)
            end
        end
    elseif u.at >= 95 then u.aim = 0; u.at = 0 end
end

-- a wall of ours in a rival's way
function do_chop(u)
    local c, r = (u.x >> 3) + u.d, u.y >> 3
    if u.t % 20 == 10 then
        synth.sfx(tunes.knock)
        fx_add(P_PUFF, 6, 3, u.x + u.d * 8, u.y - 14, -u.d * 6, -6)
    end
    if node_at(c, r) ~= 2 and node_at(c, r - 1) ~= 2 and node_at(c, r + 1) ~= 2 then go(u, S_WALK); return end
    local need = 260
    if u.pluck > 1 then need = 150 end
    if u.t >= need then
        for k = 0, 4 do if cell(c, r - k) == WALL then set_cell(c, r - k, AIR) end end
        shout(W_CRACK, u.x + u.d * 8, u.y - 40); synth.sfx(tunes.thud)
        go(u, S_WALK)
    end
end

-- who is on the field right now, in order: LA everybody, LU ours, LR theirs.  Looked at once a
-- tick, and made again if roster says so; whoever goes off during it still has to be asked for u.on
LA, LU, LR = {}, {}, {}
for i = 1, MAXU do LA[i] = 0; LU[i] = 0; LR[i] = 0 end
na, nu, nr = 0, 0, 0
roster = 1                      -- somebody has come or gone since the last time: whoever changes u.on sets it

function roll_call()
    if roster == 0 then return end
    roster = 0
    na = 0; nu = 0; nr = 0
    for i = 1, MAXU do
        local u = U[i]
        if u.on == 1 then
            na = na + 1; LA[na] = u
            if u.team == 0 then nu = nu + 1; LU[nu] = u else nr = nr + 1; LR[nr] = u end
        end
    end
end

-- duels, with water balloons.  Two men in range stop and throw, a balloon each at a time.  They
-- burst against each other in the air until one side has none left: the last throw of whoever
-- has more finds its man, and he walks on with what remains; with as many each, both get wet.
-- A shield held to the front stops every balloon from there: neither gets any further, until
-- somebody else turns up on one side or the other, because it stops one thing at a time
RANGE = 60                      -- pixels
DUEL = 34                       -- ticks a throw takes

function do_fight(u)
    local v = U[u.foe]
    if v.on == 0 or v.st ~= S_FIGHT or v.foe ~= u.i then resume(u); return end
    if u.team == 1 then return end
    local p = u.pluck
    if v.pluck < p then p = v.pluck end
    local q, last = u.t % DUEL, u.t // DUEL >= p - 1
    if q == 11 then
        synth.sfx(tunes.arrow)
        local x, y, z, w = u.x + u.d * 6, u.y - 22, v.x + v.d * 6, v.y - 22
        if last then
            if u.pluck >= v.pluck then toss(x, y, v.x, v.y - 15, 15, 1) else toss(x, y, v.x + u.d * 30, v.y - 2, 20, 1) end
            if v.pluck >= u.pluck then toss(z, w, u.x, u.y - 15, 15, 1) else toss(z, w, u.x + v.d * 30, u.y - 2, 20, 1) end
        else
            toss(x, y, (x + z) // 2, y - 6, 12, 1); toss(z, w, (x + z) // 2, y - 6, 12, 0)
        end
    elseif q == 27 and last then
        u.pluck = u.pluck - p; v.pluck = v.pluck - p; u.spent = 1
        if u.pluck <= 0 then lose(u, S_SOAK, W_SOAKED) else resume(u) end
        if v.pluck <= 0 then lose(v, S_SOAK, W_SPLAT) else resume(v) end
        synth.sfx(tunes.splash)
    end
end

function resume(u)
    snap(u)
    go(u, S_WALK)
end

function free_to_fight(st) return st < S_PRONE and st ~= S_FALL and st ~= S_CLIMB end      -- a man flat on the ground is not noticed

function touching(a, b)                        -- in range of each other
    local dx, dy = b.x - a.x, b.y - a.y
    return dx > -RANGE and dx < RANGE and dy > -15 and dy < 15
end

function crowd(u, l, n)                        -- how many of them are at him
    local k = 0
    for j = 1, n do
        local v = l[j]
        if v.on == 1 and v.st < S_PRONE and touching(u, v) then k = k + 1 end
    end
    return k
end

function hold_up(u) if u.st == S_WALK or u.st == S_IDLE then snap(u); u.y = u.ty; if u.st ~= S_IDLE then go(u, S_IDLE) end; u.wait = 14 end end

function clash(a, b)                           -- raider a, rival b; true if a is busy now
    local away = 1
    if b.x < a.x or (b.x == a.x and b.d > 0) then away = -1 end        -- the way from a to b
    local sa = covered(a, away)
    local sb = covered(b, -away)
    if sa and b.mob == 0 and crowd(a, LR, nr) > 1 then sa = false end
    if sb and a.mob == 0 and crowd(b, LU, nu) > 1 then sb = false end
    if sa or sb then
        if (gt // 2) % 32 == 0 then
            if sa then toss(b.x - away * 6, b.y - 22, a.x + away * 10, a.y - 15, 15, 1) else toss(a.x + away * 6, a.y - 22, b.x - away * 10, b.y - 15, 15, 1) end
            synth.sfx(tunes.plink)
        end
        hold_up(a); hold_up(b)
        return false
    end
    a.foe = b.i; b.foe = a.i
    go(a, S_FIGHT); go(b, S_FIGHT)
    snap(a); snap(b)
    a.d = away; b.d = -away
    shout(W_HEY, a.x, a.y - 40)
    return true
end

function meetings()                            -- every rival picks on the nearest of ours, those with a flag last
    if nr == 0 then return end
    for j = 1, nr do
        local b = LR[j]
        if b.on == 1 and b.free == 0 and b.scare == 0 and b.hang == 0 and free_to_fight(b.st) then
            local best, a = 999, nil
            local x = b.x
            for i = 1, nu do                   -- most are far away: so that is asked first, and here
                local v = LU[i]
                local q = v.x - x
                if q < 0 then q = -q end
                if q < RANGE and v.on == 1 and v.free == 0 and v.scare == 0 and v.hang == 0 and free_to_fight(v.st) and touching(v, b) then
                    if carries(v) > 0 then q = q + 100 end
                    if (v.mob > 0) ~= (b.mob > 0) and v.shield == 0 and b.shield == 0 then q = 999 end           -- nobody argues with a mob
                    if q < best and not wall_between(v, b) then best = q; a = v end
                end
            end
            if best < 999 then clash(a, b) end
        end
    end
end

function wall_between(a, b) return blocked(a.x, b.x, a.y) end

function blocked(x, z, y)                      -- something solid between x and z, at the height of a throw?
    local c, e = x >> 3, z >> 3
    if c > e then local k = c; c = e; e = k end
    for k = c, e do if solid(k, (y >> 3) - 2) then return true end end
    return false
end

-- drawing ---------------------------------------------------------------------------
function wall_side(u)                          -- on a rope or ladder: which way is the wall?
    local c, r = u.x >> 3, (u.y >> 3) - 1
    if solid(c - 1, r) then return -1 end
    if solid(c + 1, r) then return 1 end
    if solid(c - 1, r + 1) then return -1 end
    if solid(c + 1, r + 1) then return 1 end
    return 0
end

function mate(u)                               -- whoever has the other end of the ladder, or nil
    for q = 1, na do
        local v = LA[q]
        if v.on == 1 and v.ord == u.ord and v.i ~= u.i and v.ladder > 0 and v.st < S_FIGHT then
            local dx, dy = v.x - u.x, v.dy - u.dy
            if dx < 116 and dx > -116 and dy < 24 and dy > -24 then return v end
            return nil
        end
    end
    return nil
end

function unit_frame(u, e)                      -- e: on_edge(u)
    local st, t = u.st, u.t
    if over == 1 and st < S_POST and u.team == 0 then return A_CHEER + (play_t // 4 + u.n * 3) % N_CHEER end
    if u.hang > 0 then
        if u.wave > 0 then return A_SHOO + t // 4 % N_SHOO end
        if st == S_WALK then return A_HANG + ((u.x * u.d) >> 1) % N_HANG end
        if st == S_IDLE then return A_HANG + N_HANG // 4 end
    end
    if u.mob > 0 and e == 0 and (st == S_WALK or st == S_IDLE) then          -- every other one has a torch
        local f = (u.x * u.d) >> 1
        if st == S_IDLE then f = t // 4 + u.i * 3 end
        if u.role % 2 == 1 then return A_WTORCH + f % 12 end
        return A_WFORK + f % 10
    end
    if st == S_WALK then
        if e ~= 0 then
            local c = u.tx >> 3
            if e < 0 then c = c - u.d end
            if cell(c, u.ty >> 3) == LADDER then return A_RUNGS + (t // 4) % N_RUNGS end
            c = c * 8 + 4 - u.x
            if c > 4 or c < -4 then return A_SCOOP + 4 end          -- crouching at the edge
            if e > 0 then return A_RAPPEL + 9 + (t // 6) % 3 end
            return A_ROPEUP + (t // 3) % N_ROPEUP
        end
        if pace(u) > 12 then
            local g = ((u.x * u.d) >> 2) % 10
            if u.torch > 0 then return A_RTORCH + g end
            if u.bow > 0 then return A_RBOW + g end
            if u.shield > 0 then
                if u.guard == 0 then return A_WSHUP + ((u.x * u.d) >> 1) % 12 end
                return A_RSHIELD + g
            end
            if u.pluck > 1 then return A_RBALL + g end
            if u.job == J_ROPE or u.job == J_HARP and u.plan == P_OUT then return A_RHOOK + g end
            return A_RUN + g
        end
        local f = ((u.x * u.d) >> 1) % 12
        if u.load > 0 then return A_WSACK + f end
        if u.torch > 0 then return A_WTORCH + f end
        if u.ladder > 0 and (u.role < 2 or mate(u)) then return A_WLADDER + f end
        if u.bow > 0 then return A_WBOW + f end
        if u.shield > 0 then
            if u.guard == 0 then return A_WSHUP + f end
            if u.guard ~= u.d then f = 11 - f end          -- backing away behind it
            return A_WSHIELD + f
        end
        if u.pluck > 1 then return A_WBALL + f end
        return A_WALK + f
    elseif st == S_CLIMB then
        if cell(u.x >> 3, (u.y >> 3) - 1) == LADDER or cell(u.x >> 3, u.y >> 3) == LADDER then
            if u.ty > u.y then return A_RUNGS + 7 - (t // 3) % N_RUNGS end
            return A_RUNGS + (t // 3) % N_RUNGS
        end
        if u.ty > u.y then
            if wall_side(u) == 0 then return A_SLIDE + (t // 4) % N_SLIDE end
            return A_RAPPEL + ((t + 13) % 26) * 6 // 13
        end
        return A_ROPEUP + (t // 3) % N_ROPEUP
    elseif st == S_PRONE then
        if t < 8 or u.at == 2 then return A_SCOOP + 4 end          -- down he goes, or up again
        if u.at == 1 then return A_SIGNAL + (t // 3) % N_SIGNAL end
        if u.at == 3 then return A_WAIT + (t // 8) % N_WAIT end
        return A_LOOK + (t // 8) % N_LOOK
    elseif st == S_FALL then return A_FALL + (t // 3) % N_FALL
    elseif st == S_IDLE or st == S_POST then
        if PR[2 - u.team].w > 0 and PR[2 - u.team].u == u.i then return A_UNTIE + (t // 4) % N_UNTIE end
        if u.shield > 0 then
            if u.guard == 0 then return A_WSHUP + 3 end
            return A_WSHIELD + 3
        end
        if u.pluck > 1 then return A_GUARD + (t // 7) % N_GUARD end
        return A_IDLE + (t // 7) % N_IDLE
    elseif st == S_BOW then
        if u.aim == 1 then return A_ADRAW + (u.at * N_ADRAW) // 33 end
        return A_AIDLE + (t // 10) % N_AIDLE
    elseif st == S_THROW then
        if u.job == J_HARP then
            if t < 40 then return A_HARP + t // 10 end
            if t < 52 then return A_HARP + 4 end
            return A_HARP + 5
        end
        if t < 28 then return A_SWING + (t // 2) % N_SWING end
        if t < 34 then return A_HEAVE + t - 28 end
        return A_HEAVE + 5
    elseif st == S_LADDER then
        local f = t // 7
        if f > 5 then f = 5 end
        return A_HEAVE + f
    elseif st == S_PICK or st == S_CHOP then return A_BASH + ((t + 4) // 2) % N_BASH
    elseif st == S_AUGER then return A_AUGER + (t // 3) % N_AUGER
    elseif st == S_BUILD then return A_NAIL + (t // 2) % N_NAIL
    elseif st == S_SCOOP then return A_SCOOP + (t // 3) % N_SCOOP
    elseif st == S_FLUNG then return A_TUMBLE + (t // 3) % N_TUMBLE
    elseif st == S_BLOWN then return A_TUMBLE + (t // 2) % N_TUMBLE
    elseif st == S_LOADED then return A_IDLE + (t // 4) % N_IDLE
    elseif st == S_SPLAT then
        if t < 16 then return A_SPLAT + t // 4 end
        return A_SPLAT + 4 + (t // 4) % 12
    elseif st == S_FIGHT then return A_THROW + throw_at(t % DUEL)
    elseif st == S_SOAK then return A_SOAKED + (t // 4) % N_SOAKED
    elseif st == S_SQUASH then
        if t < 72 then return A_SQUASH + t // 6 end
        return A_SQUASH + 11
    elseif st == S_SPLASH then return A_SPLASH + (t // 4) % N_SPLASH
    end
    return A_HOP + (t // 2) % N_HOP
end

function throw_at(t)                           -- the frame of a throw that leaves the hand at t = 11
    t = t // 4
    if t > 7 then t = 7 end
    return t
end

-- where to draw him: at_x, at_y.  On a rope his hands are on that rope, which begins at the edge,
-- so at the top he hangs HANG lower than his node says; the lead is made up further down
HANG = 22

function draw_at(u, e)                         -- e: on_edge(u)
    at_x = u.x; at_y = u.dy
    if u.hang > 0 then
        local h = HL[u.hang]
        if h.n > 0 then
            local y = rope_y(h, u.x) + ROPE_Y          -- his hands are on it
            if y - u.y < 12 and u.y - y < 12 then at_y = y end
        end
        return
    end
    if u.st == S_CLIMB then
        local c, r = u.x >> 3, u.y >> 3
        if cell(c, r) ~= ROPE then r = r - 1 end
        if cell(c, r) ~= ROPE then return end
        local top, len = r, 8
        while cell(c, top - 1) == ROPE do top = top - 1 end
        while cell(c, top + len // 8) == ROPE and len < 48 do len = len + 8 end
        local q = u.y - top * 8
        if q < 0 then q = 0 end
        if q < len then at_y = u.y + HANG - HANG * q // len end
    elseif u.st == S_WALK then
        if e == 0 then return end
        local c, r = u.tx >> 3, u.ty >> 3
        if e < 0 then c = c - u.d end
        if cell(c, r) ~= ROPE then return end
        local p = c * 8 + 4 - u.x
        if p < 0 then p = -p end
        if p <= 4 then at_x = c * 8 + 4; at_y = r * 8 + HANG - p * 4 end      -- over the edge
    end
end

function draw_team(team, cam)
    ioports.gpu.texture = T_BLACK + team
    for i = 1, na do
        local u = LA[i]
        local x, st = u.x - cam, u.st
        if x > -40 and x < 680 and u.team == team and u.on == 1 and st ~= S_TOWER and u.up == 0 then
            local e = 0
            if st == S_WALK then e = on_edge(u) end
            draw_at(u, e)
            x = at_x - cam
            if x > -24 and x < 664 then
                local y = at_y
                if st == S_LOADED then y = u.by; x = x - u.d * 24 end
                if st == S_HOP and u.t > 50 then alpha(255 - (u.t - 50) * 12)
                elseif st == S_SPLASH then
                    y = y + u.t // 5
                    if u.t > 50 then alpha(255 - (u.t - 50) * 8) end
                end
                local d = u.d
                if st == S_CLIMB then
                    local w = wall_side(u)
                    if w ~= 0 then d = w end
                elseif e > 0 then d = -d
                elseif st < S_THROW and u.shield > 0 and u.guard ~= 0 and u.hang == 0 then d = u.guard end
                put_d(unit_frame(u, e), x, y, d)
                if st == S_HOP or st == S_SPLASH then opaque() end
            end
        end
    end
end

function draw_marks(cam)                       -- how many balloons he has, if it is more than one
    ioports.gpu.texture = T_PROPS
    for i = 1, na do
        local u = LA[i]
        local n = u.pluck
        if n > 1 and u.on == 1 and u.st < S_TOWER then
            local x = u.x - cam - n * 4 + 4
            if x > -40 and x < 680 then
                ioports.gpu.region = P_DROP
                ioports.gpu.y = u.dy - 35
                for k = 1, n do
                    ioports.gpu.x = x
                    ioports.gpu.draw()
                    x = x + 8
                end
            end
        end
    end
end
