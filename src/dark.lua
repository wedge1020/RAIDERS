-- dark.lua: halls without a light, and the mob
--
-- A dark hall is a box of cells with one lamp in it.  Until somebody with a torch has lit that,
-- none of ours finds his way in there: its nodes are 3 instead of 1, and only floods for people
-- with a light, for the way home, and for those who live there, go over them (src/path.lua).
-- With the lamp lit it is a hall like any other.  A lamp with a = 1 has rivals who mind: whoever
-- of them comes by puts it out again.
--
-- It costs what a few rectangles cost: the hall is painted over but for a square round each
-- light, and the square is a picture of a glow with the dark round it.
--
-- A mob is MOB men with torches and pitchforks who keep together.  Nobody stands up to one:
-- people drop what they are doing and run home.  Only a shield stops it, and slingers do from
-- afar: a mob of less than NERVE men remembers that it has left something on the stove.
-- What the group is up to is looked at every four ticks, once for all of them.

DARK_A = 236                    -- how dark: alpha, as in tools/gen_art.py
GLOW_W, GLOW_H = 96, 80         -- half of the glow
DR = {}
n_dark, n_unlit = 0, 0
GLX, GLY = { 0, 0, 0, 0, 0, 0 }, { 0, 0, 0, 0, 0, 0 }         -- the lights in the hall that is being drawn

function dark_init()
    for i = 1, 8 do DR[i] = { c0 = 0, r0 = 0, c1 = 0, r1 = 0, lit = 0, o = 0 } end
end

function dark_load()                           -- after the ground and the things
    local s = LV.dark
    n_dark = #s // 4; n_unlit = 0
    for i = 1, n_dark do
        local h, k = DR[i], i * 4 - 4
        h.c0 = s[k + 1]; h.r0 = s[k + 2]; h.c1 = s[k + 3]; h.r1 = s[k + 4]; h.lit = 1; h.o = 0
        for q = 1, MAXO do
            local o = O[q]
            if o.k == K_LAMP and o.b == i then
                h.o = q
                if o.c == 0 then hall_nodes(h, 1, 3); h.lit = 0; n_unlit = n_unlit + 1 else o.st = 1 end
            end
        end
    end
end

function hall_nodes(h, from, to)
    for r = h.r0, h.r1 + 1 do
        local i = r * 256 + 1
        for c = i + h.c0, i + h.c1 do if NODE[c] == from then NODE[c] = to end end
    end
end

function hall_at(x, y)                         -- the dark hall, still unlit, that somebody with his feet at x, y is in; or 0
    local c, r = x >> 3, (y - 4) >> 3
    for i = 1, n_dark do
        local h = DR[i]
        if h.lit == 0 and c >= h.c0 and c <= h.c1 and r >= h.r0 and r <= h.r1 then return i end
    end
    return 0
end

function lamp_set(o, on)
    if o.st == on then return end
    local h = DR[o.b]
    o.st = on; o.t = 0; h.lit = on
    if on == 1 then hall_nodes(h, 3, 1); n_unlit = n_unlit - 1; synth.sfx(tunes.ignite)
    else hall_nodes(h, 1, 3); n_unlit = n_unlit + 1; synth.sfx(tunes.splash); shout(W_HISS, o.x, o.y - 46) end
    ver = ver + 1; ver_t = gt                  -- everybody's ways have to be found again
end

function lamp_tick(o)
    if gt % 4 ~= 0 then return end
    if o.st == 0 then                          -- a mob brings its own light, and leaves it
        if MB[1].n + MB[2].n == 0 then return end
        for i = 1, na do
            local u = LA[i]
            if u.mob > 0 and u.on == 1 and u.y == o.y and u.x - o.x < 12 and o.x - u.x < 12 then lamp_set(o, 1); return end
        end
    elseif o.a == 1 then
        for i = 1, nr do
            local u = LR[i]
            if u.on == 1 and u.st == S_WALK and u.mob == 0 and u.scare == 0 and u.free == 0 and u.y == o.y and u.x - o.x < 12 and o.x - u.x < 12 then
                toss(u.x, u.y - 22, o.x, o.y - 32, 12, 1)
                hold_up(u); u.wait = 24
                lamp_set(o, 0)
                return
            end
        end
    end
end

