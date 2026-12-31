-- orders.lua: what a crew can be sent out to do
--
-- An order is a job at a spot.  The spot is looked for around the cursor (spot() below), then
-- the ground is flooded from it; if one of our doors is reached the crew comes out, otherwise
-- nobody moves and nothing is spent.  Men on their way home who are nearer than the door are
-- given the job where they are (muster).  Rivals give the same orders at spots the level names.

J_CLAIM, J_GUARD, J_ATTACK, J_BOW, J_SHIELD, J_ROPE, J_LADDER, J_DIG, J_AUGER, J_WALL, J_TORCH, J_HARP, J_MOB = 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13
NJOB = 13
LIT = 100
CREW = { 2, 1, 3, 1, 1, 1, 2, 3, 1, 2, 1, 1, 4 }
LONG = 14                       -- cells a ladder reaches, along or up
ROPELEN = 18                    -- cells a rope hangs
WALLCOST = 4                    -- stones in a wall
ORD = {}
HK = {}                         -- hooks to draw: x, y, side

function orders_init()
    for i = 1, NORD do
        ORD[i] = { on = 0, team = 0, job = 0, t = 0, o = 0, c = 0, r = 0, d = 1, c2 = 0, r2 = 0, h = 0, out = 0, crew = 0, home = 0, ax = 0, ay = 0,
                   stage = 0, n = 0, face = 0, pile = 0, open = 0, pd = 6, pc = 0, pr = 0, door = 1, lead = 1, go = 0 }
        breathe()
    end
    for i = 1, 16 do HK[i] = { x = 0, y = 0, d = 1 } end
end

function orders_clear()
    for i = 1, NORD do ORD[i].on = 0 end
    n_hook = 0
end

function supplied(j)                           -- is there anything left to do it with?
    if j == J_WALL then return stones >= WALLCOST or free_on == 1 end
    if j == J_MOB and MB[1].n > 0 then return false end          -- one at a time
    return job_left[j] ~= 0 or has_gear(j) > 0
end

-- whoever is only on his way home can be given the next order where he is --------------------
function spare(u, j)                           -- can u, out there, take on job j?
    if u.plan ~= P_HOME or u.on == 0 or u.team == 1 or u.ord > 0 or u.load > 0 or u.run > 0 or u.scare > 0 then return false end
    if u.st ~= S_WALK and u.st ~= S_IDLE and u.st ~= S_CLIMB then return false end
    if u.spent > 0 and (j == J_GUARD or j == J_ATTACK) then return false end       -- has to go in for balloons
    return carries(u) == 0
end

function hands(j)                              -- how many could be sent, at home and out there
    local n = men_home
    if j == J_LADDER and n == 0 then return 0 end          -- the ladders are at home
    if j == J_MOB then if n < NERVE then return 0 end return n end          -- a mob leaves together, or not at all
    for k = 1, nu do if spare(LU[k], j) then n = n + 1 end end
    return n
end

function anybody(j)                            -- hands(j) > 0
    if j == J_MOB then return men_home >= NERVE end
    if men_home > 0 then return true end
    if j == J_LADDER then return false end
    for k = 1, nu do if spare(LU[k], j) then return true end end
    return false
end

function has_gear(j)                           -- one who is bringing home what j needs: his number, or 0
    if j ~= J_BOW and j ~= J_SHIELD and j ~= J_TORCH then return 0 end
    for k = 1, nu do
        local u = LU[k]
        if spare(u, j) and (j == J_BOW and u.bow > 0 or j == J_SHIELD and u.shield > 0 or j == J_TORCH and u.torch > 0) then return u.i end
    end
    return 0
end

function restock(j) if job_left[j] >= 0 then job_left[j] = job_left[j] + 1 end end

function stow(u)                               -- what he has with him goes back to stock
    if u.bow > 0 then restock(J_BOW) end
    if u.shield > 0 then restock(J_SHIELD) end
    if u.torch > 0 then restock(J_TORCH) end
    if u.ladder > 0 and u.role == 1 then restock(J_LADDER) end
    u.bow = 0; u.shield = 0; u.torch = 0; u.ladder = 0
end

function outfit(u, i, far)                          -- one more of the crew of order i
    local o = ORD[i]
    local j = o.job
    o.out = o.out + 1
    u.plan = P_OUT; u.ord = i; u.job = j; u.role = o.out
    u.pluck = 1
    if j == J_GUARD then u.pluck = 3 elseif j == J_ATTACK then u.pluck = 2
    elseif j == J_BOW then u.bow = 1
    elseif j == J_SHIELD then u.shield = 1; u.guard = u.d
    elseif j == J_TORCH then u.torch = 1
    elseif j == J_MOB then u.mob = 1; u.bricks = 0
    elseif j == J_LADDER then                  -- two from home have an end each; one who was out there
        if far == 1 then u.role = 2; o.go = 1  -- goes ahead with empty hands, and helps to put it up
        else u.ladder = 1; if o.go == 1 then u.role = 1 end end
    end
    if o.out == 1 then synth.sfx(tunes.assign); watch = u.i; job_was = 0; if demo_on == 1 then job = j end end
end

function muster(i, door)                       -- those out there who are nearer the job than the door is, or are needed
    local o, f = ORD[i], FD[i]
    local own = o.job == J_LADDER              -- only if there are not enough at home
    while o.job ~= J_MOB and o.out < o.crew and not (own and (door < 0 or o.crew - o.out <= o.home)) do
        local q, u = 9999, nil
        for k = 1, nu do
            local v = LU[k]
            if spare(v, o.job) then
                local e = dist(f, v.tx >> 3, v.ty >> 3)
                if e >= 0 and e < q then q = e; u = v end
            end
        end
        if u == nil or (door >= 0 and q >= door and o.crew - o.out <= o.home) then break end
        stow(u)
        u.free = 0; u.bricks = 0; u.at = 0; u.wait = 0; u.gc = 0
        outfit(u, i, 1)
        shout(W_AYE, u.x, u.y - 40)
    end
    local need = o.crew - o.out                -- the others come from home, as far as there are any
    if door < 0 then need = 0 elseif need > o.home then need = o.home end
    men_home = men_home + o.home - need
    o.home = need; o.crew = o.out + need
