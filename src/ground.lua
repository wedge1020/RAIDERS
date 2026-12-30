-- ground.lua: the grid of cells: 40 rows of 128, or of 256 in a wide level
--
-- The ground is put together from pieces of a few sheets that all levels share: tools/gen_art.py
-- makes the list, and ground_load turns it into regions of the GPU, which remembers them.  After
-- that a piece costs a region number and a draw, however large it is.
--
-- Digging never changes the pieces: a cell
-- that is gone is painted over, with the earth behind it (hole 1) or with the sky
-- (hole 2) or a castle's back wall (hole 3).  Each row keeps a short list of the runs to paint, made again only when
-- the row changes, so a level full of tunnels stays cheap.

AIR, EARTH, STONE, WOOD, PLANK, MOAT, LADDER, WALL, ROPE = 0, 1, 2, 3, 4, 5, 6, 7, 8
-- PLANK is a ladder laid flat: a floor.  LADDER is one standing: air with rungs, and ROPE is
-- the same with a rope.  WALL is what our builders put up: stone, but it can be dug and hacked

-- In memory a row is always 256 cells apart from the next; a level that is only 128 wide leaves the
-- other half alone.  In ROM the right half of a wide level lies under its left half.
WIDE, LASTC = 1024, 127         -- how wide this level is, in pixels, and its last column
C = {}                          -- kind of every cell, [r * 256 + c + 1]
HOLE = {}                       -- 0 untouched, 1 dug earth, 2 burnt wood, 3 either, inside a castle
BURN = {}                       -- burning now
FLOORS = {}                     -- per column c, at c + 2: a bit for every two rows with a floor in them (src/path.lua); a bit too many does no harm
CLIMB = {}                      -- the same way: 1 if there has been a ladder or a rope in that column, + 2 if a harpoon's
rows_dirty = 0                  -- 1: some RD is
RL, RN, RD, RLO, RHI = {}, {}, {}, {}, {}  -- per row: runs, words used, dirty, changed span
FCOL, FROW, FAGE = {}, {}, {}         -- fires: column, row, age
MAXFIRE = 96

function breathe()                             -- in a long job at the start: is it time for the next frame?
    if system.cycles() > LOAD_MOST then system.wait() end
end

function ground_init()
    for i = 1, 10240 do
        C[i] = 0; HOLE[i] = 0; BURN[i] = 0
        if i & 255 == 0 then breathe() end
    end
    for c = 1, 258 do FLOORS[c] = 0; CLIMB[c] = 0 end
    for r = 1, 40 do RL[r] = {}; RN[r] = 0; RD[r] = 0; RLO[r] = 255; RHI[r] = 0 end
    for i = 1, MAXFIRE do FCOL[i] = 0; FROW[i] = 0; FAGE[i] = -1 end
    views_init()
end

function in_rom(c, r)                          -- a cell as the level has it: + 10 inside a castle, + 20 a node
    if c > 127 then return tilemap.get(GRID, c - 128, ground_top + r + 40) end
    return tilemap.get(GRID, c, ground_top + r)
end

GP = { 0, 0, 0 }                -- pieces of this level on T_WALL, T_DECO and T_GROUND, in the order they are drawn

GX, GV, GN = { {}, {}, {} }, { {}, {}, {} }, { {}, {}, {} }      -- in a wide level, for each sheet: from where to where every piece is, and the ones in view, and how many
GVIEWS = 22                     -- for every 64th cam: 0, 64, ... 1408

function views_init()
    for k = 1, 3 do for q = 1, GVIEWS + 1 do GV[k][q] = {}; GN[k][q] = 0 end end
end

function views_load()                          -- which pieces can be seen from each of them, and up to 64 further on?
    for k = 1, 3 do
        local p, v, s = GX[k], GV[k], GN[k]
        for q = 1, GVIEWS + 1 do s[q] = 0 end
        for i = 0, GP[k] - 1 do
            local a, b = (p[i * 2 + 1] - 712) // 64 + 1, (p[i * 2 + 2] + 8) // 64
            if a < 0 then a = 0 end
            if b > GVIEWS then b = GVIEWS end
            for q = a + 1, b + 1 do
                local n = s[q] + 1
                s[q] = n; v[q][n] = i
            end
            if i & 15 == 0 then breathe() end
        end
    end
end

function draw_wide(cam)
    local q = (cam >> 6) + 1
    for k = 1, 3 do
        ioports.gpu.texture = T_WALL + k - 1
        local p, v = GX[k], GV[k][q]
        for j = 1, GN[k][q] do
            local i = v[j]
            ioports.gpu.region = i
            ioports.gpu.x = (p[i * 2 + 1] & -1024) - cam
            ioports.gpu.draw()
        end
    end
