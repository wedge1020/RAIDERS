-- units.lua: raiders (team 0, ink) and rivals (team 1, paper)
--
-- Everybody is a table from one pool, made once.  x, y are the feet in level
-- pixels; dy is the height they are drawn at, which follows y smoothly up steps.

S_WALK, S_FALL, S_ROPE, S_CLIMB, S_HALT, S_LADDER, S_BASH, S_AUGER, S_SHRUG, S_DOWN = 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
S_BOW, S_NAIL, S_CHOP = 11, 12, 13    -- on guard with a bow, building a barricade, hacking at one
S_LOADED, S_FLUNG, S_TUSSLE = 14, 15, 16
S_LOST = 17                     -- from here on the raider is out of the game
S_SPLAT, S_YOW, S_SQUASH, S_SPLASH, S_BLOWN, S_FLEE = 17, 18, 19, 20, 21, 22
J_CLIMB, J_RAPPEL, J_SHIELD, J_LADDER, J_BASH, J_AUGER, J_TORCH, J_FORK, J_HALT, J_BOW, J_FENCE = 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11
NJOB = 11
W_NONE, W_BONK, W_YOW, W_TWANG, W_CLANG, W_SPLOSH, W_BIFF, W_POW, W_OOF, W_BOOM, W_HISS, W_WHEE, W_PLINK, W_SHORT, W_POP, W_OURS, W_THIEF, W_PHEW, W_CRACK = -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17

MAXU = 40
LONG = 14                       -- cells a ladder reaches, along or up
BIT = 8                         -- cells an auger bores
SAFE_FALL = 90                  -- pixels; more than this and it is stars and birdies
U = {}

function units_init()
    for i = 1, MAXU do
        U[i] = { i = i, on = 0, team = 0, st = 0, t = 0, x = 0, y = 0, d = 1, dy = 0, sub = 0, fell = 0, soft = 0, n = 0,
                 climb = 0, rope = 0, torch = 0, fork = 0, bash = 0, ladder = 0, span = 0, bricks = 0, px = 0, py = 0, vx = 0, vy = 0, by = 0,
                 rx = 0, ry = 0, rs = 1, shield = 0, guard = 1, gc = 0, bow = 0, aim = 0, at = 0 }
    end
end

function units_clear()
    for i = 1, MAXU do U[i].on = 0 end
    na = 0; nu = 0; nr = 0
end

function unit_new(team, x, y, d, n)
    for i = 1, MAXU do
        local u = U[i]
        if u.on == 0 then
            u.on = 1; u.team = team; u.st = S_WALK; u.t = 0; u.x = x; u.y = y; u.dy = y; u.d = d
            u.sub = 0; u.fell = 0; u.soft = 0; u.n = n; u.climb = 0; u.rope = 0; u.torch = 0; u.fork = 0; u.bash = 0; u.ladder = 0; u.span = 0; u.bricks = 0; u.by = 0
            u.shield = 0; u.guard = d; u.gc = 0; u.bow = 0; u.aim = 0; u.at = 0
            return u
        end
    end
    return nil
end

function go(u, st) u.st = st; u.t = 0 end

function drop_hands(u)                         -- one pair of hands: a new thing replaces the old one
    u.torch = 0; u.fork = 0; u.ladder = 0; u.shield = 0; u.bow = 0
end

function lose(u, st, word)
    if u.st >= S_LOST then return end
    if u.team == 0 then n_lost = n_lost + 1; n_field = n_field - 1 else n_rivals = n_rivals - 1 end
    drop_hands(u)
    go(u, st)
    if word >= 0 then shout(word, u.x, u.y - 36) end
end

function start_fall(u, soft)
    u.fell = 0; u.soft = soft; u.bricks = 0
    if u.rope > 0 and soft == 0 and hook_on(u) then go(u, S_ROPE) else go(u, S_FALL) end
end

-- the rope: a hook on the nearest edge, if there is one, and a drop worth the trouble.
-- rx, ry is the edge and rs the side of it he hangs on
function hook_on(u)
    local c, r = u.x >> 3, u.y >> 3
    if solid(c, r) or solid(c, r + 1) or solid(c, r + 2) then return false end
    for k = 1, 3 do
        for side = -1, 1, 2 do                 -- first behind him, then in front
            local e = c + side * u.d * k
            if solid(e, r) and not solid(e, r - 1) then
                u.ry = u.y
                if e < c then u.rs = 1; u.rx = e * 8 + 8 else u.rs = -1; u.rx = e * 8 end
                if k == 1 then u.x = u.rx + u.rs * 5 - (1 - u.rs) // 2 end
                synth.sfx(tunes.tink)
                return true
            end
        end
    end
    return false