end

-- where ----------------------------------------------------------------------------------
-- spot(j, x, y, team): the best place for job j near pixel x, y.  Sets sp_c, sp_r, sp_d, sp_c2,
-- sp_r2, sp_h and sp_x, sp_y (where to draw the mark); true if there is one
function better(x, y)                          -- nearer the cursor than anything so far?
    local dx, dy = x - want_x, y - want_y
    local q = dx * dx + dy * dy * 2
    if q >= sp_q then return false end
    sp_q = q; sp_x = x; sp_y = y
    return true
end

function hang(c, r, d, long)                   -- how far down it is beside the edge (c, r), 0 if no place for a rope
    local e = c + d
    if e < 1 or e >= LASTC then return 0 end
    for k = 1, 3 do if cell(e, r - k) ~= AIR then return 0 end end
    for h = 0, long do
        local q = cell(e, r + h)
        if q ~= AIR then
            if h > 1 and ((q > 0 and q < 5) or q == WALL) then return h end
            return 0
        end
    end
    return 0
end

function gap(c, r)                             -- cells of nothing between the edge (c, r) and the next one at its height
    if solid(c + 1, r) or node_at(c + 1, r + 1) > 0 then return 0 end
    for n = 1, LONG + 1 do
        if solid(c + n, r - 1) or solid(c + n, r - 2) or solid(c + n, r - 3) then return 0 end
        if solid(c + n, r) then
            if n > 2 and floor_at(c + n, r) then return n - 1 end
            return 0
        end
    end
    return 0
end

-- a ladder laid from the edge (c, r) over n cells.  Whoever points anywhere at a gap, from edge to edge and
-- from a man's height down to the floor, means the gap: not a step in the side of a crater, two cells high
function bridge(c, r, n, x, y)
    for k = 1, 4 do                            -- two ledges down in a crater: over the top is what gets anybody across
        local a = c
        while c - a <= LONG and not solid(a, r - k) do a = a - 1 end
        if node_at(a, r - k) == 1 then
            local g = gap(a, r - k)
            if g > n and a + g > c + n - 1 then bridge(a, r - k, g, x, y); return end
        end
    end
    local a = c * 8 + 4
    local e, m, q = a + 8 + n * 8, x, y - r * 8 + 4
    if x >= a - 16 and x <= e + 16 and y >= r * 8 - 20 and y <= r * 8 + 12 then
        q = q * q - 1000                       -- better than any other place, except another gap that is nearer
        if q >= sp_q then return end
        sp_q = q
    else
        if m < a then m = a elseif m > e then m = e end
        if not better(m, r * 8) then return end
    end
    sp_c = c; sp_r = r; sp_d = 1; sp_c2 = c + n + 1; sp_r2 = r; sp_h = 0
    sp_x = a + 4 + n * 4; sp_y = r * 8         -- the mark goes in the middle
end

function diggable(c, r, d)                     -- earth or wall straight ahead of the node (c, r)?
    local e, some = c + d, false
    if e < 2 or e > LASTC - 2 or node_at(e, r) == 1 or node_at(e, r - 1) == 1 or node_at(e, r + 1) == 1 then return false end
    for k = 1, 3 do
        local q = cell(e, r - k)
        if q == EARTH or q == WALL then some = true elseif q ~= AIR then return false end
    end
    return some
end

function woody(c, r)
    local k = cell(c, r)
    return (k == WOOD or k == PLANK or k == LADDER) and BURN[r * 256 + c + 1] == 0
end

spot_tries = 99999