end

function ground_pieces(n)                      -- a region whose hot spot is where the world begins
    local q = tilemap.get(PIECES, 0, n - 1)
    for k = 1, 3 do
        GP[k] = tilemap.get(PIECES, k, n - 1)
        ioports.gpu.texture = T_WALL + k - 1
        for i = 0, GP[k] - 1 do
            local sx, sy = tilemap.get(PIECES, 1, q), tilemap.get(PIECES, 2, q)
            ioports.gpu.region = i
            ioports.gpu.minX = sx
            ioports.gpu.minY = sy
            ioports.gpu.maxX = sx + tilemap.get(PIECES, 3, q) - 1
            ioports.gpu.maxY = sy + tilemap.get(PIECES, 4, q) - 1
            local x = tilemap.get(PIECES, 5, q)
            if WIDE > 1024 then                -- too many to draw them all: remember where they are; and a hot spot can only be so far away
                local p = GX[k]
                p[i * 2 + 1] = x; p[i * 2 + 2] = x + tilemap.get(PIECES, 3, q)
                x = x & 1023
            end
            ioports.gpu.hotX = sx - x
            ioports.gpu.hotY = sy - tilemap.get(PIECES, 6, q)
            q = q + 1
            if i & 31 == 31 then breathe(); ioports.gpu.texture = T_WALL + k - 1 end
        end
    end
end

LOAD_MOST = 180000              -- cycles of a frame that reading a level may use

function ground_load(n)
    ground_pieces(n)
    if WIDE > 1024 then views_load() end
    ground_top = LV.top                        -- the row of GRID where it begins
    for c = 1, 258 do FLOORS[c] = 0; CLIMB[c] = 0 end
    for r = 0, 39 do
        if system.cycles() > LOAD_MOST then system.wait() end      -- the rest in the next frame: the music goes on meanwhile
        local bit = 1 << (r >> 1)
        local i, x, y = r * 256 + 1, 0, ground_top + r
        for c = 0, LASTC do                    -- most cells are what they were in the last level, and asking is cheaper than telling
            if c == 128 then x = -128; y = y + 40; if system.cycles() > LOAD_MOST then system.wait() end end
            local k, e = tilemap.get(GRID, c + x, y), 0      -- + 10: inside a castle, + 20: a node (src/path.lua)
            if k > 19 then e = 1; FLOORS[c + 2] = FLOORS[c + 2] | bit end
            k = k % 10
            if C[i] ~= k then C[i] = k end
            if NODE[i] ~= e then NODE[i] = e end
            i = i + 1
        end
        for c = RLO[r + 1], RHI[r + 1] do HOLE[r * 256 + c + 1] = 0 end          -- only what the last level has changed
        RN[r + 1] = 0; RD[r + 1] = 0; RLO[r + 1] = 255; RHI[r + 1] = 0
    end
    for i = 1, MAXFIRE do
        if FAGE[i] >= 0 then BURN[FROW[i] * 256 + FCOL[i] + 1] = 0; FAGE[i] = -1 end
    end
    if system.cycles() > LOAD_MOST // 2 then system.wait() end         -- there is more to a level than its ground
    n_fire = 0; rows_dirty = 0
    gt = 0; ver_t = 0; ver = 1
    for q = 1, #LV.rungs // 3 do               -- ladders that belong to the house
        local c, r = LV.rungs[q * 3 - 2], LV.rungs[q * 3 - 1]
        CLIMB[c + 2] = 1
        for h = 0, LV.rungs[q * 3] - 1 do touch_row(c, r + h) end
    end
    fields_clear()
end

function cell(c, r)
    if c < 0 or c > LASTC then return STONE end
    if r < 0 or r > 39 then return AIR end
    return C[r * 256 + c + 1]
end

function solid(c, r)
    if c < 0 or c > LASTC then return true end
    if r < 0 or r > 39 then return false end
    local k = C[r * 256 + c + 1]
    return (k > 0 and k < 5) or k == 7
end

function touch_row(c, r)
    if r >= 0 and r < 40 then
        r = r + 1
        RD[r] = 1; rows_dirty = 1
        if c < RLO[r] then RLO[r] = c end
        if c > RHI[r] then RHI[r] = c end
    end
end

bulk = 0                        -- 1: many cells in one go; crater() sees to the rows and the nodes itself, once

