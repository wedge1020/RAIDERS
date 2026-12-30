-- things.lua: catapults, slingers (K_ARCHER), kegs, levers, boulders, balloons and passing effects

K_CATA, K_ARCHER, K_KEG, K_LOBBER, K_LEVER, K_LAMP = 1, 2, 3, 4, 5, 6
RANGE_VX = { 32, 48, 64 }       -- 1/16 pixel a tick
RANGE_VY = { -84, -90, -96 }    -- about 14, 23 and 33 cells

MAXO, MAXF, MAXB, MAXA, MAXS, MAXT = 14, 48, 6, 12, 8, 14
O, F, B, A, W, TS = {}, {}, {}, {}, {}, {}

f_hi, w_hi, ts_hi = 0, 0, 0     -- the last one of F, W and TS that is in use: no need to look further

function things_init()
    for i = 1, MAXO do O[i] = { gone = 0, gk = 0, ver = 0, lc = 0, lr = 0, k = 0, x = 0, y = 0, d = 1, a = 0, b = 0, c = 0, st = 0, t = 0, u = 0 }; breathe() end
    for i = 1, MAXF do F[i] = { on = 0, g = 0, n = 0, sp = 1, t = 0, px = 0, py = 0, vx = 0, vy = 0 }; breathe() end
    for i = 1, MAXB do B[i] = { on = 0, px = 0, py = 0, vx = 0, vy = 0, t = 0 }; breathe() end
    for i = 1, MAXA do A[i] = { on = 0, team = 1, air = 0, px = 0, py = 0, vx = 0, vy = 0, d = 1 }; breathe() end
    for i = 1, MAXT do TS[i] = { on = 0, x = 0, y = 0, x2 = 0, y2 = 0, n = 1, t = 0, wet = 0 }; breathe() end
    for i = 1, MAXS do W[i] = { on = 0, w = 0, x = 0, y = 0, t = 0 }; breathe() end
end

function things_load(lv)
    f_hi = 0; w_hi = 0; ts_hi = 0; cata_gt = -1
    for i = 1, MAXO do O[i].k = 0 end
    for i = 1, MAXF do F[i].on = 0 end
    for i = 1, MAXB do B[i].on = 0 end
    for i = 1, MAXA do A[i].on = 0 end
    for i = 1, MAXS do W[i].on = 0 end
    for i = 1, MAXT do TS[i].on = 0 end
    local ob = lv.obj
    local n = #ob // 7
    n_cata = 0
    for i = 1, n do
        local o, k = O[i], i * 7 - 6
        o.k = ob[k]; o.x = ob[k + 1]; o.y = ob[k + 2]; o.d = ob[k + 3]
        o.a = ob[k + 4]; o.b = ob[k + 5]; o.c = ob[k + 6]
        o.gone = 0; o.st = 0; o.t = 0; o.u = 0; o.lc = 0; o.lr = 0; o.ver = 0
        if o.k == K_CATA then n_cata = i end
        if o.k == K_LEVER then                 -- a = column, b = top row, c = height of its gate
            for r = o.b, o.b + o.c - 1 do set_cell(o.a, r, STONE) end
        end
    end
end

-- effects ---------------------------------------------------------------------------
function fx_add(g, n, sp, x, y, vx, vy)        -- n frames from region g, sp ticks each
    for i = 1, MAXF do
        local f = F[i]
        if f.on == 0 then
            if i > f_hi then f_hi = i end
            f.on = 1; f.g = g; f.n = n; f.sp = sp; f.t = 0
            f.px = x * 16; f.py = y * 16; f.vx = vx; f.vy = vy
            return
        end
    end
end

function shout(w, x, y)
    if y < 20 then y = 20 end
    for i = 1, w_hi do                         -- the latest word on the spot is the one to read
        local s = W[i]
        if s.on == 1 and s.x - x < 50 and x - s.x < 50 and s.y - y < 16 and y - s.y < 16 then s.on = 0 end
    end
    for i = 1, MAXS do
        local s = W[i]
        if s.on == 0 then if i > w_hi then w_hi = i end; s.on = 1; s.w = w; s.x = x; s.y = y; s.t = 0; return end
    end
