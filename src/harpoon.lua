-- harpoon.lua: a rope shot across, and whoever hangs on it
--
-- A harpoon bites into earth or wood, never into stone.  From where it was fired, a gun on a post, a
-- rope runs straight to it, ROPE_Y above the feet of whoever crosses it hand over hand.  In the grid
-- his way is a run of LINE cells: nodes like any other, but nothing to stand on, and nothing in the
-- air minds them.  Whoever hangs there has no hand free: no throwing, no shield, and a balloon
-- knocks him off.  He can let go where that is no deeper than anybody can drop.  Where the harpoon sits just
-- under an edge the last bit of the rope hangs down there (ROPE cells), and he climbs up it.
--
-- A rope is cut when what holds it is gone, on either side, or when somebody sets fire to it.  It is
-- there for everybody, whoever shot it.  And bats: one that flutters past makes him stop and wave.

LINE = 9                        -- a kind of cell, like those in ground.lua
MAXL = 4
ROPE_Y = 28                     -- pixels from the feet to the rope
REACH = 44                      -- cells it flies, at most, and no steeper than one up in one along
HL = {}
n_line, n_hang = 0, 0           -- ropes in use, or being shot; and how many hang on them

function harpoons_init()
    for i = 1, MAXL do
        HL[i] = { st = 0, c = 0, r = 0, n = 0, d = 1, c2 = 0, r2 = 0, up = 0, k = 0, a = 0, b = 0, t = 0 }
    end
end

function harpoons_clear()
    for i = 1, MAXL do HL[i].st = 0 end
    n_line = 0; n_hang = 0
end

-- st 1 flying, k cells so far; 2 there; 3 burning: a and b are the first and last cell of it that are left
function line_row(h, k) return h.r + ((h.r2 - h.r) * k * 2 + h.n) // (h.n * 2) end       -- the row his feet are at, k cells along