function spot(j, x, y, team)
    want_x = x; want_y = y
    sp_q = 3000; sp_c = 0; sp_o = 0
    local c0, r0 = x >> 3, (y + 14) >> 3
    if j == J_CLAIM then                       -- whichever flag is meant: ours only if it is lying about nearer the cursor
        local f = FL[2]
        sp_c = f.x >> 3; sp_r = f.y >> 3; sp_d = 1; sp_o = 2; sp_x = f.x; sp_y = f.y - 14
        if FL[1].st == F_LYING then
            local a, b = FL[1].x - x, f.x - x
            if a * a < b * b then f = FL[1]; sp_c = f.x >> 3; sp_r = f.y >> 3; sp_o = 1; sp_x = f.x; sp_y = f.y - 14 end
        end
        return f.st ~= F_CARRIED or f == FL[2] and U[f.u].team == 1
    end
    if j == J_ATTACK then                      -- somebody to hit, or a place to look for him
        for i = 1, MAXO do
            local o = O[i]
            if (o.k == K_ARCHER or o.k == K_LOBBER) and o.st < 9 and better(o.x, o.y - 14) then sp_c = o.x >> 3; sp_r = o.y >> 3 end
        end
        for i = 1, nr do
            local u = LR[i]
            if u.on == 1 and u.st < S_FIGHT and better(u.x, u.y - 14) then sp_c = u.x >> 3; sp_r = u.y >> 3 end
        end
        if r_guard > 0 and better(keep_x, keep_y - 30) then sp_c = keep_x >> 3; sp_r = keep_y >> 3; sp_o = 1 end
        sp_d = 1
        if sp_c > 0 and node_at(sp_c, sp_r) > 0 then return true end
        sp_q = 3000; sp_c = 0; sp_o = 0
    end
    if j == J_HARP then return spot_harpoon(x, y, team, spot_tries) end
    if j == J_TORCH then
        for i = 1, MAXL do                     -- a rope, at its post or at the wall if somebody can stand there: LIT + twice its number, + 1
            local h = HL[i]
            if h.st == 2 then
                if better(h.c * 8 + 4, h.r * 8 - 14) then sp_c = h.c; sp_r = h.r; sp_o = LIT + i * 2 end
                if h.up == 0 and better(h.c2 * 8 + 4, h.r2 * 8 - 14) then sp_c = h.c2; sp_r = h.r2; sp_o = LIT + i * 2 + 1 end
            end
        end
        for i = 1, MAXO do
            local o = O[i]
            if (o.k == K_KEG or o.k == K_LAMP) and o.st == 0 and better(o.x, o.y - 14) then sp_c = o.x >> 3; sp_r = o.y >> 3; sp_o = i end
        end
        if sp_c > 0 then return true end
        c0 = x >> 3; r0 = y >> 3
        for r = r0 - 5, r0 + 5 do
            for c = c0 - 5, c0 + 5 do
                if woody(c, r) and better(c * 8 + 4, r * 8 + 4) then sp_c = c; sp_r = r end
            end
        end
        return sp_c > 0
    end
    local w = 7
    if j == J_LADDER then w = 12 end
    local a, b, top, low = c0 - w, c0 + w, r0 - 6, r0 + 6
    if a < 0 then a = 0 end
    if b > LASTC then b = LASTC end
    if top < 0 then top = 0 end
    if low > 39 then low = 39 end
    for c = a, b do
        for r = top, low do
            local e = NODE[r * 256 + c + 1]
            if (e == 1 or e == 3 and (team == 1 or j < J_ROPE or j == J_MOB)) and solid(c, r) then
                local cx, cy = c * 8 + 4, r * 8 - 14
                if j < J_ROPE or j == J_MOB then
                    if better(cx, cy) then sp_c = c; sp_r = r; sp_d = 1 end
                elseif j == J_ROPE or j == J_LADDER then
                    if j == J_LADDER then
                        local n = gap(c, r)
                        if n > 1 then bridge(c, r, n, x, y) end
                        n = 1                              -- and the same gap seen from its other side
                        while n < LONG + 2 and not solid(c - n, r) do n = n + 1 end
                        if n > 2 and node_at(c - n, r) == 1 and gap(c - n, r) == n - 1 then bridge(c - n, r, n - 1, x, y) end
                    end
                    for d = -1, 1, 2 do
                        local long = ROPELEN
                        if j == J_LADDER then long = LONG end
                        local h = hang(c, r, d, long)
                        if h > 1 and node_at(c + d, r + h) == 1 then
                            local yy = y            -- anywhere along the drop will do
                            if yy < r * 8 then yy = r * 8 elseif yy > (r + h) * 8 - 14 then yy = (r + h) * 8 - 14 end
                            if better(cx + d * 8, yy) then sp_c = c; sp_r = r; sp_d = d; sp_c2 = c + d; sp_r2 = r + h; sp_h = h end
                        end
                    end
                elseif j == J_DIG then
                    for d = -1, 1, 2 do
                        if diggable(c, r, d) and better(cx + d * 6, cy) then sp_c = c; sp_r = r; sp_d = d end
                    end
                elseif j == J_AUGER then
                    if cell(c, r) == EARTH and cell(c - 1, r) == EARTH and cell(c + 1, r) == EARTH and not (r * 8 == PR[1].y and cx - PR[1].x < 30 and PR[1].x - cx < 30) then
                        for b = 1, BIT do
                            local q = cell(c, r + b)
                            if q ~= EARTH then
                                if q == AIR and better(cx, cy) then sp_c = c; sp_r = r; sp_d = 1 end
                                break
                            end
                        end
                    end
                elseif j == J_WALL then
                    local ok = c * 8 + 4 - home_x > 20 or home_x - c * 8 - 4 > 20 or r * 8 ~= home_y
                    for k = 1, 4 do if cell(c, r - k) ~= AIR then ok = false end end
                    if ok and better(cx, cy) then sp_c = c; sp_r = r; sp_d = 1 end
                end
            end
        end
    end
    -- high places are out of the loop's reach from below: look for the edges above the cursor too
    if j == J_ROPE or j == J_LADDER then
        local long = ROPELEN
        if j == J_LADDER then long = LONG end
        a = c0 - 4; b = c0 + 4; top = r0 - long
        if a < 0 then a = 0 end
        if b > LASTC then b = LASTC end
        if top < 0 then top = 0 end
        for c = a, b do
            for r = r0 - 7, top, -1 do
                if NODE[r * 256 + c + 1] == 1 and solid(c, r) then
                    for d = -1, 1, 2 do
                        local h = hang(c, r, d, long)
                        if h > 1 and (r + h) * 8 > y and node_at(c + d, r + h) == 1 and better(c * 8 + 4 + d * 8, y) then
                            sp_c = c; sp_r = r; sp_d = d; sp_c2 = c + d; sp_r2 = r + h; sp_h = h
                        end
                    end
                end
            end
        end
    end
    return sp_c > 0
end