function set_cell(c, r, k)
    local i = r * 256 + c + 1
    local old = C[i]
    if old == k then return end
    if k == AIR then
        if old == EARTH then HOLE[i] = 1 end
        if old == WOOD then HOLE[i] = 2 end
        if (old == EARTH or old == WOOD) and in_rom(c, r) // 10 % 2 == 1 then HOLE[i] = 3 end
    end
    C[i] = k
    if k == LADDER or k == ROPE then CLIMB[c + 2] = CLIMB[c + 2] | 1 end
    if bulk == 1 then ver = ver + 1; ver_t = gt; return end
    touch_row(c, r); touch_row(c, r - 1); touch_row(c, r + 1)
    nodes_near(c, r)
end

-- take earth away; true if there was some
function dig_cell(c, r)
    if c < 0 or c > LASTC or r < 0 or r > 39 then return false end
    if C[r * 256 + c + 1] ~= EARTH then return false end
    set_cell(c, r, AIR)
    return true
end

function hard(c, r)                    -- earth or stone: something a torn edge can end at
    if c < 0 or c > LASTC or r > 39 then return true end
    if r < 0 then return false end
    local k = C[r * 256 + c + 1]
    return k == EARTH or k == STONE
end

RUN_ROPE, RUN_WALL, RUN_RUNGS, RUN_TUFT, RUN_ROOM, RUN_EARTH, RUN_SKY, RUN_PLANK = -8, -7, -6, -5, -4, -3, -2, -1     -- 0..15 is an edge mask

function add_run(l, n, k, c, len)
    l[n + 1] = k; l[n + 2] = c; l[n + 3] = len
    return n + 3
end

function rebuild_row(r)
    local l, n = RL[r + 1], 0
    local a, b = RLO[r + 1] - 1, RHI[r + 1] + 1
    if a < 0 then a = 0 end
    if b > LASTC then b = LASTC end
    local i, c = r * 256 + 1 + a, a
    while c <= b do                            -- most of the row between is as it was: only what is not, stretch by stretch
        if HOLE[i] ~= 0 or C[i] > 3 and C[i] ~= MOAT then
            local c0 = c
            repeat c = c + 1; i = i + 1 until c > b or HOLE[i] == 0 and (C[i] < 4 or C[i] == MOAT)
            n = rebuild_part(l, n, r, c0, c - 1)
        end
        c = c + 1; i = i + 1
    end
    RN[r + 1] = n
    RD[r + 1] = 0
end

function rebuild_part(l, n, r, a, b)
    local base = r * 256 + 1
    local k0, c0 = 0, 0
    for c = a, b do                            -- what fills the cells
        local i = base + c
        local k = 0
        if HOLE[i] == 1 then k = RUN_EARTH
        elseif HOLE[i] == 2 then k = RUN_SKY
        elseif HOLE[i] == 3 then k = RUN_ROOM end
        if k ~= k0 or c == 128 then            -- the sheet with the earth on it ends there, and begins again
            if k0 ~= 0 then n = add_run(l, n, k0, c0, c - c0) end
            k0 = k; c0 = c
        end
    end
    if k0 ~= 0 then n = add_run(l, n, k0, c0, b + 1 - c0) end
    if r > 0 then                              -- grass that has lost its ground
        k0 = 0
        for c = a, b do
            local k, i = 0, base + c
            if HOLE[i] == 1 and HOLE[i - 256] == 0 and C[i - 256] == AIR then k = RUN_TUFT end
            if k ~= k0 then
                if k0 ~= 0 then n = add_run(l, n, k0, c0, c - c0) end
                k0 = k; c0 = c
            end
        end
        if k0 ~= 0 then n = add_run(l, n, k0, c0, b + 1 - c0) end
    end
    k0 = 0
    for c = a, b do                            -- torn edges
        local k = 0
        if HOLE[base + c] ~= 0 then            -- and where wood has burnt that stood on earth or stone, or ended at it
            if hard(c, r - 1) then k = 1 end
            if hard(c, r + 1) then k = k + 2 end
            if hard(c - 1, r) then k = k + 4 end
            if hard(c + 1, r) then k = k + 8 end
        end
        if k ~= k0 or k > 3 or c - c0 >= 16 then
            if k0 ~= 0 then n = add_run(l, n, k0, c0, c - c0) end
            k0 = k; c0 = c
        end
    end
    if k0 ~= 0 then n = add_run(l, n, k0, c0, b + 1 - c0) end
    k0 = 0
    for c = a, b do                            -- ladders, flat and standing
        local k = 0
        if C[base + c] == PLANK then k = RUN_PLANK elseif C[base + c] == LADDER then k = RUN_RUNGS elseif C[base + c] == WALL then k = RUN_WALL elseif C[base + c] == ROPE then k = RUN_ROPE end
        if k ~= k0 or k < RUN_PLANK or c - c0 >= 16 then
            if k0 ~= 0 then n = add_run(l, n, k0, c0, c - c0) end
            k0 = k; c0 = c
        end
    end
    if k0 ~= 0 then n = add_run(l, n, k0, c0, b + 1 - c0) end
    return n