end

-- a balloon somebody has thrown by hand: it only has to look right, whoever threw it knows
-- where it lands.  n ticks from x, y to x2, y2, and then it bursts there if wet is 1
function toss(x, y, x2, y2, n, wet)
    for i = 1, MAXT do
        local b = TS[i]
        if b.on == 0 then
            if i > ts_hi then ts_hi = i end
            b.on = 1; b.x = x; b.y = y; b.x2 = x2; b.y2 = y2; b.n = n; b.t = 0; b.wet = wet
            return
        end
    end
end

function toss_xy(b)                            -- where it is now: sets bx, by
    local k = b.t
    bx = b.x + (b.x2 - b.x) * k // b.n
    by = b.y + (b.y2 - b.y) * k // b.n - 36 * k * (b.n - k) // (b.n * b.n)
end

function fx_tick()
    local hi = 0
    for i = 1, ts_hi do
        local b = TS[i]
        if b.on == 1 then
            b.t = b.t + 1
            if b.t >= b.n then
                b.on = 0
                if b.wet == 1 then fx_add(P_WET, 6, 3, b.x2, b.y2, 0, 0) end
            else hi = i end
        end
    end
    ts_hi = hi; hi = 0
    for i = 1, f_hi do
        local f = F[i]
        if f.on == 1 then
            f.t = f.t + 1
            f.px = f.px + f.vx; f.py = f.py + f.vy
            if f.t >= f.n * f.sp then f.on = 0 else hi = i end
        end
    end
    f_hi = hi; hi = 0
    for i = 1, w_hi do
        local s = W[i]
        if s.on == 1 then
            s.t = s.t + 1
            if s.t < 12 then s.y = s.y - 1 end
            if s.t > 54 then s.on = 0 else hi = i end
        end
    end
    w_hi = hi
end

-- bangs -----------------------------------------------------------------------------
function crater(x, y, rad, everything)         -- rad in pixels
    local c0, c1, r0, r1 = (x - rad) // 8, (x + rad) // 8, (y - rad) // 8, (y + rad) // 8
    if c0 < 0 then c0 = 0 end
    if c1 > LASTC then c1 = LASTC end
    if r0 < 0 then r0 = 0 end
    if r1 > 39 then r1 = 39 end
    local rr = rad * rad
    bulk = 1
    for r = r0, r1 do
        local a, b = 999, -1                   -- the first and the last cell that goes in this row
        for c = c0, c1 do
            local dx, dy = c * 8 + 4 - x, r * 8 + 4 - y
            if dx * dx + dy * dy <= rr then
                local k = C[r * 256 + c + 1]
                if k == EARTH or ((k == WOOD or k == PLANK or k == LADDER or k == WALL or k == ROPE or k == LINE) and BURN[r * 256 + c + 1] == 0) then
                    set_cell(c, r, AIR)
                    if c < a then a = c end
                    b = c
                end
            end
        end
        if b >= 0 then for q = r - 1, r + 1 do touch_row(a, q); touch_row(b, q) end end
    end
    bulk = 0
    for r = r0, r1 + 3 do
        if r < 40 then for c = c0, c1 do set_node(c, r) end end
    end
end

function blow(u, x)
    local away = 1
    if u.x < x then away = -1 end
    u.px = u.x * 16; u.py = u.y * 16; u.vx = away * (26 + (u.n % 3) * 12); u.vy = -92 - (u.n % 4) * 8
    lose(u, S_BLOWN, W_NONE)
end

