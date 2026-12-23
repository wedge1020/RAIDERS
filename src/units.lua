-- units.lua: raiders (team 0, ink) and rivals (team 1, paper)
--
-- Everybody is a table from one pool, made once.  x, y are the feet in level
-- pixels; dy is the height they are drawn at, which follows y smoothly up steps.

S_WALK, S_FALL, S_FLOAT, S_CLIMB, S_SHIELD, S_BUILD, S_BASH, S_DIG, S_SHRUG = 1, 2, 3, 4, 5, 6, 7, 8, 9
S_LOADED, S_FLUNG, S_TUSSLE = 10, 11, 12
S_LOST = 13                     -- from here on the raider is out of the game
S_SPLAT, S_YOW, S_SQUASH, S_SPLASH, S_BLOWN, S_FLEE = 13, 14, 15, 16, 17, 18
J_CLIMB, J_BROLLY, J_SHIELD, J_BUILD, J_BASH, J_DIG, J_TORCH, J_FORK = 1, 2, 3, 4, 5, 6, 7, 8
W_NONE, W_BONK, W_YOW, W_TWANG, W_CLANG, W_SPLOSH, W_BIFF, W_POW, W_OOF, W_BOOM, W_HISS, W_WHEE, W_PLINK = -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11

MAXU = 40
SAFE_FALL = 90                  -- pixels; more than this and it is stars and birdies
U = {}

function units_init()
    for i = 1, MAXU do
        U[i] = { on = 0, team = 0, st = 0, t = 0, x = 0, y = 0, d = 1, dy = 0, sub = 0, fell = 0, soft = 0, n = 0,
                 climb = 0, brolly = 0, torch = 0, fork = 0, bash = 0, bricks = 0, px = 0, py = 0, vx = 0, vy = 0, by = 0 }
    end
end

function units_clear()
    for i = 1, MAXU do U[i].on = 0 end
end

function unit_new(team, x, y, d, n)
    for i = 1, MAXU do
        local u = U[i]
        if u.on == 0 then
            u.on = 1; u.team = team; u.st = S_WALK; u.t = 0; u.x = x; u.y = y; u.dy = y; u.d = d
            u.sub = 0; u.fell = 0; u.soft = 0; u.n = n; u.climb = 0; u.brolly = 0; u.torch = 0; u.fork = 0; u.bash = 0; u.bricks = 0; u.by = 0
            return u
        end
    end
    return nil
end

function go(u, st) u.st = st; u.t = 0 end

function lose(u, st, word)
    if u.st >= S_LOST then return end
    if u.team == 0 then n_lost = n_lost + 1; n_field = n_field - 1 else n_rivals = n_rivals - 1 end
    u.torch = 0; u.fork = 0
    go(u, st)
    if word >= 0 then shout(word, u.x, u.y - 36) end
end

function start_fall(u, soft)
    u.fell = 0; u.soft = soft; u.bricks = 0
    go(u, S_FALL)
end

-- a wall in front, at column c: torch it, bash it, climb it, or turn round
function meet_wall(u, c, r)
    if u.torch > 0 then
        for k = 1, 3 do ignite(c, r - k) end
    end
    if u.bash > 0 then
        if (cell(c, r - 1) == EARTH or cell(c, r - 2) == EARTH) and cell(c, r - 2) ~= STONE and cell(c, r - 1) ~= STONE then
            u.bash = 0
            go(u, S_BASH)
            return
        end
    end
    if u.climb > 0 and not solid(u.x >> 3, r - 4) then
        go(u, S_CLIMB)
        return
    end
    u.d = -u.d
end

function ground_check(u)                       -- true while there is something to stand on
    local c, r = u.x >> 3, u.y >> 3
    if solid(c, r) then return true end
    if u.st == S_WALK and solid(c, r + 1) then u.y = u.y + 8; return true end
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
        if low then u.y = u.y - 8 end
    end
    u.x = nx
    if ground_check(u) and u.torch > 0 then
        r = u.y >> 3
        local k = cell(c, r)
        if k == WOOD or k == PLANK then ignite(c, r) end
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
    if u.st == S_FALL and u.brolly > 0 and u.fell >= 24 then go(u, S_FLOAT) end
end