end

function ground_update_rows()                  -- at most three rows a frame, and one if there is little time
    if rows_dirty == 0 then return end
    local left = 3
    for r = 1, 40 do
        if RD[r] == 1 then
            rebuild_row(r - 1)
            left = left - 1
            if left == 0 or system.cycles() > 115000 then return end
        end
    end
    rows_dirty = 0
end

function draw_ground(cam)
    ioports.gpu.x = -cam
    ioports.gpu.y = 0
    if WIDE > 1024 then draw_wide(cam)
    else
        for k = 1, 3 do
            ioports.gpu.texture = T_WALL + k - 1
            for i = 0, GP[k] - 1 do
                ioports.gpu.region = i
                ioports.gpu.draw()
            end
        end
    end
    local ey = PROPS[P_EDGE * 6 + 2]
    for r = 1, 40 do
        local n = RN[r]
        if n > 0 then
            local l, y, i = RL[r], (r - 1) * 8, 1
            while i < n do
                local x, w = l[i + 1] * 8 - cam, l[i + 2] * 8
                if x < 640 and x + w > 0 then
                    local k = l[i]
                    if k >= 0 then
                        blit(T_PROPS, PROPS[k * 6 + 1], PROPS[k * 6 + 2], w, 8, x, y)
                    elseif k == RUN_EARTH then
                        blit(T_WALL, (x + cam) & 1023, y, w, 8, x, y)
                    elseif k == RUN_TUFT then
                        sky_patch(x, y - 7, w, 7)
                    elseif k == RUN_ROOM then
                        blit(T_WALL, (x + cam) & 1023, 324 + y, w, 8, x, y)
                    elseif k == RUN_SKY then
                        sky_patch(x, y, w, 8)
                    else
                        local g = P_LADDER * 6
                        if k == RUN_RUNGS then g = P_RUNGS * 6; w = 8 end
                        if k == RUN_WALL then g = (P_WALL + (r + l[i + 1]) % 2) * 6; w = 8 end
                        if k == RUN_ROPE then g = P_ROPES * 6; w = 8 end
                        blit(T_PROPS, PROPS[g + 1], PROPS[g + 2], w, 8, x, y)
                    end
                end
                i = i + 3
            end
        end
    end
end

-- fire ------------------------------------------------------------------------
function ignite(c, r)
    local k = cell(c, r)
    if k ~= WOOD and k ~= PLANK and k ~= LADDER then return false end
    local i = r * 256 + c + 1
    if BURN[i] == 1 then return false end
    for f = 1, MAXFIRE do
        if FAGE[f] < 0 then
            FCOL[f] = c; FROW[f] = r; FAGE[f] = 0
            BURN[i] = 1
            n_fire = n_fire + 1
            if n_fire == 1 then synth.sfx(tunes.ignite) end
            return true
        end
    end
    return false
end

function fire_tick()
    if n_fire == 0 then return end
    for f = 1, MAXFIRE do
        local t = FAGE[f]
        if t >= 0 then
            t = t + 1
            FAGE[f] = t
            if t == 14 then
                local c, r = FCOL[f], FROW[f]
                ignite(c - 1, r); ignite(c + 1, r); ignite(c, r - 1); ignite(c, r + 1)
                ignite(c - 1, r - 1); ignite(c + 1, r - 1); ignite(c - 1, r + 1); ignite(c + 1, r + 1)
                keg_near(c * 8 + 4, r * 8 + 8)
            elseif t >= 64 then
                local c, r = FCOL[f], FROW[f]
                BURN[r * 256 + c + 1] = 0
                set_cell(c, r, AIR)
                FAGE[f] = -1
                n_fire = n_fire - 1
                if (c + r) % 3 == 0 then fx_add(P_PUFF, 6, 4, c * 8 + 4, r * 8 + 6, 0, -8) end
            end
        end
    end
end

function draw_fire(cam)
    if n_fire == 0 then return end
    ioports.gpu.texture = T_PROPS
    for f = 1, MAXFIRE do
        local t = FAGE[f]
        if t >= 0 then
            local x = FCOL[f] * 8 + 4 - cam
            if x > -12 and x < 652 then put(P_FLAME + (t // 4 + f) % 8, x, FROW[f] * 8 + 9) end
        end
    end
end