-- drawing -----------------------------------------------------------------------------
function draw_lamps(cam)                       -- the lit ones; the others are drawn on top of the dark
    if n_dark == 0 then return end
    for i = 1, n_dark do
        local h = DR[i]
        if h.lit == 1 and h.o > 0 then
            local x = O[h.o].x - cam
            if x > -20 and x < 660 then prop(P_LAMP + 1 + (play_t // 5 + i) % 4, x, O[h.o].y - 32) end
        end
    end
end

LTX, LTY, EYX, EYY, EYD = {}, {}, {}, {}, {}   -- every light in sight, from left to right, and everybody without one
n_lt, n_ey = 0, 0

function light_at(x, y)
    if x < -100 or x > 740 then return end
    local k = n_lt
    while k > 0 and LTX[k] > x do LTX[k + 1] = LTX[k]; LTY[k + 1] = LTY[k]; k = k - 1 end
    LTX[k + 1] = x; LTY[k + 1] = y; n_lt = n_lt + 1
end

function draw_dark(cam)                        -- everybody is asked once, however many halls there are
    if n_unlit == 0 then return end
    local n = 0
    for i = 1, n_dark do
        local h = DR[i]
        if h.lit == 0 and h.c0 * 8 - cam < 640 and h.c1 * 8 + 8 - cam > 0 then n = n + 1 end
    end
    if n == 0 then return end
    n_lt = 0; n_ey = 0
    light_at(home_x + home_d * FIRE_AT - cam, home_y - 18)          -- a camp fire is a light too
    light_at(keep_x + keep_d * FIRE_AT - cam, keep_y - 18)
    local ey = 0
    for i = 1, na do
        local u = LA[i]
        local x, st = u.x - cam, u.st
        if x > -100 and x < 740 and u.on == 1 and st < S_LOST then
            if u.torch > 0 or u.mob > 0 then light_at(x, u.dy - 18)
            elseif st < S_TOWER and (play_t + i * 37) % 90 > 4 then ey = ey + 1; EYX[ey] = x; EYY[ey] = u.dy - 24; EYD[ey] = u.d * 2 end
        end
    end
    for i = 1, MAXO do
        local o = O[i]
        if o.k == K_ARCHER and o.st < 9 then ey = ey + 1; EYX[ey] = o.x - cam; EYY[ey] = o.y - 24; EYD[ey] = o.d * 2 end
    end
    n_ey = ey
    for i = 1, n_dark do
        local h = DR[i]
        if h.lit == 0 then
            local x0, x1 = h.c0 * 8 - cam, h.c1 * 8 + 8 - cam
            if x0 < 640 and x1 > 0 then draw_hall(h, x0, x1, cam) end
        end
    end
    opaque()
end

function draw_hall(h, x0, x1, cam)
    local y0, y1, n = h.r0 * 8, h.r1 * 8 + 8, 0
    if x0 < 0 then x0 = 0 end
    if x1 > 640 then x1 = 640 end
    for i = 1, n_lt do                         -- those in here; men close together share one
        local x, y = LTX[i], LTY[i]
        if y > y0 - 10 and y < y1 + 10 and x > x0 - 90 and x < x1 + 90 and n < 6 and (n == 0 or x - GLX[n] >= 40) then n = n + 1; GLX[n] = x; GLY[n] = y end
    end
    local ink = rgba(14, 12, 20, DARK_A)
    local at = x0                              -- dark as far as here
    for k = 1, n do
        local gx, gy = GLX[k], GLY[k]
        local l, r = gx - GLOW_W, gx + GLOW_W
        if k > 1 and l < (GLX[k - 1] + gx) // 2 then l = (GLX[k - 1] + gx) // 2 end        -- two lights meet half way
        if k < n and r > (GLX[k + 1] + gx) // 2 then r = (GLX[k + 1] + gx) // 2 end
        if l < x0 then l = x0 end
        if r > x1 then r = x1 end
        if r > l then
            local t, b = gy - GLOW_H, gy + GLOW_H
            local sx, sy = GLOW_X + l - (gx - GLOW_W), GLOW_Y
            if t < y0 then sy = sy + y0 - t; t = y0 end
            if b > y1 then b = y1 end
            if l > at then rectfill(at, y0, l - 1, y1 - 1, ink) end
            if t > y0 then rectfill(l, y0, r - 1, t - 1, ink) end
            if b < y1 then rectfill(l, b, r - 1, y1 - 1, ink) end
            opaque()
            if b > t then blit(T_WALL, sx, sy, r - l, b - t, l, t) end
            at = r
        end
    end
    if x1 > at then rectfill(at, y0, x1 - 1, y1 - 1, ink) end
    if h.o > 0 then                            -- something glints up there: the lamp
        local o = O[h.o]
        alpha(120 + (play_t // 8 % 8) * 6); prop(P_LAMP, o.x - cam, o.y - 32)
    end
    -- whoever is in there without a light: a pair of eyes
    ioports.gpu.texture = -1
    ioports.gpu.region = 256
    ioports.gpu.multiply = rgba(250, 247, 238)
    ioports.gpu.scaleX = 2.0
    ioports.gpu.scaleY = 2.0
    for i = 1, n_ey do
        local y = EYY[i]
        if y > y0 and y < y1 then
            local x = EYX[i]
            if x > x0 + 4 and x < x1 - 4 then
                local seen = false
                for k = 1, n do if x - GLX[k] < 66 and GLX[k] - x < 66 then seen = true end end
                if not seen then
                    ioports.gpu.y = y
                    ioports.gpu.x = x + EYD[i] - 2; ioports.gpu.draw("zoom")
                    ioports.gpu.x = x + EYD[i] + 2; ioports.gpu.draw("zoom")
                end
            end
        end
    end
end

-- the mob -----------------------------------------------------------------------------
MOB, NERVE = 4, 3
MB = {}                         -- [1] ours, [2] theirs: how many; the steps to go of the first and the last of them; where they are
mq_n, mq_t, mq_x, mq_y, mq_d = 0, 0, 0, 0, 1    -- rivals of a mob who are still to come out

function mob_init()
    for k = 1, 2 do MB[k] = { n = 0, full = 0, lead = 0, rear = 0, best = 0, idle = 0, x0 = 0, x1 = 0, y0 = 0, y1 = 0, lx = 0, ly = 0 } end
end

function mob_clear()
    for k = 1, 2 do MB[k].n = 0; MB[k].full = 0; MB[k].best = 99999; MB[k].idle = 0 end
    mq_n = 0
end

function mob_tick()                            -- every fourth tick
    if mq_n > 0 and gt >= mq_t then            -- the next of theirs comes out
        local u = unit_new(1, mq_x, mq_y, mq_d, r_out + 1)
        if u then
            r_out = r_out + 1; n_rivals = n_rivals + 1
            u.plan = P_RAID; u.mob = 2; u.role = MOB - mq_n + 1
        end
        mq_n = mq_n - 1; mq_t = gt + 16
    end
    for k = 1, 2 do MB[k].n = 0; MB[k].lead = 99999; MB[k].rear = 0; MB[k].x0 = 99999; MB[k].x1 = -1; MB[k].y0 = 99999; MB[k].y1 = -1 end
    for i = 1, na do
        local u = LA[i]
        if u.scare > 0 then u.scare = u.scare - 4 end
        if u.mob > 0 and u.on == 1 and u.st < S_LOST then
            local b = MB[u.mob]
            b.n = b.n + 1
            local D = dist(field_of(u), u.x >> 3, u.y >> 3)
            if D >= 0 then
                if D < b.lead then b.lead = D; b.lx = u.x; b.ly = u.y end
                if D > b.rear then b.rear = D end
            end
            if u.x < b.x0 then b.x0 = u.x end
            if u.x > b.x1 then b.x1 = u.x end
            if u.y < b.y0 then b.y0 = u.y end
            if u.y > b.y1 then b.y1 = u.y end
        end
    end
    for k = 1, 2 do
        local b = MB[k]
        if b.n > 0 then mob_look(b, k) elseif b.full == 1 then b.full = 0; b.best = 99999; b.idle = 0 end
    end
end

function mob_edge(b, x)                         -- where the mob is nearest to x
    if x < b.x0 then return b.x0 elseif x > b.x1 then return b.x1 end
    return x
end

function mob_look(b, k)
    if b.full == 0 then
        if k == 2 then if mq_n == 0 then b.full = 1 end
        else
            for i = 1, 8 do if ORD[i].on == 1 and ORD[i].job == J_MOB and ORD[i].out >= ORD[i].crew then b.full = 1 end end
        end
        if b.full == 1 then b.best = 99999; b.idle = 0 end
        if b.full == 0 then return end
    end
    if b.lead < b.best then b.best = b.lead; b.idle = 0 else b.idle = b.idle + 4 end
    if b.n < NERVE or b.idle > 900 then mob_home(k); return end
    if gt % 120 == 1 and b.lx > 0 then shout(W_RABBLE, b.lx, b.ly - 42) end
    local l, n = LR, nr
    if k == 2 then l = LU; n = nu end
    for i = 1, n do
        local u = l[i]
        if u.x > b.x0 - 74 and u.x < b.x1 + 74 and u.y > b.y0 - 20 and u.y < b.y1 + 20 and u.on == 1 and u.mob == 0 and u.free == 0 and u.scare == 0 and u.hang == 0 and u.shield == 0
            and u.st < S_FIGHT and u.st ~= S_FALL and u.st ~= S_PRONE and not blocked(u.x, mob_edge(b, u.x), u.y) then frighten(u) end
    end
    if k == 2 then return end
    for i = 1, MAXO do                         -- their slingers and catapult crews as well
        local o = O[i]
        if (o.k == K_ARCHER or o.k == K_LOBBER) and o.st < 9 and o.x > b.x0 - 70 and o.x < b.x1 + 70 and o.y > b.y0 - 20 and o.y < b.y1 + 20 and not blocked(o.x, mob_edge(b, o.x), o.y) then
            local u = unit_new(1, o.x, o.y, o.d, 70 + i)
            if u then n_rivals = n_rivals + 1; r_out = r_out + 1; n_march = n_march + 1; frighten(u) end
            o.gk = o.k; o.gone = gt; o.k = 0
        end
    end
end

function mob_home(k)                           -- they have lost heart
    local said = 0
    for i = 1, na do
        local u = LA[i]
        if u.mob == k and u.on == 1 and u.st < S_LOST then
            if said == 0 then said = 1; shout(W_STOVE, u.x, u.y - 42) end
            leave_mob(u)
            u.plan = P_HOME
        end
    end
    MB[k].n = 0; MB[k].full = 0; MB[k].best = 99999; MB[k].idle = 0
end

function leave_mob(u) u.mob = 0; u.ord = 0; u.bricks = 0 end

function frighten(u)                           -- off he goes, home, and nobody can hold him up on the way
    for i = 1, 2 do                            -- not with a flag, though: he lets go of it
        local f = FL[i]
        if f.st == F_CARRIED and f.u == u.i then f.st = F_LYING; f.u = 0; f.y = (u.y // 4) * 4 end
    end
    if u.team == 0 and u.bow > 0 then restock(J_BOW) end
    u.ord = 0; u.load = 0; u.torch = 0; u.ladder = 0; u.bow = 0
    u.plan = P_HOME; u.scare = 240; u.wait = 0
    if u.st ~= S_CLIMB then snap(u); go(u, S_WALK) end
    shout(W_RUN, u.x, u.y - 40)
    synth.sfx(tunes.yow)
end

function mob_wait(u, D)                        -- true: he stands and shakes his fork until the others are with him
    if D < 0 then return false end
    local b = MB[u.mob]
    if b.full == 0 then
        if u.bricks == 0 then u.bricks = D + 1 end
        if u.bricks - 1 - D < (MOB - u.role) * 2 + 1 then return false end
    elseif D >= b.rear - 7 or D > b.lead + 1 then return false end
    go(u, S_IDLE); u.wait = 8
    return true
end

function mob_there(u, o, D)                    -- ours are where they were sent
    if D > u.role - 1 then return false end
    if o.stage == 0 then o.stage = 1; o.t = 0; MB[1].idle = -9999; synth.sfx(tunes.alarm) end
    if o.stage == 1 and o.t > 30 then
        o.stage = 2
        local c, r = o.c, o.r
        for k = c - 6, c + 6 do for q = 1, 4 do if woody(k, r - q) then ignite(k, r - q) end end end
    end
    if o.t > 300 then
        for i = 1, nu do if LU[i].mob == 1 and LU[i].on == 1 then leave_mob(LU[i]); LU[i].plan = P_HOME end end
        MB[1].idle = 0; o.stage = 3
    end
    go(u, S_IDLE); u.wait = 10
    return true
end

function mob_rivals(u, x, y, d)                -- u is the first of them; the rest are taken from those who would have marched
    local n = waiting()
    if n > MOB - 1 then n = MOB - 1 end
    if n < NERVE - 1 or MB[2].n > 0 or mq_n > 0 or na > MAXU - 10 then return end
    u.mob = 2; u.role = 1
    MB[2].full = 0
    mq_n = n; mq_t = gt + 16; mq_x = x; mq_y = y; mq_d = d
end