-- is the way free from the node (c, r), n cells along in direction d, to row r2?  How many cells of it are over nothing
function line_free(c, r, n, d, r2)
    local over = 0
    hq_tries = hq_tries + 1
    local m = ((r + r2) // 2) * 256 + c + d * (n // 2) + 1
    if C[m - 512] ~= AIR and C[m - 256] ~= AIR then return 0 end          -- something in the middle: the usual thing, indoors
    for k = 0, n do
        local q = r + ((r2 - r) * k * 2 + n) // (n * 2)
        local x = c + d * k
        local i = q * 256 + x + 1
        if q < 5 or q > 39 or x < 1 or x >= LASTC then return 0 end
        if C[i - 256] ~= AIR or C[i - 512] ~= AIR or C[i - 768] ~= AIR or C[i - 1024] ~= AIR then return 0 end
        if C[i] == AIR then over = over + 1
        elseif NODE[i] ~= 1 or C[i] > 4 then return 0 end
    end
    return over
end

-- the nearest place to shoot at the face (c, r) from, flying in direction d.  Sets hp_c, hp_r; true if there is one
hp_from = 5                     -- how far off to begin looking; gun_place() leaves it where it has got to when it had enough

function gun_place(c, r, d, home, tries)
    local e, low = c - d, r + 4                -- where he will hang when he has got there
    for n = hp_from, REACH do
        if hq_tries > tries then hp_from = n; hq_more = 1; return false end
        local x = e - d * n
        if x < 2 or x > LASTC - 2 then return false end
        local m = FLOORS[x + 2]
        if m ~= 0 then
            local best = 99
            local a, b = low - n, low + n
            if a < 5 then a = 5 end
            if b > 38 then b = 38 end
            if a & 1 == 1 then a = a - 1 end
            for q = a, b, 2 do
                if m & (1 << (q >> 1)) ~= 0 then
                    for s = q, q + 1 do
                        local i = s * 256 + x + 1
                        local far = s - low
                        if far < 0 then far = -far end
                        if far < best and far <= n and NODE[i] == 1 and C[i] > 0 and C[i] < 5 and (home.st ~= 3 or dist(home, x, s) >= 0)
                            and line_free(x, s, n, d, low) > 2 then best = far; hp_c = x; hp_r = s end
                    end
                end
            end
            if best < 99 then return true end
        end
    end
    return false
end

-- spot() for a harpoon: the wall or the edge nearest to x, y that one can be shot at
hq_q, hq_at = {}, {}          -- what there is to shoot at, how near, and which cell

function spot_harpoon(x, y, team, tries)
    local c0, r0 = x >> 3, y >> 3
    local a, b, top, low = c0 - 7, c0 + 7, r0 - 6, r0 + 6
    if a < 2 then a = 2 end
    if b > LASTC - 2 then b = LASTC - 2 end
    if top < 3 then top = 3 end
    if low > 34 then low = 34 end
    local home, n = FD[FH + team], 0
    for r = top, low do
        for c = a, b do
            local i = r * 256 + c + 1
            if C[i] == EARTH or C[i] == WOOD then
                for d = -1, 1, 2 do
                    if C[i - d] == AIR then
                        local up, j = 0, i - d + 1024           -- a floor to land on, or an edge to climb over
                        local ok = NODE[j] == 1 and C[j] > 0 and C[j] < 5
                        if not ok and NODE[i] == 1 and C[i - d + 256] == AIR and C[i - d + 512] == AIR and C[i - d + 768] == AIR and C[j] == AIR then up = 1; ok = true end
                        if ok then
                            local dx, dy = c * 8 + 4 - x, r * 8 + 4 - y
                            local q = dx * dx + dy * dy * 2
                            if q < sp_q then
                                n = n + 1
                                hq_q[n] = q; hq_at[n] = i * 4 + up * 2 + (d + 1) // 2
                            end
                        end
                    end
                end
            end
        end
    end
    hq_n = n; hq_team = team; hq_most = sp_q; hp_from = 5
    return harpoon_search(tries)
end

-- the nearest that somebody can shoot at: finding out is what takes long.  After `tries` lines looked along
-- it stops, with hq_more = 1: harpoon_search() goes on from there
hq_n, hq_team, hq_most, hq_more, hq_tries = 0, 0, 0, 0, 0

function harpoon_search(tries)
    local home, n = FD[FH + hq_team], hq_n
    hq_more = 0; hq_tries = 0; sp_c = 0; sp_o = 0
    while true do
        local k = 0
        sp_q = hq_most
        for m = 1, n do
            if hq_q[m] < sp_q then k = m; sp_q = hq_q[m] end
        end
        if k == 0 then return sp_c > 0 end
        local q = hq_at[k]
        local i, d = q >> 2, (q & 1) * 2 - 1
        local c, r = (i - 1) & 255, (i - 1) >> 8
        if gun_place(c, r, d, home, tries) then
            sp_c = hp_c; sp_r = hp_r; sp_d = d; sp_c2 = c - d; sp_r2 = r + 4; sp_h = (q >> 1) & 1
            sp_x = c * 8 + 4; sp_y = r * 8 + 4
            return true
        end
        if hq_more == 1 then return false end
        hq_q[k] = 99999999; hp_from = 5
    end
end

-- where the bottom of the rope's last bit goes: cells change here, without a new look for the rows to paint
function set_line(c, r, k)
    C[r * 256 + c + 1] = k
    CLIMB[c + 2] = CLIMB[c + 2] | 2
    set_node(c, r)
end

function harpoon_fire(o)                       -- false: all of them are in use, or somebody was quicker
    if line_free(o.c, o.r, (o.c2 - o.c) * o.d, o.d, o.r2) < 3 then return false end
    for i = 1, MAXL do
        local h = HL[i]
        if h.st == 0 then
            h.st = 1; h.c = o.c; h.r = o.r; h.d = o.d; h.c2 = o.c2; h.r2 = o.r2; h.up = o.h; h.k = 0; h.t = 0
            h.n = (o.c2 - o.c) * o.d
            h.a = 0; h.b = h.n
            n_line = n_line + 1
            return true
        end
    end
    return false
end

function harpoon_cut(h)                        -- all that is left of it comes down, and so does whoever hangs there
    for k = h.a, h.b do
        local c, r = h.c + h.d * k, line_row(h, k)
        if cell(c, r) == LINE then set_line(c, r, AIR) end
    end
    if h.up == 1 and h.st > 1 then
        for r = h.r2 - 4, h.r2 - 1 do if cell(h.c2, r) == ROPE then set_cell(h.c2, r, AIR) end end
    end
    ver = ver + 1; ver_t = gt
    h.st = 0
    n_line = n_line - 1
end

function harpoon_light(h, far)                 -- far: at the wall
    if h.st ~= 2 then return end
    h.st = 3; h.t = 0; h.k = far
    synth.sfx(tunes.ignite)
end

function held_fast(h)                          -- is everything still there that it hangs from?
    local k = cell(h.c2 + h.d, h.r2 - 4)
    return (k == EARTH or k == WOOD) and solid(h.c, h.r)
end

function harpoons_tick()
    if n_line == 0 then return end
    for i = 1, MAXL do
        local h = HL[i]
        if h.st > 0 then
            h.t = h.t + 1
            if h.st == 1 then harpoon_flies(h)
            elseif h.st == 2 then
                if h.t % 8 == 0 then
                    if not held_fast(h) then harpoon_cut(h); shout(W_TWANG, h.c2 * 8, h.r2 * 8 - 40); synth.sfx(tunes.twang)
                    else
                        for k = h.t // 8 % 8, h.n, 8 do    -- a blast may have torn it: an eighth of the cells at a time
                            if cell(h.c + h.d * k, line_row(h, k)) == AIR then harpoon_cut(h); break end
                        end
                    end
                end
            elseif h.t % 3 == 0 then           -- it burns, from one end to the other
                local k = h.a
                if h.k == 1 then k = h.b; h.b = k - 1 else h.a = k + 1 end
                local c, r = h.c + h.d * k, line_row(h, k)
                if cell(c, r) == LINE then set_line(c, r, AIR); ver = ver + 1; ver_t = gt end
                if h.a > h.b then harpoon_cut(h) end
            end
        end
    end
    n_hang = 0
    for i = 1, na do if LA[i].hang > 0 and LA[i].on == 1 then n_hang = n_hang + 1 end end
end

function harpoon_flies(h)
    for q = 1, 3 do
        h.k = h.k + 1
        if h.k > h.n then break end
        local c, r = h.c + h.d * h.k, line_row(h, h.k)
        local k = cell(c, r)
        if k == AIR then set_line(c, r, LINE)
        elseif not solid(c, r) then h.b = h.k - 1; harpoon_cut(h); return end           -- something new is in the way
    end
    if h.k < h.n then return end
    if not held_fast(h) then harpoon_cut(h); return end
    if h.up == 1 then for r = h.r2 - 4, h.r2 - 1 do if cell(h.c2, r) == AIR then set_cell(h.c2, r, ROPE) end end end
    h.st = 2; h.t = 0
    ver = ver + 1; ver_t = gt
    shout(W_TWANG, h.c2 * 8 + 4, h.r2 * 8 - 48)
    synth.sfx(tunes.thud); synth.sfx(tunes.plink)
end

function line_at(c, r)                         -- which rope is this cell the way along?  0: none
    for i = 1, MAXL do
        local h = HL[i]
        if h.st > 0 then
            local k = (c - h.c) * h.d
            if k >= 0 and k <= h.n and line_row(h, k) == r then return i end
        end
    end
    return 0
end

function let_go(c, r)                          -- the row whoever lets go of the rope at c, r lands on; 0: nowhere good
    if CLIMB[c + 2] & 2 == 0 or cell(c, r) ~= LINE then return 0 end
    for h = 1, DROP do
        local q = cell(c, r + h)
        if (q > 0 and q < 5) or q == WALL then return r + h end
        if q ~= AIR then return 0 end
    end
    return 0
end

function knock_off(u, word)                    -- a balloon, a rock: down he goes, and out of sight
    if u.st >= S_LOST then return end
    u.px = u.x * 16; u.py = u.y * 16; u.vx = -u.d * 10; u.vy = -20
    shout(word, u.x, u.y - 36)
    lose(u, S_BLOWN, W_NONE)
end

-- men with balloons, and somebody of the other side on a rope before them.  He cannot throw back: that is no duel
function pelt()
    if n_hang == 0 then return end
    for i = 1, na do
        local v = LA[i]
        if (v.hang > 0 or v.hit > 0) and v.on == 1 and v.free == 0 and v.st < S_PRONE then
            if v.hit > 0 then
                v.hit = v.hit - 2
                if v.hit <= 0 then v.hit = 0; synth.sfx(tunes.splash); knock_off(v, W_SOAKED) end
            else
                for j = 1, na do
                    local u = LA[j]
                    local dx = u.x - v.x
                    if dx < RANGE and dx > -RANGE and u.team ~= v.team and u.on == 1 and u.hang == 0 and u.free == 0 and free_to_fight(u.st)
                        and u.y - v.y < 40 and v.y - u.y < 40 and not (blocked(u.x, v.x, u.y) and blocked(u.x, v.x, v.y)) then
                        v.hit = 14
                        if dx > 0 then u.d = -1 else u.d = 1 end
                        hold_up(u); u.wait = 30
                        toss(u.x, u.y - 22, v.x, v.y - 15, 14, 1); synth.sfx(tunes.arrow)
                        if u.pluck > 1 then u.pluck = u.pluck - 1; u.spent = 1 end
                        break
                    end
                end
            end
        end
    end
end

SHOO = 70                       -- ticks he waves a bat away
function bat_near(b)                           -- b flies past: does it bother anybody?
    local x, y = b.x >> 3, b.y >> 3
    for i = 1, na do
        local u = LA[i]
        if u.hang > 0 and u.on == 1 and u.calm < gt and u.x - x < 22 and x - u.x < 22 and u.y - y < 60 and y - u.y < 12 then
            u.wave = SHOO; u.calm = gt + SHOO + 150
            shout(W_SHOO, u.x, u.y - 40)
            synth.sfx(tunes.bats)
        end
    end
end

-- drawing ------------------------------------------------------------------------------
function rope_y(h, x)                          -- the height of the rope at x
    local x0 = h.c * 8 + 4
    return h.r * 8 - ROPE_Y + (h.r2 - h.r) * 8 * (x - x0) // (h.n * 8 * h.d)
end

function draw_cord(x, y, z, w)                 -- a rope from x, y to z, w
    local dx, dy = float(z - x), float(w - y)
    spr(P_CORD, x, y, math.sqrt(dx * dx + dy * dy) / 64.0, 1, math.deg(math.atan2(dy, dx)))
end

function draw_harpoons(cam)
    if n_line == 0 then return end
    ioports.gpu.texture = T_PROPS
    for i = 1, MAXL do
        local h = HL[i]
        if h.st > 0 then
            local d = h.d
            local x, z = h.c * 8 + 4, h.c2 * 8 + 4 + d * 4
            local from, to = x, z
            if h.st == 1 then to = x + (h.k * 8 + 4) * d end
            if h.st == 3 then
                if h.k == 0 then from = x + h.a * 8 * d else to = x + h.b * 8 * d end
            end
            if (x > cam - 20 or z > cam - 20) and (x < cam + 660 or z < cam + 660) then
                draw_cord(from - cam, rope_y(h, from), to - cam, rope_y(h, to))
                put_d(P_GUN, x - cam, h.r * 8, d)
                if h.st ~= 3 or h.k == 0 then put_d(P_DART, to - cam, rope_y(h, to), d) end
                if h.st == 3 then
                    local f = from
                    if h.k == 1 then f = to end
                    put(P_FLAME + play_t // 4 % 8, f - cam, rope_y(h, f) + 4)
                end
            end
        end
    end
end