-- giving one ------------------------------------------------------------------------------
function order_give(j, x, y, team)             -- the slot, or 0
    rest = 1
    if not spot(j, x, y, team) then return 0 end
    if team == 0 and hands(j) == 0 then return 0 end
    local a, b = 1, 8
    if team == 1 then a = 9; b = 10 end
    for i = a, b do
        local o = ORD[i]
        if o.on == 0 then
            o.on = 1; o.team = team; o.job = j; o.t = 0; o.stage = 0; o.n = 0; o.out = 0
            o.c = sp_c; o.r = sp_r; o.d = sp_d; o.c2 = sp_c2; o.r2 = sp_r2; o.h = sp_h; o.o = sp_o; o.ax = sp_x; o.ay = sp_y
            o.face = 0; o.pile = 0; o.open = 0; o.pd = 6; o.pc = 0; o.pr = 0
            o.lead = 1; o.go = 0
            if j == J_CLAIM then o.n = 0 end
            o.crew = CREW[j]; o.home = 0
            if team == 0 then
                local n = hands(j)
                if o.crew > n then o.crew = n end
                o.home = o.crew                -- so many are kept back at home, till we know who is nearer
                if o.home > men_home then o.home = men_home end
                men_home = men_home - o.home
                if job_left[j] == 0 then stow(U[has_gear(j)]) end
                if j == J_WALL then if free_on == 0 then stones = stones - WALLCOST end elseif job_left[j] > 0 then job_left[j] = job_left[j] - 1 end
            end
            order_flood(i)
            return i
        end
    end
    return 0
end

function order_flood(i)                        -- (again) from where this order wants its men now
    local o, f = ORD[i], FD[i]
    local j = o.job
    field_open(f, 0)
    if o.team == 0 and j ~= J_TORCH and j ~= J_MOB then f.light = 0 end
    if j == J_CLAIM then
        local g = FL[o.o]
        o.c = g.x >> 3; o.r = g.y >> 3
        field_seed(f, o.c, o.r)
    elseif j == J_ROPE or j == J_LADDER then
        if j == J_LADDER then f.line = 0 end
        if o.stage == 0 or o.stage == 1 then field_seed(f, o.c, o.r) end
        if o.stage == 0 or o.stage == 2 then field_seed(f, o.c2, o.r2) end
    elseif j == J_WALL then
        for s = -1, 1, 2 do
            for q = -1, 1 do if node_at(o.c + s, o.r + q) == 1 then field_seed(f, o.c + s, o.r + q) end end
        end
    elseif j == J_TORCH then
        if o.o >= LIT then field_seed(f, o.c, o.r)
        elseif o.o > 0 and O[o.o].k == K_LAMP then field_seed(f, o.c, o.r)
        elseif o.o > 0 then
            for s = -2, 2, 4 do field_seed(f, o.c + s, o.r) end
        else
            local a, b, k = o.c, o.c, o.r
            while woody(a, o.r) do a = a - 1 end
            while woody(b, o.r) do b = b + 1 end
            while woody(o.c, k) do k = k + 1 end
            field_seed(f, a, o.r); field_seed(f, b, o.r)
            if k > o.r + 1 then field_seed(f, a, k); field_seed(f, b, k) end
        end
    else field_seed(f, o.c, o.r) end
end

function refund(o)
    if o.team == 1 then return end
    if o.job == J_WALL then if free_on == 0 then stones = stones + WALLCOST end elseif job_left[o.job] >= 0 then job_left[o.job] = job_left[o.job] + 1 end
    men_home = men_home + o.home; o.home = 0
end

function refund_one(o) if o.team == 0 then restock(o.job) end end          -- what he took along was not used

function doors(k)                              -- sets dr_x, dr_y, dr_d; false if there is no such door
    if k == 1 then dr_x = home_x; dr_y = home_y; dr_d = home_d; return true end
    dr_x = LV.h2x; dr_y = LV.h2y; dr_d = LV.h2d
    return LV.h2n > 0
end

function order_tick(i)
    local o = ORD[i]
    o.t = o.t + 1
    if o.stage == 0 and o.out == 0 and o.team == 0 then
        local f = FD[i]
        if f.st ~= 3 then return end
        local best = -1
        for k = 1, 2 do
            if doors(k) then
                local q = dist(f, dr_x >> 3, dr_y >> 3)
                if q >= 0 and (best < 0 or q < best) then best = q; o.door = k end
            end
        end
        muster(i, best)
        if o.crew == 0 then                    -- no way there: nobody goes, nothing is spent
            refund(o)
            order_refused(i)
            o.on = 0; f.on = 0
            if demo_on == 0 then
                if n_unlit > 0 and o.job ~= J_TORCH and o.job ~= J_MOB then shout(W_DARK, o.ax, o.ay - 24) else shout(W_NOWAY, o.ax, o.ay - 24) end
                synth.sfx(tunes.nope)
            end
            return
        end
        if best >= 0 and best < 8 then o.pd = best - 2 end
        if o.pd < 1 then o.pd = 1 end
        o.t = 0
        if o.out == 0 or (o.job == J_LADDER and o.home > 0) then send(i) end
        return
    end
    local late = 30
    if o.job == J_LADDER then late = 90 elseif o.job == J_MOB then late = 16 end              -- one at either end of it
    if o.team == 0 and o.out < o.crew and o.t >= o.out * late then send(i) end
    if o.job == J_CLAIM and gt % 8 == 0 and moved_on(FD[i], 8) then
        local g = FL[o.o]
        local c, r = g.x >> 3, g.y >> 3
        if (c ~= o.c or r ~= o.r) and g.st ~= F_CARRIED then order_flood(i) end
    end
    if o.job == J_ATTACK and o.stage == 0 and o.o == 0 and gt % 40 == 0 and moved_on(FD[i], 80) then     -- his man has moved
        want_x = o.c * 8 + 4; want_y = o.r * 8 - 14; sp_q = 2500; sp_c = 0
        for k = 1, nr do
            local u = LR[k]
            if u.on == 1 and u.st < S_FIGHT and node_at(u.x >> 3, u.y >> 3) > 0 and better(u.x, u.y - 14) then sp_c = u.x >> 3; sp_r = u.y >> 3 end
        end
        if sp_c > 0 and (sp_c ~= o.c or sp_r ~= o.r) then o.c = sp_c; o.r = sp_r; order_flood(i) end
    end
    if o.out < o.crew then return end
    for k = 1, na do                           -- all of them are out: as long as one is still at it the order stands
        local u = LA[k]
        if u.ord == i and u.on == 1 and u.st < S_LOST then return end
    end
    o.on = 0; FD[i].on = 0