function explode(x, y)
    crater(x, y - 8, 52, 1)
    fx_add(P_BOOM, 8, 4, x, y - 16, 0, 0)
    for i = 0, 7 do fx_add(P_PUFF, 6, 7, x + (i - 4) * 9, y - 12, (i - 4) * 7, -16 - (i % 3) * 6) end
    shout(W_BOOM, x, y - 60)
    synth.sfx(tunes.boom)
    shake = 24
    for i = 1, MAXU do
        local u = U[i]
        if u.on == 1 and u.st < S_TOWER then
            local dx, dy = u.x - x, u.y - y
            if dx * dx + dy * dy < 3100 then blow(u, x) end
        end
    end
    for i = 1, MAXO do
        local o = O[i]
        if o.k == K_ARCHER and o.st < 9 and o.x - x < 56 and x - o.x < 56 and o.y - y < 40 and y - o.y < 40 then o.st = 9; o.t = 0 end
    end
    keg_near(x, y)
end

function keg_near(x, y)                        -- fire at x, y reaches a keg
    for i = 1, MAXO do
        local o = O[i]
        if o.k == K_KEG and o.st == 0 then
            local dx, dy = o.x - x, o.y - y
            if dx > -18 and dx < 18 and dy > -18 and dy < 18 then light_keg(o) end
        end
    end
end

function light_keg(o)
    o.st = 1; o.t = 0
    shout(W_HISS, o.x, o.y - 36)
    synth.sfx(tunes.fuse)
end

-- every kind of thing, once a tick -----------------------------------------------------
function things_tick()
    for i = 1, MAXO do
        local o = O[i]
        local k = o.k
        if k > 0 then
            o.t = o.t + 1
            if k == K_CATA then cata_tick(o)
            elseif k == K_ARCHER then archer_tick(o)
            elseif k == K_KEG then
                if o.st == 1 then
                    if o.t % 6 == 0 then fx_add(P_SPARK, 3, 4, o.x + 5, o.y - 22, 0, -8) end
                    if o.t >= 110 then o.k = 0; explode(o.x, o.y) end
                end
            elseif k == K_LOBBER then lobber_tick(o)
            elseif k == K_LEVER then lever_tick(o)
            elseif k == K_LAMP then lamp_tick(o) end
        end
    end
    boulders_tick()
    arrows_tick()
end

function on_spot(u, o, w)
    local dx = u.x - o.x
    return dx >= -w and dx <= w and u.y == o.y
end

function board(u, o)                           -- the way on is through the air
    if o.st ~= 0 then go(u, S_IDLE); u.wait = 8; return end
    u.d = o.d
    go(u, S_LOADED)
    o.u = u.i; o.st = 1; o.t = 0
    synth.sfx(tunes.creak)
end

cata_gt = -1                    -- when a catapult was last looked at again

function cata_tick(o)
    if o.ver ~= ver and gt - ver_t > 3 and cata_gt ~= gt then cata_gt = gt; cata_aim(o) end        -- one a tick: it is a lot of sums
    if o.st == 1 then
        local u = U[o.u]
        if u.on == 0 or u.st ~= S_LOADED then o.st = 0; return end
        u.by = u.y - 21
        if o.t >= 24 then
            u.px = o.x * 16; u.py = (o.y - 24) * 16
            u.vx = RANGE_VX[o.a] * o.d; u.vy = RANGE_VY[o.a]
            u.y = o.y - 24; u.dy = u.y; u.x = o.x
            go(u, S_FLUNG)
            o.st = 2; o.t = 0
            shout(W_TWANG, o.x, o.y - 50)
            synth.sfx(tunes.twang)
        end
    elseif o.st == 2 and o.t > 22 then o.st = 0; o.t = 0 end
end

