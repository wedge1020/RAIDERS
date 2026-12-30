-- path.lua: who can get where
--
-- A node is a place to stand: cell (c, r) with the feet at y = r * 8.  NODE keeps, for
-- every cell, 0 no, 1 yes, 2 only if the wall standing there were gone, 3 only with a light (src/dark.lua).  A field is a flood
-- from one or more goals: how many steps from every node to the nearest goal.  Everybody
-- simply walks downhill.  One field is filled at a time, a few nodes a tick, so a change of
-- ground costs a moment of head scratching and never a dropped frame.

NODE, Q, FROM = {}, {}, {}
FD = {}
NORD = 10                       -- fields 1..8 our orders, 9..10 theirs, then the standing ones:
FH, FG, FR, FC, FP = 11, 12, 13, 14, 15        -- home, their doors, our flag, their flag, our flag's place
FAR = 4096
DROP = 11                       -- cells anybody can drop

function path_init()
    for i = 1, 10240 do
        NODE[i] = 0; Q[i] = 0
        if i & 255 == 0 then breathe() end
    end
    for k = 1, FP do
        local v = {}
        for i = 1, 10240 do
            v[i] = 0
            if i & 511 == 0 then breathe() end
        end
        FD[k] = { v = v, s = 1, on = 0, st = 0, ver = 0, cross = 0, line = 1, light = 1, n = 0, c = { 0, 0, 0, 0 }, r = { 0, 0, 0, 0 } }
    end
    stamp = 0
    for r = 0, 39 do                           -- the bits of FLOORS for the rows somebody could drop to row r from
        local w = 0
        for h = 2, DROP do if r >= h then w = w | 1 << ((r - h) >> 1) end end
        FROM[r + 1] = w
    end
end

function climbable(c, r)
    if c < 0 or c > LASTC or r < 0 or r > 39 then return false end
    local k = C[r * 256 + c + 1]
    return k == LADDER or k == ROPE
end

function node_calc(c, r)
    if c < 1 or c >= LASTC or r < 3 or r > 39 then return 0 end
    local i, w = r * 256 + c + 1, 1
    for k = 1, 3 do
        local q = C[i - k * 256]
        if q == WALL then w = 2 elseif q > 0 and q < 6 then return 0 end
    end
    local q = C[i]
    if not ((q > 0 and q < 5) or q > 5) then
        q = C[i - 256]
        if q ~= LADDER and q ~= ROPE then return 0 end
    end
    if n_unlit > 0 and w == 1 and hall_at(c * 8, r * 8) > 0 then return 3 end
    return w
end

function fields_clear()                        -- for a new level; ground_load has filled in NODE
    ver = 1; ver_t = 0
    busy = 0
    for k = 1, FP do FD[k].on = 0; FD[k].st = 0 end
end

function set_node(c, r)
    local e = node_calc(c, r)
    NODE[r * 256 + c + 1] = e
    if e & 1 == 1 then FLOORS[c + 2] = FLOORS[c + 2] | 1 << (r >> 1) end
end

function nodes_near(c, r)                      -- cell c, r has changed
    for k = r, r + 3 do
        if k < 40 then set_node(c, k) end
    end
    ver = ver + 1; ver_t = gt
end

function node_at(c, r)
    if c < 0 or c > LASTC or r < 0 or r > 39 then return 0 end
    return NODE[r * 256 + c + 1]
end

function floor_at(c, r) return node_at(c, r) == 1 and solid(c, r) end

-- fields: field_open(f), field_seed(f, c, r) as often as needed; st 1 waiting, 2 filling, 3 full
-- What a flood leads to has moved: is it time for the next one?  A wide level takes longer to flood than somebody
-- takes to move on, and whoever starts again each time never gets to the end: there the last one is waited for
function moved_on(f, every)
    return WIDE == 1024 or f.on == 0 or f.st == 3 and gt % every == 0
end

function field_open(f, cross) f.on = 1; f.st = 1; f.n = 0; f.cross = cross; f.line = 1; f.light = 1 end

function field_seed(f, c, r)
    if f.n < 4 then f.n = f.n + 1; f.c[f.n] = c; f.r[f.n] = r end
end

function push(c, r) push_at(r * 256 + c + 1) end

function push_at(i)
    if pline == 0 and C[i] == LINE then return end          -- no way for two men and a ladder
    local n = NODE[i]
    if n == 0 or (n == 2 and pcross == 0) or (n == 3 and plight == 0) then return end
    if pv[i] >= ps then return end
    pv[i] = ps + pd
    qt = qt + 1
    Q[qt] = i
end

function dist(f, c, r)                         -- steps to the goal, or -1
    if c < 0 or c > LASTC or r < 0 or r > 39 then return -1 end
    local d = f.v[r * 256 + c + 1] - f.s
    if d < 0 then return -1 end
    return d
end

rest = 0                        -- 1: an order was looked up in this tick, which is work enough