function do_build(u)
    local t = u.t
    if t % 26 == 13 then synth.sfx(tunes.knock) end
    if t % 26 ~= 0 then return end
    local d, r = u.d, u.y >> 3
    local c = u.x >> 3
    local c1, c2 = c + d, c + d + d
    if solid(c1, r - 2) or solid(c2, r - 2) or solid(c2, r - 3) or solid(c2, r - 4) or c2 < 1 or c2 > 126 then
        u.bricks = 0; go(u, S_WALK); shout(W_BONK, u.x, u.y - 36)
        return
    end
    if u.bricks > 0 and hard(c1, r) and hard(c2, r) then
        u.bricks = 0; go(u, S_WALK)
        return
    end
    if not solid(c1, r - 1) then set_cell(c1, r - 1, PLANK) end
    if not solid(c2, r - 1) then set_cell(c2, r - 1, PLANK) end
    u.x = c2 * 8 + 4
    u.y = u.y - 8
    u.bricks = u.bricks + 1
    if u.bricks > 7 then synth.sfx(tunes.tink) end
    if u.bricks >= 10 then u.bricks = 0; go(u, S_SHRUG) end
end

function do_bash(u)
    local d, r, x = u.d, u.y >> 3, u.x
    local c = (x >> 3) + d
    if u.t % 20 == 8 then                      -- the pick lands
        local got, stop = false, false
        for k = 1, 4 do
            local kind = cell(c, r - k)
            if kind == EARTH then dig_cell(c, r - k); got = true
            elseif kind > 1 and kind < 5 and k < 4 then stop = true end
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

function do_dig(u)
    if u.t % 28 ~= 0 then return end
    local c, r = u.x >> 3, u.y >> 3
    local k = cell(c, r)
    if k == EARTH then
        dig_cell(c - 1, r); dig_cell(c, r); dig_cell(c + 1, r)
        u.y = u.y + 8
        synth.sfx(tunes.dig)
        fx_add(P_PUFF, 6, 4, u.x - 8, u.y - 8, -8, -10)
        if not solid(c, r + 1) then start_fall(u, 0) end
    else
        shout(W_CLANG, u.x, u.y - 36); synth.sfx(tunes.clang)
        go(u, S_WALK)
    end
end

function do_climb(u)
    if u.t % 2 == 1 then return end
    local y = u.y - 1
    u.y = y
    if (y & 7) == 0 then
        local r, c = y >> 3, (u.x >> 3) + u.d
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
        if u.team == 0 then
            local dx = u.x - keep_x
            if dx > -4 and dx < 4 and u.y >= keep_y - 8 and u.y <= keep_y + 8 then raid_in(u) end
        else
            local dx = u.x - home_x
            if dx > -4 and dx < 4 and u.y >= home_y - 8 and u.y <= home_y + 8 then rival_in(u) end
        end
    elseif st == S_FALL then
        if u.fell < 8 then do_fall(u, 2) else do_fall(u, 4) end
    elseif st == S_FLOAT then do_fall(u, 1)
    elseif st == S_CLIMB then do_climb(u)
    elseif st == S_SHIELD then if t % 4 == 0 then ground_check(u) end
    elseif st == S_BUILD then
        if t % 4 ~= 1 or ground_check(u) then do_build(u) end
    elseif st == S_BASH then do_bash(u)
    elseif st == S_DIG then do_dig(u)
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
    local dy = u.dy
    if dy ~= u.y then                          -- ease the drawn height towards the feet
        local e = u.y - dy
        if e > 16 or e < -16 or st == S_FALL then dy = u.y
        elseif e > 0 then dy = dy + 1
        else dy = dy - 1 end
        u.dy = dy
    end
end

-- meetings: shields turn walkers round, sides that meet have words -------------------
function meetings()
    for i = 1, MAXU do
        local a = U[i]
        if a.on == 1 and a.team == 0 then
            local st = a.st
            if st == S_SHIELD then
                local ax, ay = a.x, a.y
                for j = 1, MAXU do
                    local b = U[j]
                    if b.on == 1 and b.st == S_WALK then
                        local dx = (ax - b.x) * b.d
                        if dx > 0 and dx < 11 then
                            local dy = b.y - ay
                            if dy > -20 and dy < 20 then b.d = -b.d end
                        end
                    end
                end
            elseif n_rivals > 0 and st < S_LOADED and st ~= S_FALL and st ~= S_FLOAT and st ~= S_CLIMB then
                local ax, ay = a.x, a.y
                for j = 1, MAXU do
                    local b = U[j]
                    if b.on == 1 and b.team == 1 and b.st == S_WALK then
                        local dx, dy = b.x - ax, b.y - ay
                        if dx > -11 and dx < 11 and dy > -14 and dy < 14 then
                            if a.fork > 0 then
                                a.fork = a.fork - 1
                                b.d = -b.d
                                lose(b, S_YOW, W_POW)
                                synth.sfx(tunes.pow)
                            else
                                a.torch = 0
                                go(a, S_TUSSLE); go(b, S_TUSSLE)
                                a.bricks = 0
                                b.x = ax + 1; b.y = ay
                                shout(W_BIFF, ax, ay - 40)
                                synth.sfx(tunes.biff)
                                break
                            end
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
    if j == J_CLIMB then return u.climb == 0 and st ~= S_SHIELD end
    if j == J_BROLLY then return u.brolly == 0 and st ~= S_SHIELD end
    if j == J_TORCH then return u.torch == 0 and st ~= S_SHIELD end
    if j == J_FORK then return u.fork == 0 and st ~= S_SHIELD end
    if st == S_FALL or st == S_FLOAT or st == S_CLIMB then return false end
    if j == J_SHIELD then return true end      -- again on a shield: at ease
    if j == J_BUILD then return st ~= S_BUILD end
    if j == J_BASH then return st ~= S_BASH and u.bash == 0 end
    if j == J_DIG then return st ~= S_DIG end
    return false