end

function send(i)                               -- the next of the crew out of the door
    local o = ORD[i]
    doors(o.door)
    n_out = n_out + 1
    o.home = o.home - 1
    local u = unit_new(0, dr_x, dr_y, dr_d, n_out)
    if u == nil then men_home = men_home + 1; o.out = o.out + 1; return end
    outfit(u, i, 0)
end

function done(u)                               -- his part is over
    u.ord = 0; u.load = 0; u.mob = 0
    if u.team == 0 then u.plan = P_HOME else u.plan = P_RAID end
    if u.st ~= S_IDLE then go(u, S_IDLE) end
end

function recall(u)                             -- B: come home
    synth.sfx(tunes.assign)
    shout(W_AYE, u.x, u.y - 40)
    if u.ord > 0 then done(u) else u.plan = P_HOME; snap(u); go(u, S_WALK) end
end

function go_in(u)                              -- through our own door
    u.on = 0; roster = 1
    men_home = men_home + 1
    stow(u)
end

-- arriving: D steps from where the plan leads.  True if that settles what he does next ------------
function arrived(u, f, D)
    local k = carries(u)
    if k > 0 then
        if D ~= 0 then return false end
        flag_there(u, k)
        return true
    end
    local p = u.plan
    if u.load > 0 then return delivered(u, D) end
    if u.mob > 0 and p ~= P_HOME and mob_wait(u, D) then return true end
    if p == P_HOME then
        if D ~= 0 then return false end
        if u.job == J_CLAIM and FL[2].st == F_LYING and u.team == 0 then       -- he went back for it
            if not near(u, FL[2].x, FL[2].y) then return false end
            flag_take(2, u.i)
            return true
        end
        if u.team == 0 then go_in(u) else rival_home(u) end
        return true
    end
    if p == P_RAID then
        if D >= 0 and D < 2 then u.mob = 0 end                 -- from here on every man for himself
        if D == 0 and FL[1].st == F_BASE and LV.phys == 0 then enter_castle(u, 1); return true end
        if D == 0 and FL[1].st ~= F_CARRIED and near(u, FL[1].x, FL[1].y) then flag_take(1, u.i); return true end
        if D >= 0 and D < 3 and FL[1].st == F_CARRIED then go(u, S_IDLE); u.wait = 20; return true end
        return false
    end
    if p == P_CHASE then
        if D == 0 and FL[2].st == F_BASE then u.plan = P_HOME end
        if D == 0 and FL[2].st == F_LYING and near(u, FL[2].x, FL[2].y) then flag_take(2, u.i); return true end      -- the way may lead to where it was
        return false
    end
    local o = ORD[u.ord]
    if o.on == 0 then done(u); return true end
    local j = o.job
    if D < 0 then                              -- the way there is gone
        if f.st == 3 and f.ver == ver then
            if u.team == 0 then shout(W_NOWAY, u.x, u.y - 40) end
            done(u)
            return true
        end
        return false
    end
    if j == J_CLAIM then
        local g = FL[o.o]
        if g.st == F_CARRIED then
            if U[g.u].team == 0 then done(u); return true end          -- one of us has it: see him home
            if D < 2 then go(u, S_IDLE); u.wait = 20; return true end
            return false
        end
        if D > 0 then return sneak(u, o, D) end
        if near(u, g.x, g.y) then
            if o.o == 1 and g.st == F_BASE then done(u); return true end
            if g.st == F_BASE then enter_castle(u, 2) else flag_take(o.o, u.i) end
            return true
        end
        return false
    end
    if j == J_MOB then return mob_there(u, o, D) end
    if j == J_GUARD or j == J_BOW or j == J_SHIELD then
        if D > 0 then return false end
        u.plan = P_STAY; u.ord = 0
        go(u, S_IDLE)
        return true
    end
    if j == J_ATTACK then
        if o.o == 1 then                       -- up on their roof
            if D > 0 then return false end
            if r_guard > 0 then enter_castle(u, 2) else done(u) end
            return true
        end
        if D > u.role - 1 then return false end
        if o.stage == 0 and (D == 0 or not_led(u)) then o.stage = 1; o.t = 0 end
        if o.stage == 1 and o.t > 50 then done(u); return true end
        go(u, S_IDLE); u.wait = 10
        return true
    end
    if j == J_ROPE then
        if D > 0 then return false end
        if o.stage > 0 then done(u); return true end
        if u.y == o.r * 8 then o.stage = 2; u.d = o.d else o.stage = 1; u.d = -o.d end
        go(u, S_THROW)
        return true
    end
    if j == J_HARP then
        if D > 0 then return false end
        if o.stage > 0 then done(u); return true end
        o.stage = 1; u.d = o.d
        go(u, S_THROW)
        return true
    end
    if j == J_LADDER then
        if D > u.role - 1 then return false end
        if o.stage > 0 then done(u); return true end
        if D == 0 and (o.n > 0 or o.crew == 1 or o.t > 900) then
            u.ladder = 0
            if u.x < (o.c * 8 + o.c2 * 8) // 2 + 4 then u.d = 1 else u.d = -1 end
            if o.h > 0 then u.d = -o.d end
            if o.h > 0 and u.y == o.r * 8 then u.d = o.d end
            go(u, S_LADDER)
            return true
        end
        if u.role == 2 then o.n = 1 end
        go(u, S_IDLE); u.wait = 6
        return true
    end
    if j == J_AUGER then
        if D > 0 then return false end
        u.bricks = 0
        go(u, S_AUGER)
        return true
    end
    if j == J_WALL then
        if D > 0 then return false end
        if o.n >= 4 then done(u); return true end
        if u.x < o.c * 8 then u.d = 1 else u.d = -1 end
        go(u, S_BUILD)
        return true
    end
    if j == J_TORCH then
        if D > 0 then return false end
        if o.o >= LIT then harpoon_light(HL[(o.o - LIT) >> 1], o.o & 1)
        elseif o.o > 0 and O[o.o].k == K_LAMP then lamp_set(O[o.o], 1)
        elseif o.o > 0 then
            local k = O[o.o]
            if k.k == K_KEG and k.st == 0 then light_keg(k) end
            local a = 1                        -- and now away from here
            if u.x < k.x then a = -1 end
            if way_on(u.x >> 3, u.y >> 3, a) == 0 then a = -a end
            u.run = 14; u.d = a
        else
            local c, r = u.x >> 3, u.y >> 3
            for s = -1, 1, 2 do for k = 0, 4 do ignite(c + s, r - k) end end
        end
        u.torch = 0
        done(u)
        return true
    end
    return dig_role(u, o, D)
