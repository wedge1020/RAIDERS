-- castle.lua: the roofs of the two castles, where the flags fly, and the two prisons
--
-- RF[1] is ours, RF[2] theirs.  A man who goes in at the door (S_TOWER) climbs the stairs unseen,
-- comes out on the roof at one end, and has to win a duel with every guard up there, one at a
-- time, before he can run to the middle and take the flag down.  Then he leaves the way he came.
-- Their guards are LV.guards; ours are the lookouts, a third of whoever is at home.
-- u.at: 0 on the stairs, 1 up and facing them, 2 running for the flag, 3 on the way down, 4 back
-- to the stairs with it.  u.off is how far from the middle he is.  A roof is at ys at its ends and
-- yc in the middle; LV.front ones are drawn behind their battlements.
--
-- PR[1] is our prison, where rivals sit, PR[2] theirs.  Everybody caught ends up there, however
-- it happened, and all of them are free when one of their own, whoever comes by, has fumbled with
-- the knots for UNTIE ticks.  It is the same for both sides; a balloon stops him, and the next one
-- begins again.  Taking a flag frees nobody.  The freed have no balloons: they run home, touch no flag, and nobody bothers with them
-- (u.free).  Ours who are home again can be sent out like anybody else.  Theirs march again too
-- in levels with again = 1; in the others they have had enough.

RF, PR = {}, {}

function castle_init()
    for i = 1, 2 do
        RF[i] = { x = 0, ys = 0, yc = 0, ym = 0, hw = 44, d = 1, front = 1, u = 0, t = 0, wet = 0, wx = 0, wy = 0, n = 0 }
        PR[i] = { x = 0, y = 0, d = 1, w = 0, u = 0 }      -- w: ticks left at the knots, by unit u
    end
    r_guard, n_held, r_held, left_at = 0, 0, 0, 0
end

function castle_load()
    local s = LV.roofs
    for i = 1, 2 do
        local f, k = RF[i], i * 5 - 5
        f.x = s[k + 1]; f.ys = s[k + 2]; f.yc = s[k + 3]; f.hw = s[k + 4]; f.front = s[k + 5]
        f.u = 0; f.t = 0; f.wet = 0
    end
    RF[1].d = home_d; RF[2].d = keep_d
    r_guard = LV.guards
    n_held, r_held, left_at = LV.held, LV.rheld, 0            -- some levels begin with prisoners
    for i = 1, 2 do                            -- the wall is 48 lower than the middle tower, or as low as the gate lets it
        local f, y = RF[i], home_y
        if i == 2 then y = keep_y end
        f.ym = f.yc + 48
        if f.ym > y - 53 then f.ym = y - 53 end
    end
    PR[1].w = 0; PR[2].w = 0
    prison_spot(PR[1], home_x, home_y, home_d)
    prison_spot(PR[2], keep_x, keep_y, keep_d)             -- where a claim crew comes by
    if LV.jx > 0 then local p = PR[2]; p.x = LV.jx; p.y = LV.jy; p.d = LV.jd end         -- or a dungeon
end

function floor_run(x, y, d)                    -- how far level ground goes from the door, up to a point
    local c, r, n = x >> 3, y >> 3, 0
    while n < 21 and floor_at(c + d * (n + 1), r) do n = n + 1 end
    return n
end

function prison_spot(p, x, y, d)               -- past the camp fire, or as far as there is room; else behind the door
    local n = floor_run(x, y, d)
    if n < 11 then
        local m = floor_run(x, y, -d)
        if m > n then n = m; d = -d end
    end
    p.x = ((x >> 3) + d * (n - 3)) * 8 + 4; p.y = y; p.d = d
    if n < 5 then p.x = x end
end

function guards_up(k)
    if k == 2 then return r_guard end
    return watch_of(men_home)
end

function enter_castle(u, k)
    go(u, S_TOWER)
    u.at = 0; u.roof = k; u.off = RF[k].d * RF[k].hw
end

function off_y(f, off)
    if off < 0 then off = -off end
    if off <= 12 then return f.yc end
    if off >= 32 then return f.ys end
    return f.yc + (f.ys - f.yc) * (off - 12) // 20
end

GUARD_AT = { 50, 0, 23, 37 }    -- the far tower, the middle one, the wall between them, the far tower again
GUARD_FLAT = { 100, 30, 64, 0 } -- the same for a flat roof, in hundredths of its half width
function guard_off(f, i)                       -- where guard i stands: the end away from the stairs is theirs
    if f.front == 1 and i == 2 then return -8 end          -- beside the pole, where the flag does not hide him
    if f.front == 1 then return -f.d * GUARD_AT[i] end
    return -f.d * f.hw * GUARD_FLAT[i] // 100
end