end

function give_job(u, j)
    if u.st == S_SHIELD then
        go(u, S_WALK)
        if j == J_SHIELD then synth.sfx(tunes.assign); return true end   -- costs nothing
    end
    if j == J_SHIELD or j == J_BUILD or j == J_BASH or j == J_DIG then u.bricks = 0 end
    if j == J_CLIMB then u.climb = 1
    elseif j == J_BROLLY then u.brolly = 1
    elseif j == J_TORCH then u.torch = 1; u.fork = 0
    elseif j == J_FORK then u.fork = 3; u.torch = 0
    elseif j == J_SHIELD then go(u, S_SHIELD)
    elseif j == J_BUILD then go(u, S_BUILD)
    elseif j == J_BASH then u.bash = 1; if u.st > S_FLOAT and u.st < S_LOADED then go(u, S_WALK) end
    elseif j == J_DIG then go(u, S_DIG) end
    job_left[j] = job_left[j] - 1
    synth.sfx(tunes.assign)
    return true
end

-- drawing ---------------------------------------------------------------------------
function unit_frame(u)
    local st, t = u.st, u.t
    if st == S_WALK then
        local f = ((u.x * u.d) >> 1) % 12
        if u.torch > 0 then return A_WTORCH + f end
        if u.fork > 0 then return A_WFORK + f end
        return A_WALK + f
    elseif st == S_SHIELD then return A_SHIELD + (t // 7) % N_SHIELD
    elseif st == S_FALL then return A_FALL + (t // 3) % N_FALL
    elseif st == S_FLOAT then return A_FLOAT + (t // 6) % N_FLOAT
    elseif st == S_CLIMB then return A_CLIMB + (t // 4) % N_CLIMB
    elseif st == S_BUILD then return A_BUILD + (t * 14 // 26) % N_BUILD
    elseif st == S_BASH then return A_BASH + ((t + 4) // 2) % N_BASH
    elseif st == S_DIG then return A_DIG + (t * 10 // 28) % N_DIG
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

function draw_team(team, cam)
    ioports.gpu.texture = T_BLACK + team
    for i = 1, MAXU do
        local u = U[i]
        if u.on == 1 and u.team == team and u.st ~= S_TUSSLE then
            local x = u.x - cam
            if x > -24 and x < 664 then
                local st, y = u.st, u.dy
                if st == S_LOADED then y = u.by; x = x - u.d * 24 end
                if st == S_FLEE and u.t > 30 then alpha(255 - (u.t - 30) * 12)
                elseif st == S_SPLASH then
                    y = y + u.t // 5
                    if u.t > 50 then alpha(255 - (u.t - 50) * 8) end
                end
                put_d(unit_frame(u), x, y, u.d)
                if st == S_FLEE or st == S_SPLASH then opaque() end
            end
        end
    end
end

function draw_badges(cam)                      -- what a raider can do later, and the scuffles
    ioports.gpu.texture = T_PROPS
    for i = 1, MAXU do
        local u = U[i]
        if u.on == 1 then
            local st, x = u.st, u.x - cam
            if st == S_TUSSLE then
                if u.team == 0 then put(P_SCUFFLE + (u.t // 4) % 8, x + (u.t // 2) % 3 - 1, u.y) end
            elseif u.team == 0 and st < S_LOADED and u.climb + u.brolly + u.bash > 0 then
                local y, n = u.dy - 36, u.climb + u.brolly + u.bash
                x = x - (n - 1) * 5
                if u.climb > 0 then put(P_BADGE, x, y); x = x + 10 end
                if u.brolly > 0 then put(P_BADGE + 1, x, y); x = x + 10 end
                if u.bash > 0 then put(P_BADGE + 2, x, y) end
            end
        end
    end
end