end

function not_led(u)                            -- are all those of his crew gone who should stand in front of him?
    for i = 1, na do
        local v = LA[i]
        if v.on == 1 and v.st < S_LOST and v.ord == u.ord and v.role < u.role then return false end
    end
    return true
end

-- on the quiet ------------------------------------------------------------------------------
-- A claim is a leapfrog.  The one in the lead (o.lead) runs a short way, drops flat and looks
-- ahead through his binoculars, while the other lies and waits for a sign.  When the coast is
-- clear he beckons; the other gets up, runs past him, and is the lead from then on.  Flat on the
-- ground nobody sees them and what is shot level goes over.  Once they have it they simply run.
-- o.n is how far from the flag the lead lies, o.go that he has beckoned.
HOP = 15                        -- nodes in one dash

function look_to(u, v)                         -- he turns to the other man, or if there is none, or he is right here, the way they are going
    if v ~= nil and (v.x > u.x + 8 or v.x < u.x - 8) then
        if v.x > u.x then u.d = 1 else u.d = -1 end
        return
    end
    local f, c, r = FD[u.ord], u.x >> 3, u.y >> 3
    local a, b = -1, -1
    for q = -1, 1 do                           -- the floor beside him may be a step up or down
        if a < 0 then a = dist(f, c - 1, r + q) end
        if b < 0 then b = dist(f, c + 1, r + q) end
    end
    if a >= 0 and (b < 0 or a < b) then u.d = -1 elseif b >= 0 and (a < 0 or b < a) then u.d = 1 end
end

function sneak(u, o, D)                        -- true: down he goes, here
    local c, r = u.x >> 3, u.y >> 3
    local flat = solid(c, r) and node_at(c - 1, r) == 1 and node_at(c + 1, r) == 1
    if u.role ~= o.lead then
        local v = dig_man(o, u.ord, o.lead)
        if v == nil and o.out > 1 then o.lead = u.role; o.go = 0; u.bricks = D; return false end
        if not flat or D < 3 then return false end
        u.at = 3
        look_to(u, v)                          -- he may have been on his way home, with his back to it all
    else
        if u.bricks == 0 then u.bricks = D end               -- his dash is counted from here
        if u.bricks - D < HOP or D < 8 or not flat then return false end
        u.at = 0
        look_to(u, nil)
    end
    u.wait = 0
    go(u, S_PRONE)
    return true
end

function trouble(u)                            -- anybody ahead who should not see him get up?
    for i = 1, nr do
        local v = LR[i]
        if v.on == 1 and v.st < S_FIGHT then
            local dx, dy = (v.x - u.x) * u.d, v.y - u.y
            if dx > -12 and dx < 150 and dy > -30 and dy < 30 then return true end
        end
    end
    for i = 1, MAXO do
        local a = O[i]
        if a.k == K_ARCHER and a.st < 9 then
            local dx, dy = (a.x - u.x) * u.d, a.y - u.y
            if dx > 0 and dx < 310 and dy > -14 and dy < 14 then return true end
        end
    end
    return false
end

function do_prone(u)                           -- u.at: 0 looking, 1 beckoning, 2 getting up, 3 waiting for a sign
    local o, t = ORD[u.ord], u.t
    if u.ord == 0 or o.on == 0 or o.job ~= J_CLAIM then done(u); return end
    if not solid(u.x >> 3, u.y >> 3) then start_fall(u, 0); return end
    local g = FL[o.o]
    if g.st == F_CARRIED and U[g.u].team == 0 then done(u); return end
    if u.at == 2 then
        if t > 5 then go(u, S_WALK) end
        return
    end
    if t % 2 == 1 then return end
    local D = dist(FD[u.ord], u.x >> 3, u.y >> 3)
    local v = dig_man(o, u.ord, 3 - u.role)
    if u.at == 3 then
        if t < 10 then return end
        if t % 16 == 0 then look_to(u, v) end
        if o.lead == u.role or (v == nil and o.out > 1) then
            o.lead = u.role; o.go = 0; u.bricks = D; u.at = 2; u.t = 0
        elseif o.go == 1 then                  -- his turn: past the other, and on
            o.lead = u.role; o.go = 0; u.bricks = o.n; u.at = 2; u.t = 0
        end
        return
    end
    if u.at == 0 then
        if t < 44 then return end
        u.wait = u.wait + 1                    -- how often he has looked
        if u.wait < 16 and trouble(u) then u.t = 8; return end
        if D < 0 then u.t = 8; return end
        o.n = D
        if v == nil and (o.crew < 2 or o.out > 1) then u.bricks = D; u.at = 2; u.t = 0; return end
        u.at = 1; u.t = 8; o.go = 1
        shout(W_PSST, u.x, u.y - 34)
        return
    end
    if v == nil then                           -- beckoning, until the other has run past
        if o.out > 1 then o.lead = u.role; o.go = 0; u.bricks = D; u.at = 2; u.t = 0 end
        return
    end
    if o.lead ~= u.role then
        local e = dist(FD[u.ord], v.x >> 3, v.y >> 3)
        if e >= 0 and e < D or t > 300 then u.at = 3; u.t = 0 end
    elseif t > 400 then o.go = 0; u.bricks = D; u.at = 2; u.t = 0 end