function cata_aim(o)                           -- lc, lr: the node its present range throws to, or 0; by the same sums as do_flung()
    local d, was, wer = o.d, o.lc, o.lr
    local px, py, vx, vy = o.x * 16, (o.y - 24) * 16, RANGE_VX[o.a] * d, RANGE_VY[o.a]
    local ox = o.x
    o.ver = ver; o.lc = 0; o.lr = 0
    for i = 1, 200 do
        vy = vy + 3
        if vy > 110 then vy = 110 end
        px = px + vx; py = py + vy
        local x, y = px // 16, py // 16
        if x < 6 then x = 6 end
        if x > WIDE - 7 then x = WIDE - 7 end
        local c, r = x >> 3, y // 8
        if y > 330 or (vy > 0 and cell(c, r) == MOAT) then break end
        if vy > 0 and solid(c, r) and not solid(c, r - 1) then
            if node_at(c, r) == 1 then o.lc = c; o.lr = r end
            break
        end
        if solid((x + d * 5) >> 3, (y - 12) // 8) or solid(c, (y - 4) // 8) or (vy < 0 and solid(c, (y - 24) // 8)) then
            c = ox >> 3; r = ((y + 7) // 8)            -- against a wall and down it
            while r < 40 and cell(c, r) == AIR do r = r + 1 end
            if node_at(c, r) == 1 then o.lc = c; o.lr = r end
            break
        end
        ox = x
    end
    if o.lc ~= was or o.lr ~= wer then ver = ver + 1; o.ver = ver end
end

-- slingshots: balloons shot flat, and ones shot high to come down on somebody ----------------------------
function loft_speed(x, y, tx, ty, lead)        -- sets loft_vx, loft_vy; false if something is in the way
    local dx = tx - x
    if dx < 0 then dx = -dx end
    local t = 38 + dx // 7
    tx = tx + lead * 2 * t // 3                -- where he will be by then
    loft_vx = (tx - x) * 16 // t
    loft_vy = (ty - 22 - (y - 20)) * 16 // t - 3 * t // 2
    local px, py = x * 16, (y - 20) * 16
    for i = 3, t - 5, 3 do                     -- where the arrow will be after i ticks
        if solid((px + loft_vx * i) // 128, (py + loft_vy * i + 3 * i * (i + 1) // 2) // 128) then return false end
    end
    return true
end

function flat_line(x, y, tx, ty, d)            -- level with each other and nothing between
    local dx = (tx - x) * d
    if dx < 6 or dx > 184 then return false end
    if ty - y < -12 or ty - y > 12 then return false end
    local r, c, e = (y - 14) >> 3, x >> 3, tx >> 3
    while c ~= e do
        if solid(c, r) then return false end
        c = c + d
    end
    return true
end

-- the nearest thing for the archer at x, y of this team to shoot at.  d = 0 lets him turn
-- round.  Sets shot_x, and shot_air, shot_vx, shot_vy when it has to go over the top
function find_shot(x, y, team, d, loft)
    local best = 201
    local them, n = LU, nu
    if team == 0 then them = LR; n = nr end
    for j = 1, n + MAXO do
        local tx, ty, lead, ok = 0, 0, 0, false
        if j <= n then
            local u = them[j]
            tx = u.x - x                       -- nearer than the best so far, and on the right side?
            if tx < best and tx > -best and tx * d >= 0 and u.on == 1 and u.free == 0 and u.st < S_TOWER and u.st ~= S_LOADED and u.st ~= S_FIGHT and u.st ~= S_FLUNG and u.st ~= S_PRONE then
                ok = true; tx = u.x; ty = u.y
                if u.st == S_WALK then lead = u.d end
            end
        elseif team == 0 then
            local o = O[j - n]
            if (o.k == K_ARCHER or o.k == K_LOBBER) and o.st < 9 then ok = true; tx = o.x; ty = o.y end
        end
        if ok and team == 0 and n_unlit > 0 and hall_at(tx, ty) > 0 then ok = false end          -- nobody shoots at what he cannot see
        if ok then
            local dx, s = tx - x, 1
            if dx < 0 then dx = -dx; s = -1 end
            if dx < best and s * d >= 0 then
                if flat_line(x, y, tx, ty, s) then shot_x = tx; shot_air = 0; best = dx
                elseif loft and dx > 20 and ty - y > -56 then
                    if loft_speed(x, y, tx + s * 5, ty, lead) then      -- a little long: he may be up against a wall
                        shot_x = tx; shot_air = 1; best = dx
                        shot_vx = loft_vx; shot_vy = loft_vy
                    end
                end
            end
        end
    end
    return best < 201
end

function loose(x, y, d, team)                  -- let go, at what find_shot() found
    for i = 1, MAXA do
        local a = A[i]
        if a.on == 0 then
            a.on = 1; a.team = team; a.d = d; a.air = shot_air
            if shot_air == 1 then
                a.px = x * 16; a.py = (y - 20) * 16; a.vx = shot_vx; a.vy = shot_vy
            else
                a.px = (x + d * 14) * 16; a.py = (y - 17) * 16; a.vx = d * 80; a.vy = 0
            end
            break
        end
    end
    synth.sfx(tunes.arrow)
end

function beset(o)                              -- somebody with balloons to spare is in range, or a shield is upon him
    local x = o.x
    for j = 1, nu do
        local u = LU[j]
        local dx = u.x - x
        if dx < 52 and dx > -52 and u.on == 1 and u.hang == 0 and u.st < S_LOADED and u.y - o.y < 10 and o.y - u.y < 10 then
            if dx < 13 and dx > -13 and u.shield > 0 and u.guard ~= 0 then return true end
            if u.pluck > 1 and not blocked(u.x, o.x, o.y) then
                toss(u.x, u.y - 22, o.x, o.y - 15, 14, 1)
                return true
            end
        end
    end
    return false
end

function archer_tick(o)                        -- st 0 ready, 1 drawing, 2 resting, 9 leaving; a = 1: shoots high too
    if o.st < 9 then
        if beset(o) then archer_out(o); return end
    end
    if o.st == 0 then
        if o.t % 4 == 0 and find_shot(o.x, o.y, 1, o.d, o.a == 1) then
            o.st = 1; o.t = 0
            synth.sfx(tunes.creak)
        end
    elseif o.st == 1 then
        if o.t >= 32 then
            o.st = 2; o.t = 0
            if not find_shot(o.x, o.y, 1, o.d, o.a == 1) then shot_air = 0 end
            loose(o.x, o.y, o.d, 1)
        end
    elseif o.st == 2 then
        if o.t >= 150 then o.st = 0; o.t = 0 end
    elseif o.t > 60 then o.k = 0 end
end

function archer_out(o)                         -- a slinger or a catapult crew is caught
    o.st = 9; o.t = 0
    r_held = r_held + 1
    o.gone = gt; o.gk = o.k
    shout(W_SPLAT, o.x, o.y - 40); synth.sfx(tunes.splash)
end

function arrow_hits(a, x, y)
    for j = 1, na do
        local u = LA[j]
        if u.on == 1 and u.team ~= a.team and u.free == 0 and u.st < S_TOWER then
            local dx, dy = u.x - x, u.y - y
            local tall = 28
            if u.st == S_PRONE then tall = 12 end
            if dx > -7 and dx < 7 and dy > 2 and dy < tall then
                local from = -a.d
                if a.air == 1 then from = 0 end
                if covered(u, from) then
                    shout(W_PLINK, u.x, u.y - 40); synth.sfx(tunes.plink)
                    fx_add(P_WET, 6, 3, x, y, 0, 0)
                else
                    fx_add(P_WET, 6, 3, x, y, 0, 0)
                    if u.hang > 0 then knock_off(u, W_SOAKED) else lose(u, S_SOAK, W_SOAKED) end; synth.sfx(tunes.splash)
                end
                return true
            end
        end
    end
    if a.team == 0 then
        for j = 1, MAXO do
            local o = O[j]
            if (o.k == K_ARCHER or o.k == K_LOBBER) and o.st < 9 then
                local ox = o.x
                if o.k == K_LOBBER then ox = ox - o.d * 34 end
                local dx, dy = ox - x, o.y - y
                if dx > -8 and dx < 8 and dy > 2 and dy < 28 then archer_out(o); return true end
            end
        end
    end
    return false
end

function arrows_tick()
    for i = 1, MAXA do
        local a = A[i]
        if a.on == 1 then
            if a.air == 1 then a.vy = a.vy + 3 end
            a.px = a.px + a.vx; a.py = a.py + a.vy
            local x, y = a.px // 16, a.py // 16
            if x < 0 or x >= WIDE or y > 330 then a.on = 0
            elseif solid(x >> 3, y // 8) then
                a.on = 0
                fx_add(P_WET, 6, 3, x, y, 0, 0)
            elseif arrow_hits(a, x, y) then a.on = 0 end
        end
    end
end

function lobber_tick(o)                        -- a, b = speed, c = ticks between boulders
    if o.st == 9 then return end
    if beset(o) then archer_out(o); return end
    if o.t >= o.c then
        o.t = 0
        for i = 1, MAXB do
            local b = B[i]
            if b.on == 0 then
                b.on = 1; b.px = o.x * 16; b.py = (o.y - 30) * 16; b.vx = o.a; b.vy = o.b; b.t = 0
                break
            end
        end
        shout(W_TWANG, o.x, o.y - 50); synth.sfx(tunes.twang)
    end
end

function bounced(b, x, y)                      -- off a shield held overhead
    if b.vy <= 0 then return false end
    for j = 1, nu do
        local u = LU[j]
        if u.on == 1 and u.shield > 0 and u.team == 0 and u.x - x < 14 and x - u.x < 14 and u.y - y > 18 and u.y - y < 40 and covered(u, 0) then
            b.vx = -b.vx // 2; b.vy = -70
            shout(W_CLANG, x, y - 24); synth.sfx(tunes.clang)
            fx_add(P_SPARK, 3, 4, x, y, 0, 0)
            return true
        end
    end
    return false
end

function boulders_tick()
    for i = 1, MAXB do
        local b = B[i]
        if b.on > 0 then
            b.t = b.t + 1
            b.vy = b.vy + 3
            b.px = b.px + b.vx; b.py = b.py + b.vy
            local x, y = b.px // 16, b.py // 16
            if x < 0 or x >= WIDE or y > 330 then b.on = 0
            elseif b.on == 2 or bounced(b, x, y) then b.on = 2       -- spent: it only has to fall off the screen
            elseif cell(x >> 3, y // 8) == MOAT then
                b.on = 0
                shout(W_SPLOSH, x, y - 20); synth.sfx(tunes.splash)
            elseif solid(x >> 3, y // 8) then
                b.on = 0
                crater(x, y, 21, 0)
                shake = 10
                shout(W_BONK, x, y - 24); synth.sfx(tunes.thud)
                for q = 0, 4 do fx_add(P_PUFF, 6, 5, x + (q - 2) * 8, y - 2, (q - 2) * 9, -10) end
                for j = 1, MAXU do
                    local u = U[j]
                    if u.on == 1 and u.st < S_TOWER and u.x - x < 17 and x - u.x < 17 and u.y - y < 30 and y - u.y < 14 and not covered(u, 0) then
                        if u.hang > 0 then knock_off(u, W_BONK) else lose(u, S_SQUASH, W_NONE) end
                    end
                end
            end
        end
    end
end

function lever_tick(o)
    if o.st == 0 then
        for j = 1, nu do
            local u = LU[j]
            if u.on == 1 and u.team == 0 and u.st == S_WALK and on_spot(u, o, 3) then
                o.st = 1; o.t = 0
                shout(W_CLANG, o.a * 8 + 4, o.b * 8 - 6)
                synth.sfx(tunes.gate)
                break
            end
        end
    elseif o.st == 1 then
        if o.t >= 30 then
            o.st = 2
            for r = o.b, o.b + o.c - 1 do set_cell(o.a, r, AIR) end
        end
    end
end

-- drawing -----------------------------------------------------------------------------
function draw_things(cam)
    for i = 1, MAXO do
        local o = O[i]
        local k = o.k
        if k > 0 and k ~= K_LAMP then
            local x = o.x - cam
            if k == K_LEVER then
                prop(P_LEVER + (o.st > 0 and 1 or 0), x, o.y)
                local h, gx = o.c * 8, o.a * 8 - cam
                if o.st == 1 then h = h - o.t * h // 34 end
                if o.st == 2 then h = 5 end
                if gx > -16 and gx < 650 then
                    blit(T_PROPS, PX[P_GATE + 1], PY[P_GATE + 1] + 64 - h, 14, h, gx - 3, o.b * 8)
                end
            elseif x > -50 and x < 690 then
                if k == K_CATA then
                    local f = 0
                    if o.st == 2 then f = 7 - o.t // 3 end
                    if o.st == 2 and o.t < 4 then f = 4 + o.t end
                    if f < 0 then f = 0 end
                    ioports.gpu.texture = T_PROPS
                    put_d(P_CATA + f, x, o.y, o.d)
                elseif k == K_LOBBER then
                    local f = 0
                    if o.t < 21 and o.st == 0 then f = 7 - o.t // 3 end
                    ioports.gpu.texture = T_PROPS
                    put_d(P_LOBBER + f, x, o.y, o.d)
                    if o.st == 0 then
                        if o.t > 40 then put(P_ROCK, x - o.d * 24, o.y - 26) end
                        ioports.gpu.texture = T_WHITE
                        if o.t < 24 then put_d(A_LEVER + o.t // 4, x - o.d * 34, o.y, o.d) else put_d(A_IDLE + (o.t // 9) % 8, x - o.d * 34, o.y, o.d) end
                    elseif o.t < 60 then
                        ioports.gpu.texture = T_WHITE
                        put_d(A_SOAKED + (o.t // 4) % N_SOAKED, x - o.d * 34, o.y, o.d)
                    end
                elseif k == K_KEG then
                    local j = 0
                    if o.st == 1 and o.t > 60 then j = (o.t // 3) % 2 end
                    prop(P_KEG, x + j, o.y)
                else
                    ioports.gpu.texture = T_WHITE
                    if o.st == 1 then put_d(A_ADRAW + o.t // 6, x, o.y, o.d)
                    elseif o.st == 9 then put_d(A_SOAKED + (o.t // 4) % N_SOAKED, x, o.y, o.d)
                    else put_d(A_AIDLE + (o.t // 10) % N_AIDLE, x, o.y, o.d) end
                end
            end
        end
    end
end

function draw_flying(cam)
    ioports.gpu.texture = T_PROPS
    for i = 1, MAXB do
        local b = B[i]
        if b.on > 0 then put(P_ROCK + (b.t // 4) % 4, b.px // 16 - cam, b.py // 16) end
    end
    for i = 1, MAXA do
        local a = A[i]
        if a.on == 1 then
            put(P_BALLOON + (gt // 3) % 4, a.px // 16 - cam, a.py // 16)
        end
    end
    for i = 1, ts_hi do
        local b = TS[i]
        if b.on == 1 then toss_xy(b); put(P_BALLOON + (b.t // 2) % 4, bx - cam, by) end
    end
    for i = 1, f_hi do
        local f = F[i]
        if f.on == 1 then
            local x = f.px // 16 - cam
            if x > -60 and x < 700 then put(f.g + f.t // f.sp, x, f.py // 16) end
        end
    end
    for i = 1, w_hi do
        local s = W[i]
        if s.on == 1 then
            local x = s.x - cam
            if x > -60 and x < 700 then
                if s.t > 42 then alpha(255 - (s.t - 42) * 20) end
                put(P_SHOUT + lang * SHOUT_COUNT + s.w, x, s.y)
                if s.t > 42 then opaque() end
            end
        end
    end
end

-- where a catapult at its present range would throw: dots, by the same sums as do_flung()
function draw_arc(o, cam)
    local px, py, vx, vy = o.x * 16, (o.y - 24) * 16, RANGE_VX[o.a] * o.d, RANGE_VY[o.a]
    ioports.gpu.texture = T_PROPS
    for i = 1, 160 do
        vy = vy + 3
        if vy > 110 then vy = 110 end
        px = px + vx; py = py + vy
        local x, y = px // 16, py // 16
        if solid(x >> 3, y // 8) or y > 320 or cell(x >> 3, y // 8) == MOAT then
            put(P_CROSS, x - cam, y)
            return
        end
        if (i + play_t // 4) % 5 == 0 then put(P_DOT, x - cam, y) end
    end
end