function path_tick()
    if rest == 1 then rest = 0; return end
    if busy == 0 then
        for q = 1, FP do
            next_f = next_f % FP + 1
            local f = FD[next_f]
            if f.on == 1 and (f.st == 1 or (f.st == 3 and f.ver ~= ver and gt - ver_t > 5)) then busy = next_f; break end
        end
        if busy == 0 then return end
        local f = FD[busy]
        stamp = stamp + 1
        f.s = stamp * FAR; f.st = 2; f.ver = ver
        ps = f.s; pv = f.v; pcross = f.cross; pd = 0; pline = f.line; plight = f.light
        qh = 1; qt = 0
        for k = 1, f.n do push(f.c[k], f.r[k]) end
        return
    end
    local f = FD[busy]
    if f.on == 0 or f.st == 1 then busy = 0; return end      -- called off, or asked anew
    ps = f.s; pv = f.v; pcross = f.cross; pline = f.line; plight = f.light
    local many = 22                            -- nodes in one tick; fewer in a crowd or a fire
    if WIDE > 1024 then
        many = 40
        if na > 18 then many = 18 elseif na > 14 or n_fire > 0 then many = 26 end
    elseif na > 14 or n_fire > 0 then many = 12 end
    for q = 1, many do
        if qh > qt then f.st = 3; busy = 0; return end
        local i = Q[qh]
        qh = qh + 1
        local c, r = (i - 1) & 255, (i - 1) >> 8
        pd = pv[i] - ps + 1
        if r > 0 and r < 39 then               -- most of these are no nodes: ask here, that is cheaper than a call
            if NODE[i - 1] ~= 0 then push_at(i - 1) end
            if NODE[i + 1] ~= 0 then push_at(i + 1) end
            if NODE[i - 257] ~= 0 then push_at(i - 257) end
            if NODE[i - 255] ~= 0 then push_at(i - 255) end
            if NODE[i + 255] ~= 0 then push_at(i + 255) end
            if NODE[i + 257] ~= 0 then push_at(i + 257) end
        end
        local k = C[i]
        if (k == LADDER or k == ROPE) and r < 39 then push(c, r + 1) end
        if r > 0 then
            local a = C[i - 256]
            if a == LADDER or a == ROPE then push(c, r - 1) end
        end
        if (FLOORS[c + 1] | FLOORS[c + 3]) & FROM[r + 1] ~= 0 and ((k > 0 and k < 5) or k == WALL) then      -- who could drop onto it?
            local j = i - 256 * 4
            if j > 0 and C[j] == AIR then
                for h = 2, DROP do
                    j = j - 256
                    if j < 1 or C[j] ~= AIR then break end
                    if NODE[i - h * 256 - 1] & 1 == 1 and C[i - h * 256 - 1] < 6 and C[i - h * 256 - 1] > 0 then push(c - 1, r - h) end      -- off a floor, never off a rope
                    if NODE[i - h * 256 + 1] & 1 == 1 and C[i - h * 256 + 1] < 6 and C[i - h * 256 + 1] > 0 then push(c + 1, r - h) end
                end
            end
        end
        if CLIMB[c + 2] & 2 ~= 0 and ((k > 0 and k < 5) or k == WALL) then        -- or let go of a rope over it?
            local j = i
            for h = 1, DROP do
                j = j - 256
                if j < 1 then break end
                if C[j] == LINE then push_at(j)
                elseif C[j] ~= AIR then break end
            end
        end
        for o = 1, n_cata do                               -- catapults come first in the list
            local t = O[o]
            if t.lc == c and t.lr == r then push(t.x >> 3, t.y >> 3) end
        end
    end
end

function drop_to(c, r)                         -- the row somebody stepping into column c at row r lands on; 0: nowhere good
    if c < 1 or c >= LASTC or r < 3 then return 0 end
    for k = 1, 3 do if cell(c, r - k) ~= AIR then return 0 end end
    for h = 0, DROP do
        local q = cell(c, r + h)
        if q ~= AIR then
            if h > 1 and ((q > 0 and q < 5) or q == WALL) then return r + h end
            return 0
        end
    end
    return 0
end

-- one step downhill from the node u stands on.  Sets go_x, go_y.  Returns 1 walk, 2 climb,
-- 3 over the edge, 4 a wall to hack through, 5 into a catapult, 6 let go of the rope, 0 nothing (the flood is not there yet)
function step_from(f, u)
    local c, r = u.x >> 3, u.y >> 3
    local want = dist(f, c, r) - 1
    if want < 0 then return 0 end
    local d = u.d
    for p = 1, 2 do
        for q = 0, 2 do
            local s = q
            if q == 2 then s = -1 end
            if dist(f, c + d, r + s) == want then
                go_x = (c + d) * 8 + 4; go_y = (r + s) * 8
                if node_at(c + d, r + s) == 2 then return 4 end
                return 1
            end
        end
        d = -d
    end
    if climbable(c, r - 1) and dist(f, c, r - 1) == want then go_x = u.x; go_y = u.y - 8; return 2 end
    if climbable(c, r) and dist(f, c, r + 1) == want then go_x = u.x; go_y = u.y + 8; return 2 end
    for o = 1, n_cata do
        local t = O[o]
        if t.x == u.x and t.y == u.y and t.lr > 0 and dist(f, t.lc, t.lr) == want then go_o = o; return 5 end
    end
    local fall = let_go(c, r)
    if fall > 0 and dist(f, c, fall) == want then return 6 end
    if climbable(c, r) then return 0 end       -- nobody lets go of a rope
    for p = 1, 2 do
        local to = drop_to(c + d, r)
        if to > 0 and dist(f, c + d, to) == want then go_x = (c + d) * 8 + 4; go_y = u.y; return 3 end
        d = -d
    end
    return 0
end