end

function way_on(c, r, d)                       -- the row one step on is at, or 0; far below counts
    for q = 0, 2 do
        local s = q
        if q == 2 then s = -1 end
        if node_at(c + d, r + s) == 1 then return r + s end
    end
    if drop_to(c + d, r) > 0 then return r end
    return 0
end

-- three men and a tunnel ----------------------------------------------------------------------
-- The first picks at the face, the second carries what falls to a heap a few steps back, the
-- third takes it from the heap home, where it is stones for walls.  If one is lost the next
-- man moves up.
function dig_man(o, i, k)                      -- the raider with role k in order i, or nil
    for q = 1, nu do
        local u = LU[q]
        if u.on == 1 and u.ord == i and u.role == k and u.st < S_LOST then return u end
    end
    return nil
end

function delivered(u, D)                       -- with a sack: to the heap, or home where it counts
    local o = ORD[u.ord]
    if u.role == 2 and D > 0 then
        local c, r = u.x >> 3, u.y >> 3
        if (o.pc > 0 and (c ~= o.pc or r ~= o.pr)) or (o.pc == 0 and dist(FD[u.ord], c, r) < o.pd) then return false end
        o.pc = c; o.pr = r
        o.pile = o.pile + u.load
        fx_add(P_PUFF, 6, 4, u.x, u.y - 4, 0, -4)
    else
        if D ~= 0 then return false end
        stones = stones + u.load
        shout(W_AYE, u.x, u.y - 40)
    end
    synth.sfx(tunes.knock)
    u.load = 0
    go(u, S_IDLE); u.wait = 10
    return true
end

function dig_role(u, o, D)
    if u.role > 1 and o.open == 0 and o.out >= o.crew and gt % 30 == u.i % 30 and dig_man(o, u.ord, u.role - 1) == nil and u.load == 0 then u.role = u.role - 1 end
    if u.role == 1 then
        if o.open == 1 then done(u); return true end
        if D > 0 then return false end
        u.d = o.d
        go(u, S_PICK)
        return true
    end
    if u.role == 2 then
        if o.open == 1 and o.face == 0 then done(u); return true end
        if D > 1 then return false end
        if o.face > 0 then u.d = o.d; go(u, S_SCOOP) else go(u, S_IDLE); u.wait = 10 end
        return true
    end
    if o.pile == 0 and o.open == 1 then
        local h = dig_man(o, u.ord, 2)
        if h == nil then done(u); return true end              -- nobody brings him any more
        if o.face == 0 and h.load == 0 then done(u); return true end
    end
    if o.pc == 0 then
        if D > o.pd then return false end
    elseif D > 2 and (u.x >> 3 ~= o.pc or u.y >> 3 ~= o.pr) then return false end
    if o.pile > 3 or (o.pile > 0 and o.open == 1) then go(u, S_SCOOP) else go(u, S_IDLE); u.wait = 16 end
    return true
end

-- at work: once a tick in the states between S_THROW and S_SCOOP -----------------------------------
function work(u)
    local o, st, t = ORD[u.ord], u.st, u.t
    if u.ord == 0 or o.on == 0 then done(u); return end
    if st == S_THROW and o.job == J_HARP then
        if t == 10 then synth.sfx(tunes.creak) end
        if t == 40 then
            if harpoon_fire(o) then synth.sfx(tunes.twang); synth.sfx(tunes.arrow) else shout(W_NOWAY, u.x, u.y - 40); refund_one(o) end
        elseif t > 70 then done(u) end
    elseif st == S_THROW then
        if t == 28 then synth.sfx(tunes.twang) end
        if t == 46 then
            for k = 0, o.h - 1 do if cell(o.c2, o.r + k) == AIR then set_cell(o.c2, o.r + k, ROPE) end end
            if n_hook < 16 then n_hook = n_hook + 1; local h = HK[n_hook]; h.x = o.c * 8 + 4 + o.d * 4; h.y = o.r * 8; h.d = o.d end
            synth.sfx(tunes.tink)
        elseif t > 58 then order_flood(u.ord); go(u, S_WALK) end
    elseif st == S_LADDER then
        if t == 40 then
            if o.h > 0 then
                for k = 0, o.h - 1 do if cell(o.c2, o.r + k) == AIR then set_cell(o.c2, o.r + k, LADDER) end end
            else
                for c = o.c + 1, o.c2 - 1 do if cell(c, o.r) == AIR then set_cell(c, o.r, PLANK) end end
            end
            synth.sfx(tunes.knock)
            fx_add(P_PUFF, 6, 3, u.x + u.d * 6, u.y - 2, 0, -4)
            o.stage = 3
            for k = 1, na do if LA[k].ord == u.ord then LA[k].ladder = 0 end end
        elseif t > 48 then done(u) end
    elseif st == S_BUILD then
        if t % 16 == 8 then synth.sfx(tunes.knock) end
        if t % 40 == 0 then
            if o.n < 4 then
                for k = 1, na do               -- not on top of anybody
                    local v = LA[k]
                    if v.on == 1 and v.x >> 3 == o.c and v.y > o.r * 8 - 34 and v.y <= o.r * 8 + 8 and v.st < S_LOST then return end
                end
                o.n = o.n + 1
                set_cell(o.c, o.r - o.n, WALL)
                fx_add(P_PUFF, 6, 3, o.c * 8 + 4, (o.r - o.n) * 8 + 6, 0, -4)
            end
            if o.n >= 4 then done(u) end
        end
    elseif st == S_AUGER then do_auger(u)
    elseif st == S_PICK then do_pick(u, o)
    elseif st == S_SCOOP then
        if t > 24 then
            local most = 2
            if u.role == 3 then most = 4 end
            if u.role == 2 then
                u.load = o.face
                if u.load > most then u.load = most end
                o.face = o.face - u.load
            else
                u.load = o.pile
                if u.load > most then u.load = most end
                o.pile = o.pile - u.load
            end
            go(u, S_WALK)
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
        done(u)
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
        done(u)
        start_fall(u, 0)
    end