function do_tower(u)
    local f, t, k = RF[u.roof], u.t, u.roof
    local fl = FL[k]
    if u.at == 0 then
        if t >= 46 then u.at = 1; u.t = 0 end
        return
    end
    if u.at == 1 then
        if f.u ~= u.i then
            local v = U[1]
            if f.u > 0 then v = U[f.u] end
            if f.u == 0 or v.on == 0 or v.st ~= S_TOWER or v.roof ~= k or v.at ~= 1 then f.u = u.i; f.t = 0 end
            return
        end
        local g = guards_up(k)
        if g == 0 then
            f.u = 0; u.t = 0
            if fl.st == F_BASE and (u.team == 1 or u.job == J_CLAIM) and taken == 0 then u.at = 2 else u.at = 3 end
            return
        end
        f.t = f.t + 1
        local x, y = f.x + u.off, off_y(f, u.off) - 22
        if g > 4 then g = 4 end
        local o = guard_off(f, g)
        local z, w = f.x + o, guard_y(f, g) - 22
        if f.t == 1 then shout(W_HEY, x, y - 18) end
        if f.t == 21 then
            synth.sfx(tunes.arrow)
            toss(x, y, z, w + 8, 18, 1)
            if u.pluck < 2 then toss(z, w, x, y + 8, 18, 1) else toss(z, w, x + f.d * 26, y + 20, 22, 1) end
        elseif f.t == 40 then
            synth.sfx(tunes.splash)
            f.t = 0
            if k == 2 then r_guard = r_guard - 1; r_held = r_held + 1
            else men_home = men_home - 1; n_lost = n_lost + 1; n_held = n_held + 1 end
            f.wet = 50; f.wx = o; f.wy = w + 22
            u.pluck = u.pluck - 1; u.spent = 1
            shout(W_SPLAT, z, w - 18)
            if u.pluck <= 0 then u.up = k; f.u = 0; lose(u, S_SOAK, W_NONE); shout(W_SOAKED, x, y - 18) end
        end
        return
    end
    if u.at == 2 then
        if fl.st ~= F_BASE then u.at = 3; u.t = 0; return end
        if u.off > 0 then u.off = u.off - 1 elseif u.off < 0 then u.off = u.off + 1 end
        if u.off == 0 and t % 60 > 12 then
            flag_take(k, u.i)
            go(u, S_TOWER)
            u.at = 4
        end
    elseif u.at == 4 then
        u.off = u.off + f.d
        if u.off * f.d >= f.hw then u.at = 3; u.t = 0 end
    elseif t >= 40 then
        if k == 2 and left_at == 0 and carries(u) == 2 then left_at = gt end
        if carries(u) == 0 then done(u) end
        go(u, S_IDLE)
    end
end

-- prisoners ---------------------------------------------------------------------------
function set_free(team)                        -- they run home, one after the other
    local k, p = n_held, PR[2 - team]
    if team == 1 then k = r_held end
    if k == 0 then return end
    shout(W_FREE, p.x, p.y - 44)
    synth.sfx(tunes.assign)
    for i = 1, k do
        local u = unit_new(team, p.x + (i % 3 - 1) * 8, p.y, -p.d, 60 + i)
        if u == nil then return end
        u.free = 1; u.spent = 1; u.wait = i * 14
        go(u, S_IDLE)
        if team == 0 then n_held = n_held - 1; n_lost = n_lost - 1
        else r_held = r_held - 1; n_rivals = n_rivals + 1 end
    end
end

function guard_y(f, i)
    if f.front == 1 and i == 3 then return f.ym end
    return off_y(f, guard_off(f, i))
end

UNTIE = 120

function prisons_tick()                        -- has one of their own come for them?
    if gt % 6 ~= 0 or over > 0 then return end
    if r_held > 0 then knots(PR[1], LR, nr, 1) else PR[1].w = 0 end
    if n_held > 0 then knots(PR[2], LU, nu, 0) else PR[2].w = 0 end
end

function knots(p, l, n, team)                  -- l: the n men of that team who are out
    if p.w > 0 then                            -- one of them is at it; whoever soaks him stops it
        local v = U[p.u]
        if v.on == 1 and v.st == S_IDLE and v.team == team then
            p.w = p.w - 6
            if p.w <= 0 then p.w = 0; v.wait = 0; set_free(team) end
            return
        end
        p.w = 0
    end
    for i = 1, n do
        local v = l[i]
        if (v.st == S_WALK or v.st == S_IDLE or v.st == S_POST or v.st == S_BOW) and at_post(v, p) then
            p.w = UNTIE; p.u = v.i
            shout(W_PSST, v.x, v.y - 34)
            snap(v); go(v, S_IDLE); v.wait = UNTIE + 6
            if v.x > p.x - p.d then v.d = -1 else v.d = 1 end          -- towards the first of them
            return
        end
    end