end

function rope_wall(u)                          -- is there wall beside him to push off?
    local y = u.y - 5
    if y < u.ry + 4 then y = u.ry + 4 end
    return solid((u.rx - (1 + u.rs) // 2) >> 3, y >> 3)
end

function do_rope(u)                            -- 13 ticks braced, 13 kicked off and dropping
    if u.y < u.ry + 24 then                    -- over the edge, and down until the rope holds
        do_fall(u, 1)
        if u.st == S_ROPE then do_fall(u, 1) end
        return
    end
    if not rope_wall(u) then do_fall(u, 1); return end
    if u.t % 26 == 13 then synth.sfx(tunes.creak) end
    if u.t % 26 >= 13 then
        do_fall(u, 1)
        if u.st == S_ROPE then do_fall(u, 1) end
    end
end

function draw_x(u)                             -- where he is seen: on a rope, out from the wall
    if u.st ~= S_ROPE then return u.x end
    if not rope_wall(u) then return u.x end
    local k = u.t % 26 - 13
    if k < 0 then k = 0 end
    return u.rx + u.rs * (7 + k * (13 - k) // 5)
end

function draw_rope(u, cam)                     -- texture is T_PROPS
    local x0, y0, y1 = u.rx, u.ry, u.dy - 23
    put_d(P_HOOK, x0 - cam, y0, u.rs)
    if y1 <= y0 then return end
    local x1 = draw_x(u) - u.rs * 1
    local y = y0
    while y < y1 do
        put(P_ROPE, x0 + (x1 - x0) * (y - y0) // (y1 - y0) - cam - 2, y)
        y = y + 4
    end
end

-- ladders: carried until something is in the way ---------------------------------------
function wall_height(c, r, own)                -- cells to climb at column c, 0 if it cannot be done
    for h = 1, LONG do
        if solid(own, r - h - 3) then return 0 end
        if not solid(c, r - h - 1) then
            if solid(c, r - h - 2) or solid(c, r - h - 3) then return 0 end
            return h
        end
    end
    return 0
end

function gap_width(c, r, d)                    -- cells from column c to the far side, 0 if too far
    for n = 1, LONG do
        if solid(c + d * n, r) then return n end
    end
    return 0
end

function drop_is_safe(c, r)
    for k = r, r + 10 do
        local q = cell(c, k)
        if q == MOAT then return false end
        if (q > 0 and q < 5) or q == FENCE then return true end
    end
    return false
end

function place_ladder(u, span)                 -- span > 0 lays it across, < 0 raises it
    u.ladder = 0
    u.span = span
    go(u, S_LADDER)
    synth.sfx(tunes.creak)
end

function do_ladder(u)
    if u.t < 40 then return end
    local c, r, d, n = u.x >> 3, u.y >> 3, u.d, u.span
    if n > 0 then
        for i = 1, n do
            local k = cell(c + d * i, r)
            if k == AIR or k == LADDER then set_cell(c + d * i, r, PLANK) end
        end
    else
        for i = 1, -n do
            if cell(c, r - i) == AIR then set_cell(c, r - i, LADDER) end
        end
    end
    synth.sfx(tunes.knock)
    fx_add(P_PUFF, 6, 3, u.x + d * 6, u.y - 2, 0, -4)
    go(u, S_WALK)
end

function do_down(u)
    if u.t % 2 == 1 then return end
    local y = u.y + 1
    u.y = y
    if (y & 7) == 0 then
        local c, r = u.x >> 3, y >> 3
        if solid(c, r) then go(u, S_WALK)
        elseif cell(c, r) ~= LADDER then start_fall(u, 0) end
    end
end

-- a wall in front, at column c: torch it, bash it, climb it, or turn round
function meet_wall(u, c, r)
    if u.torch > 0 then
        local lit = false
        for k = 1, 3 do if ignite(c, r - k) then lit = true end end
        if lit then u.torch = 0 end            -- one torch, one fire
    end
    if u.bash > 0 then
        if (cell(c, r - 1) == EARTH or cell(c, r - 2) == EARTH) and cell(c, r - 2) ~= STONE and cell(c, r - 1) ~= STONE then
            u.bash = 0
            go(u, S_BASH)
            return
        end
    end
    if u.team == 1 and (cell(c, r - 1) == FENCE or cell(c, r - 2) == FENCE) then
        go(u, S_CHOP)
        return
    end
    local own = u.x >> 3
    if (u.climb > 0 or cell(own, r - 1) == LADDER) and not solid(own, r - 4) then
        if u.torch > 0 and ignite(own, r - 1) then u.torch = 0 end
        go(u, S_CLIMB)
        return
    end
    if u.ladder > 0 then
        local h = wall_height(c, r, own)
        if h > 0 then place_ladder(u, -h); return end
        shout(W_SHORT, u.x, u.y - 40)
    end
    u.d = -u.d
end

function ground_check(u)                       -- true while there is something to stand on
    local c, r = u.x >> 3, u.y >> 3
    if solid(c, r) then return true end
    if u.st == S_WALK then
        if solid(c, r + 1) then u.y = u.y + 8; return true end
        if cell(c, r) == LADDER then
            if u.torch > 0 and ignite(c, r) then u.torch = 0 end
            go(u, S_DOWN)
            return false
        end
    end
    start_fall(u, 0)
    return false
end

function walk_step(u)
    local x, d = u.x, u.d
    local nx, r = x + d, u.y >> 3
    if nx < 6 or nx > 1017 then u.d = -d; return end
    local c = nx >> 3
    if c ~= x >> 3 then
        local low = solid(c, r - 1)
        if solid(c, r - 2) or solid(c, r - 3) or (low and solid(c, r - 4)) then
            meet_wall(u, c, r)
            return
        end
        if low then u.y = u.y - 8
        elseif u.ladder > 0 and not solid(c, r) and not solid(c, r + 1) and cell(c, r) ~= LADDER then
            local n = gap_width(c, r, d)
            if n > 0 then place_ladder(u, n); return end
            if not drop_is_safe(c, r) then
                shout(W_SHORT, x, u.y - 40)
                u.d = -d
                return
            end
        end
    end
    u.x = nx
    if ground_check(u) and u.torch > 0 then
        r = u.y >> 3
        local k = cell(c, r)
        if (k == WOOD or k == PLANK) and ignite(c, r) then u.torch = 0 end
    end
end

function do_fall(u, speed)
    local y = u.y + speed
    u.y = y
    u.fell = u.fell + speed
    local c, r = u.x >> 3, y >> 3
    if y > 352 then
        u.on = 0
        if u.st < S_LOST then
            if u.team == 0 then n_lost = n_lost + 1; n_field = n_field - 1 else n_rivals = n_rivals - 1 end
        end
        return
    end
    if cell(c, r) == MOAT and (y & 7) >= 4 then
        lose(u, S_SPLASH, W_SPLOSH)
        synth.sfx(tunes.splash)
        return
    end
    if (y & 7) == 0 and solid(c, r) then
        if u.st == S_FALL and u.soft == 0 and u.fell > SAFE_FALL then
            lose(u, S_SPLAT, W_OOF)
            synth.sfx(tunes.thud)
        else
            go(u, S_WALK)
        end
        return
    end
end

function do_bash(u)
    local d, r, x = u.d, u.y >> 3, u.x
    local c = (x >> 3) + d
    if u.t % 20 == 8 then                      -- the pick lands
        local got, stop = false, false
        for k = 1, 4 do
            local kind = cell(c, r - k)
            if kind == EARTH then dig_cell(c, r - k); got = true
            elseif ((kind > 1 and kind < 5) or kind == FENCE) and k < 4 then stop = true end
        end
        if stop then
            u.d = -d; go(u, S_WALK); shout(W_CLANG, x, u.y - 36); synth.sfx(tunes.clang)
            return
        end
        if got then
            u.bricks = 0; synth.sfx(tunes.dig)
            fx_add(P_PUFF, 6, 4, x + d * 10, u.y - 12, -d * 6, -6)
        else
            u.bricks = u.bricks + 1
            if u.bricks > 1 then u.bricks = 0; go(u, S_WALK); return end
        end
    end
    if u.t % 2 == 0 then
        local n = (x + d) >> 3
        if not solid(n, r - 1) and not solid(n, r - 2) and not solid(n, r - 3) and n > 0 and n < 127 then
            u.x = x + d
            if not ground_check(u) then u.bricks = 0 end
        end
    end
end

-- the auger: he stays where he is and twists; bricks counts the cells bored.  The ground
-- only opens, three cells wide, when the bit comes out below or is in up to the handle
function do_auger(u)
    if u.t % 13 == 6 then synth.sfx(tunes.creak) end
    if u.t % 26 ~= 0 then return end
    local c, r = u.x >> 3, u.y >> 3
    if cell(c, r + u.bricks) ~= EARTH then
        shout(W_CLANG, u.x, u.y - 36); synth.sfx(tunes.clang)
        u.bricks = 0
        go(u, S_WALK)
        return
    end
    u.bricks = u.bricks + 1
    fx_add(P_PUFF, 6, 4, u.x - 8, u.y - 4, -8, -10)
    if u.bricks >= BIT or not solid(c, r + u.bricks) then
        for k = 0, u.bricks - 1 do
            dig_cell(c - 1, r + k); dig_cell(c, r + k); dig_cell(c + 1, r + k)
        end
        for k = 0, 3 do fx_add(P_PUFF, 6, 5, u.x + k * 8 - 12, u.y, k * 8 - 12, -14) end
        shout(W_POP, u.x, u.y - 36); synth.sfx(tunes.dig); synth.sfx(tunes.thud)
        start_fall(u, 0)
    end
end

function do_climb(u)
    if u.t % 2 == 1 then return end
    local y = u.y - 1
    u.y = y
    if (y & 7) == 0 then
        local r, c = y >> 3, (u.x >> 3) + u.d
        if u.climb == 0 and solid(c, r - 1) and cell(u.x >> 3, r - 1) ~= LADDER then
            start_fall(u, 0)                   -- the ladder has burnt away
            return
        end
        if solid(u.x >> 3, r - 3) then
            u.d = -u.d
            start_fall(u, 0)
        elseif not solid(c, r - 1) then
            if solid(c, r - 2) or solid(c, r - 3) then u.d = -u.d; start_fall(u, 0); return end
            u.x = c * 8 + 4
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
    if x > 1017 then x = 1017 end
    local c, r = x >> 3, y // 8
    if u.vy > 0 and cell(c, r) == MOAT then
        u.x = x; u.y = r * 8 + 4
        lose(u, S_SPLASH, W_SPLOSH); synth.sfx(tunes.splash)
        return
    end
    if u.vy > 0 and solid(c, r) and not solid(c, r - 1) then
        u.x = x; u.y = r * 8; u.dy = u.y; u.soft = 0
        fx_add(P_PUFF, 6, 4, x, u.y - 4, 0, 0)
        synth.sfx(tunes.thud)
        go(u, S_WALK)
        return
    end
    if solid((x + d * 5) >> 3, (y - 12) // 8) or solid(c, (y - 4) // 8) or (u.vy < 0 and solid(c, (y - 24) // 8)) then
        u.x = ox; u.y = ((y + 7) // 8) * 8; u.dy = u.y
        u.d = -d
        shout(W_BONK, ox, u.y - 36); synth.sfx(tunes.thud)
        start_fall(u, 1)                       -- the landing is soft: it was only a wall
        return
    end
    u.x = x; u.y = y; u.dy = y
end

function flee_dir(u)
    if u.team == 0 then return -home_d end
    return -keep_d
end

function unit_tick(u)
    local st = u.st
    local t = u.t + 1
    u.t = t
    if st == S_WALK then
        local s = u.sub + 2
        if s >= 3 then
            u.sub = s - 3
            walk_step(u)
        else
            u.sub = s
        end
        at_door(u)
    elseif st == S_FALL then
        if u.fell < 8 then do_fall(u, 2) else do_fall(u, 4) end
    elseif st == S_ROPE then do_rope(u)
    elseif st == S_CLIMB then do_climb(u)
    elseif st == S_HALT then if t % 4 == 0 then ground_check(u) end
    elseif st == S_BOW then if t % 4 ~= 0 or ground_check(u) then do_bow(u) end
    elseif st == S_NAIL then if t % 4 ~= 0 or ground_check(u) then do_nail(u) end
    elseif st == S_CHOP then do_chop(u)
    elseif st == S_DOWN then do_down(u)
    elseif st == S_LADDER then
        if t % 4 ~= 1 or ground_check(u) then do_ladder(u) end
    elseif st == S_BASH then do_bash(u)
    elseif st == S_AUGER then
        if t % 4 ~= 1 or ground_check(u) then do_auger(u) end
    elseif st == S_SHRUG then
        if t > 50 then go(u, S_WALK) end
    elseif st == S_FLUNG then do_flung(u)
    elseif st == S_TUSSLE then
        if t > 56 then lose(u, S_FLEE, W_NONE) end
    elseif st == S_SPLAT then
        if t > 90 then u.d = flee_dir(u); go(u, S_FLEE) end
    elseif st == S_YOW then
        if t > 64 then u.d = flee_dir(u); go(u, S_FLEE) end
    elseif st == S_SQUASH then
        if t > 72 then u.d = flee_dir(u); go(u, S_FLEE) end
    elseif st == S_SPLASH then
        if t > 80 then u.on = 0 end
    elseif st == S_FLEE then
        u.x = u.x + u.d * 2
        if t > 50 or u.x < 0 or u.x > 1024 then u.on = 0 end
    elseif st == S_BLOWN then
        u.vy = u.vy + 3
        u.px = u.px + u.vx; u.py = u.py + u.vy
        u.x = u.px // 16; u.y = u.py // 16; u.dy = u.y
        if u.y > 370 then u.on = 0 end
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
    return u.shield > 0 and u.st < S_CHOP and u.guard == from        -- nobody can hack and hide
end

-- on guard with a bow: aim is 0 watching, 1 drawing, 2 resting -----------------------------
function do_bow(u)
    u.at = u.at + 1
    if u.aim == 0 then
        if u.at % 6 == 0 and find_shot(u.x, u.y, 0, 0, true) then
            if shot_x < u.x then u.d = -1 else u.d = 1 end
            u.aim = 1; u.at = 0
            synth.sfx(tunes.creak)
        end
    elseif u.aim == 1 then
        if u.at >= 32 then
            u.aim = 2; u.at = 0
            if find_shot(u.x, u.y, 0, 0, true) then
                if shot_x < u.x then u.d = -1 else u.d = 1 end
                loose(u.x, u.y, u.d, 0)
            end
        end
    elseif u.at >= 95 then u.aim = 0; u.at = 0 end
end

-- barricades: four cells of planks in front of him.  Rivals have to hack through ------------
function do_nail(u)
    if u.t % 16 == 8 then synth.sfx(tunes.knock) end
    if u.t < 64 then return end
    local c, r = (u.x >> 3) + u.d, u.y >> 3
    if solid(c, r) and cell(c, r - 1) == AIR and c > 0 and c < 127 then
        for k = 1, 4 do if cell(c, r - k) == AIR then set_cell(c, r - k, FENCE) end end
        for i = 1, MAXU do                     -- nobody is left standing in it
            local v = U[i]
            if v.on == 1 and v.x >> 3 == c and v.y <= u.y and v.y > u.y - 32 and v.st < S_LOADED then
                if v.team == 0 then v.x = c * 8 + 4 - u.d * 8 else v.x = c * 8 + 4 + u.d * 8 end
            end
        end
    else shout(W_BONK, u.x, u.y - 36) end
    u.d = -u.d
    go(u, S_WALK)
end

function do_chop(u)
    local c, r = (u.x >> 3) + u.d, u.y >> 3
    if u.t % 20 == 10 then
        synth.sfx(tunes.knock)
        fx_add(P_PUFF, 6, 3, u.x + u.d * 8, u.y - 14, -u.d * 6, -6)
    end
    local need = 200
    if u.fork > 0 then need = 110 end
    if cell(c, r - 1) ~= FENCE and cell(c, r - 2) ~= FENCE then go(u, S_WALK)
    elseif u.t >= need then
        for k = 1, 5 do if cell(c, r - k) == FENCE then set_cell(c, r - k, AIR) end end
        shout(W_CRACK, u.x + u.d * 8, u.y - 40); synth.sfx(tunes.thud)
        go(u, S_WALK)
    end
end

-- meetings: a halt turns friends round, sides that meet have words ---------------------------
-- who is on the field right now, in order: LA everybody, LU ours, LR theirs.  Made once a
-- tick; whoever goes off during it still has to be asked for u.on
LA, LU, LR = {}, {}, {}
for i = 1, MAXU do LA[i] = 0; LU[i] = 0; LR[i] = 0 end
na, nu, nr = 0, 0, 0

function roll_call()
    na = 0; nu = 0; nr = 0
    for i = 1, MAXU do
        local u = U[i]
        if u.on == 1 then
            na = na + 1; LA[na] = u
            if u.team == 0 then nu = nu + 1; LU[nu] = u else nr = nr + 1; LR[nr] = u end
        end
    end
end

function can_fight(st) return st == S_WALK or st == S_CHOP or st == S_LADDER end

function clash(a, b)                           -- raider a, rival b; true if a is out of it
    local fa, fb = a.fork > 0, b.fork > 0
    local away = 1
    if b.x < a.x or (b.x == a.x and b.d > 0) then away = -1 end        -- the way from a to b
    local sa = a.shield > 0 and a.guard == away                        -- a shield is no use from behind
    local sb = b.shield > 0 and b.guard == -away and b.st ~= S_CHOP
    if fa and not fb and not sb then
        a.fork = a.fork - 1
        b.d = -b.d
        lose(b, S_YOW, W_POW); synth.sfx(tunes.pow)
        return false
    end
    if fb and not fa and not sa then
        b.fork = b.fork - 1
        a.d = -a.d; a.bricks = 0
        lose(a, S_YOW, W_POW); synth.sfx(tunes.pow)
        return true
    end
    if sa or sb then                           -- nobody gets past a shield held to the front, pitchfork or not
        if b.d == away or (not sa and a.st ~= S_WALK) then return false end   -- (one who stands still gets him from behind)
        if fa and sb then a.fork = a.fork - 1 end
        if fb and sa then b.fork = b.fork - 1 end
        if sa then b.d = away; if b.st ~= S_WALK then go(b, S_WALK) end end
        if sb and a.st == S_WALK then a.d = -away end
        shout(W_CLANG, a.x, a.y - 40); synth.sfx(tunes.clang)
        return false
    end
    go(a, S_TUSSLE); go(b, S_TUSSLE)
    a.bricks = 0; drop_hands(a); drop_hands(b)
    b.x = a.x + 1; b.y = a.y
    shout(W_BIFF, a.x, a.y - 40)
    synth.sfx(tunes.biff)
    return true
end

function meetings()
    for i = 1, nu do
        local a = LU[i]
        if a.on == 1 and a.team == 0 then
            local st = a.st
            if st == S_HALT then
                local ax, ay = a.x, a.y
                for j = 1, nu do
                    local b = LU[j]
                    if b.on == 1 and b.st == S_WALK and b.team == 0 then
                        local dx = (ax - b.x) * b.d
                        if dx > 0 and dx < 11 then
                            local dy = b.y - ay
                            if dy > -20 and dy < 20 and carries(b) == 0 then b.d = -b.d end
                        end
                    end
                end
            end
            if n_rivals > 0 and st < S_LOADED and st ~= S_FALL and st ~= S_ROPE and st ~= S_CLIMB and st ~= S_DOWN then
                local ax, ay = a.x, a.y
                for j = 1, nr do
                    local b = LR[j]
                    if b.on == 1 and b.team == 1 and can_fight(b.st) then
                        local dx, dy = b.x - ax, b.y - ay
                        if dx > -11 and dx < 11 and dy > -14 and dy < 14 and (b.st ~= S_CHOP or dx * b.d >= 0) then    -- not through a barricade
                            if clash(a, b) then break end
                        end
                    end
                end
            end
        end
    end
end

-- jobs ------------------------------------------------------------------------------
function can_do(u, j)
    local st = u.st
    if u.on == 0 or u.team ~= 0 or st >= S_LOADED then return false end
    if j == J_CLIMB then return u.climb == 0 end
    if j == J_RAPPEL then return u.rope == 0 end
    if j == J_TORCH then return u.torch == 0 end
    if j == J_FORK then return u.fork == 0 end
    if j == J_SHIELD then return u.shield == 0 end
    if j == J_LADDER then return u.ladder == 0 and st ~= S_LADDER end
    if st == S_FALL or st == S_ROPE or st == S_CLIMB or st == S_DOWN or st == S_LADDER then return false end
    if j == J_HALT or j == J_BOW then return true end      -- again: at ease
    if j == J_BASH then return st ~= S_BASH and u.bash == 0 end
    if j == J_AUGER then return st ~= S_AUGER end
    if j == J_FENCE then return st ~= S_NAIL end
    return false
end

function at_ease(u, j)                         -- would this job only send him on his way?
    return (j == J_HALT and u.st == S_HALT) or (j == J_BOW and u.st == S_BOW)
end

function costs(u, j)                           -- an archer keeps his bow and can be posted again
    return not at_ease(u, j) and not (j == J_BOW and u.bow > 0)
end

function give_job(u, j)
    if costs(u, j) then job_left[j] = job_left[j] - 1 end
    synth.sfx(tunes.assign)
    if at_ease(u, j) then go(u, S_WALK); return end
    if (u.st == S_HALT and j > J_LADDER and j < J_TORCH) or j == J_FENCE         -- a halt keeps his post, whatever he is handed;
       or (u.st == S_BOW and j ~= J_CLIMB and j ~= J_RAPPEL) then go(u, S_WALK) end   -- an archer needs both hands
    if j == J_HALT or j == J_BASH or j == J_AUGER or j == J_BOW or j == J_FENCE then u.bricks = 0 end
    if j == J_CLIMB then u.climb = 1
    elseif j == J_RAPPEL then u.rope = 1
    elseif j == J_TORCH then drop_hands(u); u.torch = 1
    elseif j == J_FORK then drop_hands(u); u.fork = 3
    elseif j == J_SHIELD then drop_hands(u); u.shield = 1; u.guard = u.d; u.gc = 0
    elseif j == J_LADDER then drop_hands(u); u.ladder = 1
    elseif j == J_HALT then go(u, S_HALT)
    elseif j == J_BOW then drop_hands(u); u.bow = 1; u.aim = 0; u.at = 0; go(u, S_BOW)
    elseif j == J_FENCE then go(u, S_NAIL)
    elseif j == J_BASH then u.bash = 1; if u.st > S_CLIMB and u.st < S_DOWN then go(u, S_WALK) end
    elseif j == J_AUGER then go(u, S_AUGER) end
end

-- drawing ---------------------------------------------------------------------------
function unit_frame(u)
    local st, t = u.st, u.t
    if over == 1 and st == S_WALK and u.team == 0 then return A_CHEER + (play_t // 4 + u.n * 3) % N_CHEER end
    if st == S_WALK then
        local f = ((u.x * u.d) >> 1) % 12
        if u.torch > 0 then return A_WTORCH + f end
        if u.fork > 0 then return A_WFORK + f end
        if u.ladder > 0 then return A_WLADDER + f end
        if u.bow > 0 then return A_WBOW + f end
        if u.shield > 0 then
            if u.guard == 0 then return A_WSHUP + f end
            if u.guard ~= u.d then f = 11 - f end          -- backing away behind it
            return A_WSHIELD + f
        end
        return A_WALK + f
    elseif st == S_HALT then return A_HALT + (t // 6) % N_HALT
    elseif st == S_NAIL then return A_NAIL + (t // 2) % N_NAIL
    elseif st == S_CHOP then return A_BASH + (t // 2) % N_BASH
    elseif st == S_BOW then
        if u.aim == 1 then return A_ADRAW + (u.at * N_ADRAW) // 33 end
        return A_AIDLE + (t // 10) % N_AIDLE
    elseif st == S_FALL then return A_FALL + (t // 3) % N_FALL
    elseif st == S_ROPE then
        if not rope_wall(u) then return A_SLIDE + (t // 4) % N_SLIDE end
        return A_RAPPEL + ((t + 13) % 26) * 6 // 13
    elseif st == S_CLIMB then
        if u.climb > 0 and cell(u.x >> 3, (u.y >> 3) - 1) ~= LADDER then return A_CLIMB + (t // 4) % N_CLIMB end
        return A_RUNGS + (t // 3) % N_RUNGS
    elseif st == S_DOWN then return A_RUNGS + 7 - (t // 3) % N_RUNGS
    elseif st == S_LADDER then
        local f = t // 7
        if f > 5 then f = 5 end
        return A_HEAVE + f
    elseif st == S_BASH then return A_BASH + ((t + 4) // 2) % N_BASH
    elseif st == S_AUGER then return A_AUGER + (t // 3) % N_AUGER
    elseif st == S_SHRUG then return A_SHRUG + (t // 5) % N_SHRUG
    elseif st == S_FLUNG then return A_TUMBLE + (t // 3) % N_TUMBLE
    elseif st == S_BLOWN then return A_TUMBLE + (t // 2) % N_TUMBLE
    elseif st == S_LOADED then return A_IDLE + (t // 4) % N_IDLE
    elseif st == S_SPLAT then
        if t < 16 then return A_SPLAT + t // 4 end
        return A_SPLAT + 4 + (t // 4) % 12
    elseif st == S_YOW then return A_YOW + (t // 3) % N_YOW
    elseif st == S_SQUASH then
        if t < 72 then return A_SQUASH + t // 6 end
        return A_SQUASH + 11
    elseif st == S_SPLASH then return A_SPLASH + (t // 4) % N_SPLASH
    end
    return A_FLEE + (t // 3) % N_FLEE
end

-- ladders on the move, and augers in the ground: drawn before their raiders
function draw_tools(cam)
    for i = 1, na do
        local u = LA[i]
        if u.on == 1 then
            local st, x = u.st, u.x - cam
            if st == S_LADDER then
                local n, k = u.span, u.t
                if k > 40 then k = 40 end
                k = k * k // 16                -- 0..100, faster and faster
                local a = k * 90 // 100        -- from upright to flat
                if n < 0 then n = -n; a = -90 + a end
                if n > 0 and u.span > 0 then a = -90 + a end
                if u.d < 0 then a = -180 - a end
                if u.span < 0 then a = -180 * (1 + u.d) // 2 + u.d * (k * 90 // 100) end
                local h = PROPS[P_LADDER * 6 + 2]
                ioports.gpu.texture = T_PROPS
                ioports.gpu.region = DYN
                ioports.gpu.minX = PROPS[P_LADDER * 6 + 1]
                ioports.gpu.minY = h
                ioports.gpu.maxX = PROPS[P_LADDER * 6 + 1] + n * 8 - 1
                ioports.gpu.maxY = h + 7
                ioports.gpu.hotX = PROPS[P_LADDER * 6 + 1]
                ioports.gpu.hotY = h + 4
                spr(DYN, x + u.d * 4, u.dy - 1, 1, 1, a)
            elseif st == S_ROPE then draw_rope(u, cam)
            elseif u.ladder > 0 and st < S_LOST then
                local bob = (u.x >> 3) & 1
                prop(P_LADDER, x - 56, u.dy - 31 - bob)
            elseif st == S_AUGER then
                local h = u.bricks * 8 + (u.t % 26) * 8 // 26
                if h > 64 then h = 64 end
                if h > 0 then
                    local g = (P_BIT + (u.t // 3) % 4) * 6
                    blit(T_PROPS, PROPS[g + 1], PROPS[g + 2] + 64 - h, 14, h, x - 7, u.y)
                end
            end
        end
    end
end

function draw_team(team, cam)
    ioports.gpu.texture = T_BLACK + team
    for i = 1, na do
        local u = LA[i]
        if u.on == 1 and u.team == team and u.st ~= S_TUSSLE then
            local x = draw_x(u) - cam
            if x > -24 and x < 664 then
                local st, y = u.st, u.dy
                if st == S_LOADED then y = u.by; x = x - u.d * 24 end
                if st == S_FLEE and u.t > 30 then alpha(255 - (u.t - 30) * 12)
                elseif st == S_SPLASH then
                    y = y + u.t // 5
                    if u.t > 50 then alpha(255 - (u.t - 50) * 8) end
                end
                local d = u.d
                if st == S_ROPE then d = -u.rs          -- he faces the wall
                elseif st == S_WALK and u.shield > 0 and u.guard ~= 0 then d = u.guard end
                put_d(unit_frame(u), x, y, d)
                if st == S_FLEE or st == S_SPLASH then opaque() end
            end
        end
    end
end

function draw_badges(cam)                      -- what a raider can do later, and the scuffles
    ioports.gpu.texture = T_PROPS
    for i = 1, na do
        local u = LA[i]
        if u.on == 1 then
            local st, x = u.st, u.x - cam
            if st == S_TUSSLE then
                if u.team == 0 then put(P_SCUFFLE + (u.t // 4) % 8, x + (u.t // 2) % 3 - 1, u.y) end
            elseif u.team == 0 and st < S_LOADED and u.climb + u.rope + u.bash > 0 then
                local y, n = u.dy - 36, u.climb + u.rope + u.bash
                x = x - (n - 1) * 5
                if u.climb > 0 then put(P_BADGE, x, y); x = x + 10 end
                if u.rope > 0 then put(P_BADGE + 1, x, y); x = x + 10 end
                if u.bash > 0 then put(P_BADGE + 2, x, y) end
            end
        end
    end
end