end

function do_pick(u, o)                         -- three blows a column, then a step forward
    if u.t % 20 ~= 8 then return end
    local d, c, r = u.d, u.x >> 3, u.y >> 3
    local e = c + d
    synth.sfx(tunes.dig)
    fx_add(P_PUFF, 6, 4, u.x + d * 10, u.y - 12, -d * 6, -6)
    u.bricks = u.bricks + 1
    if u.bricks < 3 then return end
    u.bricks = 0
    if not diggable(c, r, d) then              -- through, or up against stone
        o.open = 1
        for k = 1, 3 do if cell(e, r - k) == STONE or cell(e, r - k) == WOOD then shout(W_CLANG, u.x, u.y - 36); synth.sfx(tunes.clang); break end end
        done(u)
        return
    end
    for k = 1, 4 do
        if cell(e, r - k) == WALL then set_cell(e, r - k, AIR); o.face = o.face + 1 else dig_cell(e, r - k) end
    end
    o.face = o.face + 1
    o.c = e
    order_flood(u.ord)
    if solid(e, r) then u.d = d; u.tx = e * 8 + 4; u.ty = u.y; go(u, S_WALK) else o.open = 1; done(u) end
end

-- drawing -------------------------------------------------------------------------------------
function draw_works(cam)                       -- behind the raiders: hooks, heaps, ropes in the air, ladders on shoulders
    ioports.gpu.texture = T_PROPS
    for i = 1, n_hook do
        local h = HK[i]
        put_d(P_HOOK, h.x - cam, h.y, h.d)
    end
    for i = 1, NORD do
        local o = ORD[i]
        if o.on == 1 then
            if o.pc > 0 and o.pile > 0 then
                local g = o.pile
                if g > 6 then g = 6 end
                put(P_HEAP + (g - 1) // 2, o.pc * 8 + 4 - cam, o.pr * 8)
            end
            if o.job == J_DIG and o.face > 0 then put(P_HEAP, o.c * 8 + 4 - o.d * 8 - cam, o.r * 8) end
            if o.team == 0 and o.stage == 0 and o.out < o.crew and demo_on == 0 then put(P_CROSS, o.ax - cam, o.ay) end
        end
    end
    for i = 1, na do
        local u = LA[i]
        local st, ladder = u.st, u.ladder
        if (st == S_THROW or st == S_LADDER or st == S_AUGER or ladder > 0) and u.on == 1 and st < S_LOST then
            local x = u.x - cam
            if st == S_THROW and u.t > 27 and u.t < 47 then      -- the hook on its way, paying out rope
                local o = ORD[u.ord]
                local hx, hy = o.c * 8 + 4 + o.d * 4 - cam, o.r * 8
                local k, fx, fy = u.t - 27, x + u.d * 6, u.dy - 24
                for q = 0, 8 do
                    local m = k * q // 8
                    put(P_ROPE, fx + (hx - fx) * m // 19 - 2, fy + (hy - fy) * m // 19 - m * (19 - m) // 6)
                end
                put_d(P_HOOK, fx + (hx - fx) * k // 19, fy + (hy - fy) * k // 19 - k * (19 - k) // 6, -u.d)
            elseif st == S_LADDER then draw_heave(u, ORD[u.ord], x)
            elseif ladder > 0 and u.role < 2 then                  -- one ladder, two men
                local v = mate(u)
                local mx, my = u.x, u.dy
                if v then mx = (u.x + v.x) // 2; my = (u.dy + v.dy) // 2
                elseif u.ord > 0 and ORD[u.ord].out < ORD[u.ord].crew then mx = u.x - u.d * 44 end             -- the other is still indoors
                put(P_LADDER, mx - cam - 56, my - 31 - ((u.x >> 3) & 1))
            elseif st == S_AUGER then
                local h = u.bricks * 8 + (u.t % 26) * 8 // 26
                if h > 64 then h = 64 end
                if h > 0 then
                    local g = (P_BIT + (u.t // 3) % 4) + 1
                    blit(T_PROPS, PX[g], PY[g] + 64 - h, 14, h, x - 7, u.y)
                end
            end
        end
    end
end

function draw_heave(u, o, x)                   -- the ladder going up, or over
    local n, k = o.h, u.t
    if k > 40 then k = 40 end
    k = k * k // 16
    if o.h == 0 then n = o.c2 - o.c - 1 end
    local a = -90 + k * 90 // 100              -- from upright to flat
    if u.d < 0 then a = -180 - a end
    if o.h > 0 then a = -180 * (1 + u.d) // 2 + u.d * (k * 90 // 100) end
    local h, w = PY[P_LADDER + 1], PX[P_LADDER + 1]
    ioports.gpu.texture = T_PROPS
    ioports.gpu.region = DYN
    ioports.gpu.minX = w
    ioports.gpu.minY = h
    ioports.gpu.maxX = w + n * 8 - 1
    ioports.gpu.maxY = h + 7
    ioports.gpu.hotX = w
    ioports.gpu.hotY = h + 4
    spr(DYN, x + u.d * 4, u.dy - 1, 1, 1, a)
end