end

function at_post(u, p)                         -- by the stake, or anywhere along the row of them
    if u.on == 0 or u.free > 0 or u.st >= S_LOADED or carries(u) > 0 then return false end
    local dx, dy = (u.x - p.x) * p.d, u.y - p.y
    return dx > -40 and dx < 21 and dy > -10 and dy < 10
end

-- drawing -----------------------------------------------------------------------------
function draw_prisons(cam)
    for k = 1, 2 do
        local p, n = PR[k], n_held
        if k == 1 then n = r_held end
        local x = p.x - cam
        if x > -60 and x < 700 and (k == 2 or n > 0 or LV.rn > 0) then
            prop(P_STAKE, x + p.d * 18, p.y)
            ioports.gpu.texture = T_BLACK + 2 - k
            local apart = 11
            if n > 5 then apart = 48 // n end
            if apart < 3 then apart = 3 end
            for i = 1, n do put_d(A_TIED + (play_t // 9 + i * 3) % N_TIED, x + p.d * (10 - i * apart), p.y, 1 - i % 2 * 2) end
            if p.w > 0 then                    -- how far he is with the knots
                x = U[p.u].x - cam
                rectfill(x - 15, p.y - 44, x + 15, p.y - 38, rgba(18, 17, 15))
                rectfill(x - 13, p.y - 42, x + 13, p.y - 40, rgba(246, 241, 230))
                rectfill(x - 13, p.y - 42, x - 13 + (UNTIE - p.w) * 26 // UNTIE, p.y - 40, rgba(230, 86, 24))
            end
        end
    end
end

function draw_roof(k, cam)
    local f = RF[k]
    local x0 = f.x - cam
    if x0 < -90 or x0 > 730 then return end
    local n, busy = guards_up(k), f.u > 0
    if busy then
        local v = U[f.u]
        busy = v.on == 1 and v.st == S_TOWER and v.at == 1 and v.roof == k
    end
    -- the flag, on its pole or on a staff of its own
    if FL[k].st == F_BASE and (k == 1 or taken == 0) and (k == 2 or LV.phys == 0) then
        if f.front == 1 then prop(P_FLAG1 + (k - 1) * 8 + (play_t // 6) % 8, x0 + 1, f.yc - 24)
        else prop(P_BANNER1 + (k - 1) * 6 + (play_t // 6) % 6, x0, f.yc) end
    end
    ioports.gpu.texture = T_BLACK + k - 1
    if n > 4 then n = 4 end
    for i = 1, n do
        local at, d = guard_off(f, i), -f.d
        local g = A_GUARD + (play_t // 6 + i * 3) % N_GUARD
        if busy then
            d = f.d                                        -- all eyes on the stairs
            if i == n and f.t > 10 then g = A_THROW + throw_at(f.t - 10) end
        else
            if i % 2 == 0 then d = -d end
            if i % 3 == 2 then g = A_AIDLE + (play_t // 10) % N_AIDLE end
        end
        put_d(g, x0 + at, guard_y(f, i), d)
    end
    if f.wet > 0 then
        if f.wet < 16 then alpha(f.wet * 15) end
        put_d(A_SOAKED + (play_t // 4) % N_SOAKED, x0 + f.wx, f.wy, f.d)
        opaque()
    end
    local q = 0
    for i = 1, na do
        local u = LA[i]
        if u.on == 1 and u.roof == k and (u.up == k or u.st == S_TOWER and u.at ~= 0 and u.at ~= 3) then
            ioports.gpu.texture = T_BLACK + u.team
            local x, d, g = u.off, -f.d, A_IDLE + (u.t // 7) % N_IDLE
            if u.st == S_SOAK then g = unit_frame(u, 0)
            elseif u.at == 1 then
                if u.i == f.u then if f.t > 10 then g = A_THROW + throw_at(f.t - 10) else g = A_GUARD end
                else q = q + 1; x = x + (q % 2 * 14 - 7) * f.d end
            elseif u.at == 2 and u.off ~= 0 then g = A_RUN + (u.t // 3) % N_RUN
            elseif u.at == 4 then
                g = A_RUN + (u.t // 3) % N_RUN; d = f.d
                prop(P_BANNER1 + (k - 1) * 6 + (play_t // 6) % 6, x0 + x - d * 4, off_y(f, x) - 9)
                ioports.gpu.texture = T_BLACK + u.team
            end
            local y, a = off_y(f, x), x
            if a < 0 then a = -a end
            if f.front == 1 and a > 12 and a < 32 then     -- from one tower to the other: a leap
                y = y - (a - 12) * (32 - a) // 9
                g = A_RUN + 2
            end
            put_d(g, x0 + x, y, d)
        end
    end
end
