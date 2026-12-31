-- play.lua: one level, from the first horn to the last raider

job_left = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 }      -- -1: as often as there are men
sol_done = {}
sol_slot = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 }
sol_ord, sol_fin = {}, {}
free_on = 0                        -- 1: free play, any level with every order, as often as you like, and no clock

function level_start(n, demo)
    level = n
    n_unlit = 0; n_dark = 0
    LV = level_read(n)
    demo_on = demo
    WIDE = LV.wide; LASTC = WIDE // 8 - 1
    ground_load(n)
    gt = 0
    units_clear()
    orders_clear()
    home_x, home_y, home_d = LV.hx, LV.hy, LV.hd
    keep_x, keep_y, keep_d = LV.kx, LV.ky, LV.kd
    back_x, back_y = LV.bx, LV.by
    post_x, post_y = LV.fx, LV.fy      -- where our flag stands
    goal_x, goal_y = LV.sx, LV.sy      -- the door rivals come from, and carry it to
    n_all = LV.n                       -- how many we are; in the endless raid more turn up
    n_out, n_lost, men_home = 0, LV.held, LV.n - LV.held
    stones = LV.stones
    r_out, n_rivals = 0, 0
    n_march, r_back, r_next, r_every = LV.rn, 0, 0, LV.revery
    clock = LV.time                    -- seconds, or 0: nobody is counting
    if free_on == 1 then clock = 0 end
    flag_home(1); flag_home(2)
    r_late, chasers, watch = 0, 0, 0
    grabbed, stolen = 0, 0             -- when theirs was first taken; ours is gone for good
    offers()
    castle_load()
    things_load(LV)
    breathe()
    dark_load()
    mob_clear()
    breathe()
    harpoons_clear()
    for j = 1, NJOB do job_left[j] = LV.jobs[j]; if free_on == 1 then job_left[j] = -1 end end
    job = 1
    for i = 1, #LV.sol // 5 do sol_done[i] = 0; sol_ord[i] = 0; sol_fin[i] = 0 end
    endless_load()
    bats_load()
    fields_start()
    gt = 0                             -- game ticks
    play_t = 0                         -- frames shown
    taken = 0                          -- their flag is home (tick it happened)
    over = 0                           -- 0 playing, 1 won, 2 lost; over_t counts
    over_t = 0
    why = 0                            -- 1 rivals, 2 time, 3 everybody is a prisoner
    shake = 0
    frozen = 0
    cur_x, cur_y, cur_v = home_x + home_d * 70, home_y - 14, 0
    target, tcata, aimed = 0, 0, 0
    job_show = 0
    aim_ver = 0
    aim_cost, draw_cost = 0, 0         -- what the last ones took, in cycles
    cam = keep_x - 320
    clamp_cam()
    mini = tilemap.get(PIECES, 4, n - 1)
    top_y = 8
    if mini > 0 then top_y = 54 end
    hq_more = 0
end

function clamp_cam()
    if cam < 0 then cam = 0 end
    if cam > WIDE - 640 then cam = WIDE - 640 end
end

-- the fields everybody shares ------------------------------------------------------------
function fields_start()
    next_f = 0
    stamp = stamp + 1; busy = 0                -- nothing known yet: forget the ways of the last level
    for k = 1, FP do FD[k].s = stamp * FAR end
    local f = FD[FH]
    field_open(f, 0)
    field_seed(f, home_x >> 3, home_y >> 3)
    if LV.h2n > 0 then field_seed(f, LV.h2x >> 3, LV.h2y >> 3) end
    if back_x ~= home_x or back_y ~= home_y then field_seed(f, back_x >> 3, back_y >> 3) end
    f = FD[FG]
    field_open(f, 1)
    field_seed(f, goal_x >> 3, goal_y >> 3)
    if keep_x ~= goal_x or keep_y ~= goal_y then field_seed(f, keep_x >> 3, keep_y >> 3) end
    if LV.r2n > 0 then field_seed(f, LV.r2x >> 3, LV.r2y >> 3) end
    if LV.rn > 0 then
        to_our_flag(FD[FR], 1)
    end
    to_our_flag(FD[FP], 0)
    fr_x, fr_y, fc_x, fc_y = post_x, post_y, 0, 0
end

function to_our_flag(f, cross)                 -- the way to our roof: by either door
    field_open(f, cross)
    field_seed(f, post_x >> 3, post_y >> 3)
    if LV.phys == 0 and LV.h2n > 0 then field_seed(f, LV.h2x >> 3, LV.h2y >> 3) end
end

function fields_tick()                         -- the flags move, and so do the floods that lead to them
    if gt % 20 == 0 and LV.rn > 0 and moved_on(FD[FR], 60) and (FL[1].x ~= fr_x or FL[1].y ~= fr_y) then
        fr_x = FL[1].x; fr_y = FL[1].y
        if FL[1].st == F_BASE then to_our_flag(FD[FR], 1) else field_open(FD[FR], 1); field_seed(FD[FR], fr_x >> 3, fr_y >> 3) end
    end
    if gt % 30 == 10 and moved_on(FD[FC], 1) and (chasers > 0 or FL[2].st == F_LYING) and (FL[2].x ~= fc_x or FL[2].y ~= fc_y) then
        fc_x = FL[2].x; fc_y = FL[2].y
        field_open(FD[FC], 1); field_seed(FD[FC], fc_x >> 3, fc_y >> 3)
    end
    path_tick()
end

-- rivals come out at their times, as soon as there is a way to our flag or a tool to make one
function spawn_tick()
    if over > 0 then return end
    if gt == 40 then synth.sfx(tunes.horn) end
    local due = gt >= r_next
    if r_out < LV.rn and LV.endless == 0 then due = gt >= LV.rfirst + r_out * LV.revery + r_late end
    if due and waiting() > 0 and LV.most > 0 and nr >= LV.most then due = false; r_late = r_late + 1 end
    if due and waiting() > 0 then
        local k = LV.kit[r_out % kits() + 1]
        local x, y, d = LV.sx, LV.sy, LV.sd
        if LV.r2n > 0 and (r_out + 1) % LV.r2n == 0 then x = LV.r2x; y = LV.r2y; d = LV.r2d end
        if LV.again == 1 and dist(FD[FR], x >> 3, y >> 3) < 0 then                -- no way from there: then by the other door
            if x ~= LV.sx or y ~= LV.sy then x = LV.sx; y = LV.sy; d = LV.sd
            elseif LV.r2n > 0 then x = LV.r2x; y = LV.r2y; d = LV.r2d end
        end
        if (k < 4 or k == 13) and LV.endless == 1 and dist(FD[FR], x >> 3, y >> 3) < 0 and FD[FR].st == 3 then k = way_kit() end
        if (k < 4 or k == 13) and dist(FD[FR], x >> 3, y >> 3) < 0 then
            if FD[FR].st == 3 then r_late = r_late + 1 end
        else
            r_out = r_out + 1
            r_next = gt + r_every
            local u = unit_new(1, x, y, d, r_out)
            if u then
                n_rivals = n_rivals + 1; equip(u, k)
                if k == 13 then mob_rivals(u, x, y, d) end
            end
        end
    end
    if left_at > 0 and chasers < LV.chase + raid_n // 3 and (LV.endless == 0 or waiting() > 0) and gt >= left_at + 80 + chasers * 40 then
        if LV.endless == 1 then r_out = r_out + 1 end          -- there they are the ones who would have marched
        chasers = chasers + 1
        local u = unit_new(1, keep_x, keep_y, keep_d, 50 + chasers)
        if u then
            n_rivals = n_rivals + 1; u.plan = P_CHASE; u.pluck = 2
            shout(W_THIEF, u.x, u.y - 44); synth.sfx(tunes.alarm)
        end
    end
end

function way_kit()                             -- no way to our flag: who of theirs has something to make one with?
    for i = 1, #LV.kit do
        local k = LV.kit[i]
        if k > 3 and k ~= 9 and k ~= 10 and k < 12 then return k end
    end
    return 0
end

REST = 300                      -- ticks a freed rival needs by the fire before he marches again

function waiting() return n_march + r_back - r_out end        -- rivals by their fire who will march

function rival_home(u)                         -- a rival is back at his own door: in some levels he goes again
    u.on = 0; roster = 1; n_rivals = n_rivals - 1
    if LV.again == 0 then return end
    r_back = r_back + 1
    if r_next < gt + REST then r_next = gt + REST end
end

-- what a rival brings along: 0 nothing, 1 two balloons, 2 a shield, 3 both; and from 4 on whatever the job
-- in KIT_JOB takes, which he does at the first place the level names for it where it can still be done
KIT_JOB = { 0, 0, 0, J_ROPE, J_TORCH, J_LADDER, J_HARP, J_AUGER, J_BOW, J_GUARD, J_DIG, J_WALL, J_MOB }

function equip(u, k)
    u.plan = P_RAID
    if k == 1 or k == 3 then u.pluck = 2 end
    if k == 2 or k == 3 then u.shield = 1; u.guard = u.d end
    if k < 4 or k == 13 then return end
    local j, s = KIT_JOB[k], LV.spots
    for i = 1, #s // 3 do
        if s[i * 3 - 2] == k and not (j < J_SHIELD and manned(s[i * 3 - 1], s[i * 3])) then
            local n = order_give(j, s[i * 3 - 1], s[i * 3], 1)
            if n > 0 then
                ORD[n].crew = 1; ORD[n].out = 1
                u.plan = P_OUT; u.ord = n; u.job = j; u.role = 1
                if j == J_TORCH then u.torch = 1 elseif j == J_LADDER then u.ladder = 1
                elseif j == J_BOW then u.bow = 1 elseif j == J_GUARD then u.pluck = 3 end
                return
            end
        end
    end
end

function manned(x, y)                          -- one of theirs stays there already, or is on his way
    for i = 1, na do
        local u = LA[i]
        if u.on == 1 and u.team == 1 then
            if u.plan == P_STAY and u.x - x < 24 and x - u.x < 24 and u.y - y < 40 and y - u.y < 40 then return true end
            if u.plan == P_OUT and u.ord > 0 and (u.job == J_BOW or u.job == J_GUARD) then
                local o = ORD[u.ord]
                if o.c * 8 - x < 24 and x - o.c * 8 < 24 then return true end
            end
        end
    end
    return false
end

-- the level's own solution: job, x, y, not before, and what it waits for.  A negative time counts from
-- the end of everything that is listed before it
function solution_tick()
    local s = LV.sol
    if gt % 4 ~= 0 then return end
    local clear, last = true, 0
    for i = 1, #s // 5 do
        local at = s[i * 5 - 1]
        if at < 0 then at = last - at; if not clear then at = 999998 end end
        if gt >= at and gt >= sol_done[i] then
            local k = i * 5 - 4
            local j, x, y = s[k], s[k + 1], s[k + 2]
            if j == 99 then
                O[x].a = y; O[x].ver = 0
                sol_done[i] = 999999
            elseif j == 98 then
                target_near(x, y)
                if target > 0 then recall(U[target]); sol_done[i] = 999999 end
            elseif supplied(j) and men_home >= s[k + 4] then
                local n = order_give(j, x, y, 0)
                if n > 0 then
                    sol_slot[n] = i
                    sol_ord[i] = n
                    sol_done[i] = 999999
                else sol_done[i] = gt + 40 end
            end
        end
        if sol_done[i] < 999999 then clear = false
        elseif sol_fin[i] == 0 then
            local n = sol_ord[i]
            if n > 0 and sol_slot[n] == i and ORD[n].on == 1 then clear = false else sol_fin[i] = gt end
        end
        if sol_fin[i] > last then last = sol_fin[i] end
    end
end

function order_refused(n)                      -- a solution tries again in a while
    if demo_on == 1 then sol_done[sol_slot[n]] = gt + 60 end
end

function sim_tick()
    gt = gt + 1
    spawn_tick()
    roll_call()
    if demo_on == 1 and over == 0 then solution_tick() end
    fields_tick()
    local l, n = LA, na
    if LV.endless == 1 then l = U; n = MAXU end          -- there the freed turn up in the middle of a tick
    for i = 1, n do
        local u = l[i]
        if u.on == 1 and (over ~= 1 or u.st >= S_LOADED or u.st == S_FALL or u.team == 1) then unit_tick(u) end
    end
    for i = 1, NORD do if ORD[i].on == 1 then order_tick(i) end end
    if gt % 4 == 1 then mob_tick() end         -- not in the ticks with meetings()
    if gt % 2 == 0 and over == 0 then meetings(); pelt() end
    things_tick()
    harpoons_tick()
    flags_tick()
    prisons_tick()
    bats_tick()
    if LV.endless == 1 then endless_tick() end
    for i = 1, 2 do if RF[i].wet > 0 then RF[i].wet = RF[i].wet - 1 end end
    fire_tick()
    fx_tick()
    if shake > 0 then shake = shake - 1 end
    if over == 0 then judge() else over_t = over_t + 1 end
end

function judge()
    local left = n_all - n_lost
    if taken > 0 then over = 1
    elseif stolen == 1 then over = 2; why = 1
    elseif left == 0 then over = 2; why = 3
    elseif clock > 0 and gt >= clock * 60 then over = 2; why = 2 end
    if over == 1 then
        synth.play(tunes.win)
        n_in = n_all - n_lost
        for i = 1, MAXU do                     -- everybody down tools
            local u = U[i]
            if u.on == 1 and u.team == 0 and u.st < S_LOADED and u.st ~= S_FALL then go(u, S_IDLE) end
            if u.on == 1 and u.team == 1 and u.st < S_LOST then        -- and they have had enough: home, and no more throwing
                u.plan = P_HOME; u.ord = 0; u.free = 1; u.wait = 0
                if u.st < S_LOADED and u.st ~= S_FALL and u.st ~= S_CLIMB then snap(u); go(u, S_IDLE) end
            end
        end
    end
    if over == 2 then n_in = n_all - n_lost; synth.play(tunes.lose) end
end

function stars_for(n)                          -- raiders still standing when the flag comes home
    if n >= LV.gold then return 3 end
    if n >= LV.quota then return 2 end
    return 1
end

-- the cursor --------------------------------------------------------------------------
function target_near(x, y)                     -- one of ours who could be called home
    target = 0
    local best = 500
    for i = 1, nu do
        local u = LU[i]
        if u.on == 1 and u.st < S_FIGHT and (u.plan == P_STAY or u.plan == P_OUT) then
            local dx, dy = u.x - x, u.y - 14 - y
            local q = dx * dx + dy * dy
            if q < best then best = q; target = u.i end
        end
    end
end

function find_target()
    target_near(cur_x, cur_y)
    tcata = 0
    for i = 1, n_cata do
        local o = O[i]
        local dx, dy = o.x - cur_x, o.y - 14 - cur_y
        if dx * dx + dy * dy < 500 then tcata = i end
    end
end

FULL = 250000                   -- cycles in a frame
aim_late, aim_most = 0, 30000

function aim_tick()                            -- where the order would be carried out: a long search, so only
    if tcata > 0 or over > 0 then return end   -- when this frame has the time for it
    aim_late = aim_late + 1
    if aim_late < 3 and job_was == job then return end
    if job_was == job and (job ~= J_HARP or hq_more == 0) and aim_cx == cur_x and aim_cy == cur_y and aim_ver == ver and job > J_ATTACK and job ~= J_TORCH then return end      -- nothing has changed
    local t = system.cycles()
    if job_was ~= job then aim_cost = aim_most end                 -- another order may take longer to look up
    if t + aim_cost + aim_cost // 4 + draw_cost > FULL * 88 // 100 then
        aim_cost = aim_cost - aim_cost // 16               -- one dear search must not be the last: expect a little less each time
        if job_was ~= job then aim_most = aim_most - aim_most // 16 end
        return
    end
    aim_late = 0
    if job_was ~= job then hq_more = 0 end
    job_was = job
    local more = false
    if job == J_HARP and hq_more == 1 then more = harpoon_search(14)           -- a harpoon takes several looks; the old mark stays meanwhile
    else
        aim_cx = cur_x; aim_cy = cur_y; aim_ver = ver
        spot_tries = 14
        more = spot(job, cur_x, cur_y, 0)
        spot_tries = 99999
    end
    if job ~= J_HARP or hq_more == 0 then aimed = 0 end
    if more then aimed = 1; aim_x = sp_x; aim_y = sp_y; aim_c = sp_c; aim_r = sp_r end
    t = system.cycles() - t
    if t > aim_cost then aim_cost = t elseif t >= 0 then aim_cost = (aim_cost * 3 + t) // 4 end
    if t > aim_most then aim_most = t end
end

function on_offer(j) return LV.jobs[j] ~= 0 or free_on == 1 or LV.endless == 1 end       -- a card for it at the bottom?

OFFER, HAVE = {}, {}            -- the jobs with a card, in order, and for every job: is there somebody, and something, to do it with?
for i = 1, NJOB do OFFER[i] = 0; HAVE[i] = false end
n_offer, look_at = 0, 1

function offers()
    n_offer = 0
    for j = 1, NJOB do
        if on_offer(j) then n_offer = n_offer + 1; OFFER[n_offer] = j end
        HAVE[j] = supplied(j) and anybody(j)
    end
end

function look_over()                           -- that takes asking everybody: so one card a frame, and the chosen one
    look_at = look_at % n_offer + 1
    local j = OFFER[look_at]
    HAVE[j] = supplied(j) and anybody(j)
    if j ~= job then HAVE[job] = supplied(job) and anybody(job) end
end

function next_job(d)                           -- the next card one can play: the grey ones are passed over
    local grey, j = 0, job                     -- unless there is nothing but grey ones, as when everybody is out
    for i = 1, NJOB - 1 do
        j = j + d
        if j > NJOB then j = 1 end
        if j < 1 then j = NJOB end
        if on_offer(j) then
            HAVE[j] = supplied(j) and anybody(j)
            if HAVE[j] then grey = j; break end
            if grey == 0 then grey = j end
        end
    end
    if grey > 0 and (HAVE[grey] or not (supplied(job) and anybody(job))) then
        job = grey
        synth.sfx(tunes.pick)
    else synth.sfx(tunes.nope) end
    job_show = 150
end

function play_input()
    local mx, my = 0, 0
    if btn(0) then mx = -1 end
    if btn(1) then mx = mx + 1 end
    if btn(2) then my = -1 end
    if btn(3) then my = my + 1 end
    frozen = 0
    if btn(8) then frozen = 1 end
    if mx ~= 0 or my ~= 0 then
        if cur_v < 28 then cur_v = cur_v + 1 end
        local v = 2 + cur_v // 5
        if frozen == 1 then v = 6 + cur_v * 3 // 4 end               -- to look round in: from end to end of a wide level in two seconds
        cur_x = cur_x + mx * v
        cur_y = cur_y + my * v
        if cur_x < 4 then cur_x = 4 end
        if cur_x > WIDE - 5 then cur_x = WIDE - 5 end
        if cur_y < 8 then cur_y = 8 end
        if cur_y > 312 then cur_y = 312 end
    else
        cur_v = 0
    end
    if btnp(8) then synth.sfx(tunes.pick) end
    if frozen == 1 then
        if btnp(9) then hop(0) elseif btnp(10) then hop(1) end
    else
        if btnp(9) then next_job(-1) end
        if btnp(10) then next_job(1) end
    end
    find_target()
    if btnp(6) then
        if target > 0 then recall(U[target]) else synth.sfx(tunes.nope) end
    end
    if btnp(5) then
        if tcata > 0 then
            local o = O[tcata]
            o.a = o.a % 3 + 1
            cata_aim(o)
            synth.sfx(tunes.creak)
        elseif supplied(job) and hands(job) > 0 then
            if order_give(job, cur_x, cur_y, 0) > 0 then
                synth.sfx(tunes.pick)
                fx_add(P_SPARK, 3, 4, sp_x, sp_y - 10, 0, -6)
            else synth.sfx(tunes.nope) end
        else
            if hands(job) == 0 then shout(W_EMPTY, cur_x, cur_y - 20) end
            synth.sfx(tunes.nope)
        end
    end
end

function follow_cursor()
    local want = cam
    if cur_x - cam > 470 then want = cur_x - 470 end
    if cur_x - cam < 170 then want = cur_x - 170 end
    local e = want - cam
    if e > 9 then e = 9 + (e - 9) // 8 end
    if e < -9 then e = -9 + (e + 9) // 8 end
    cam = cam + e
    clamp_cam()
end

-- a wide level is three screens and more: the whole of it, a dot a cell, over the picture ------------------
MINI_X, MINI_TOP = 192, 5
mini_a = 255                    -- how solid it is
mini = 0                        -- which picture; 0: a level like any other
top_y = 8                       -- where the news goes: under it

function draw_mini(cam)
    if mini == 0 then return end
    local x, y = MINI_X, MINI_TOP
    if cur_y < 72 and cur_x - cam > x - 30 and cur_x - cam < x + 286 then        -- out of the way of whoever wants to see what is behind it
        if mini_a > 60 then mini_a = mini_a - 15 end
    elseif mini_a < 255 then mini_a = mini_a + 15 end
    rectfill(x - 3, y - 3, x + 259, y, rgba(18, 17, 15, mini_a))
    rectfill(x - 3, y + 40, x + 259, y + 43, rgba(18, 17, 15, mini_a))
    rectfill(x - 3, y, x, y + 40, rgba(18, 17, 15, mini_a))
    rectfill(x + 256, y, x + 259, y + 40, rgba(18, 17, 15, mini_a))
    alpha(mini_a)
    blit(T_DECO, (mini - 1) % 3 * 258, MINI_Y + (mini - 1) // 3 * 42, 256, 40, x, y)
    opaque()
    local a = x + (cam >> 3)
    rectfill(a, y, a + 80, y + 40, rgba(255, 210, 60, 90))
    ioports.gpu.texture = -1                   -- the dots: like rectfill, only all of a colour at once
    ioports.gpu.region = 256
    ioports.gpu.scaleX = 3.0
    ioports.gpu.scaleY = 4.0
    ioports.gpu.multiply = rgba(250, 250, 250)
    for i = 1, nr do dot(LR[i], x, y) end
    ioports.gpu.multiply = rgba(200, 40, 20)
    for i = 1, nu do dot(LU[i], x, y) end
    opaque()
    for i = 1, 2 do                            -- the flags, or where they are now
        local f, k = FL[i], rgba(18, 17, 15)
        if i == 2 then k = rgba(250, 250, 250) end
        if i == 1 or taken == 0 then
            local fx, fy = x + (f.x >> 3), y + (f.y >> 3) - 7
            if fy < y then fy = y end
            rectfill(fx - 1, fy - 1, fx + 6, fy + 5, rgba(230, 86, 24))
            rectfill(fx, fy, fx + 5, fy + 4, k)
        end
    end
    a = x + (cur_x >> 3)
    rectfill(a, y - 3, a + 1, y, rgba(255, 210, 60))
end

function dot(u, x, y)
    if u.on == 0 or n_unlit > 0 and u.team == 1 and hall_at(u.x, u.y) > 0 then return end
    ioports.gpu.x = x + (u.x >> 3) - 1
    ioports.gpu.y = y + (u.y >> 3) - 4
    ioports.gpu.draw("zoom")
end

-- Y held: everything stands still, the cursor flies, and L and R are the two castles ---------------------
function hop(b)                                -- 0 to the castle on the left, 1 to the one on the right
    local x, y = home_x + home_d * 40, home_y - 14
    if (b == 0) == (keep_x < home_x) then x = keep_x + keep_d * 40; y = keep_y - 14 end
    cur_x = x; cur_y = y; cur_v = 0
    if cur_y < 8 then cur_y = 8 end
    synth.sfx(tunes.pick)
end

-- drawing ------------------------------------------------------------------------------
function draw_flag(x, y, g)
    prop(g + (play_t // 6) % 8, x, y)
end

function draw_world()
    local c = cam
    if shake > 0 then
        c = c + ((shake * 7) % 5 - 2) * shake // 8
        if c < 0 then c = 0 end
        if c > WIDE - 640 then c = WIDE - 640 end
    end
    ground_update_rows()
    backdrop(LV.bg, c * 192 // (WIDE - 640), play_t + level * 1700)     -- no two levels start with the same sky
    -- behind the battlements, so before the castles are
    for i = 1, 2 do if RF[i].front == 1 then draw_roof(i, c) end end
    draw_ground(c)
    draw_bats(c)
    draw_things(c)
    draw_lamps(c)
    -- the moat laps
    for m = 1, #LV.moats // 3 do
        local y, x, w = LV.moats[m * 3 - 2], LV.moats[m * 3 - 1] - c, LV.moats[m * 3]
        while w > 0 do
            local n = 16
            if w < 16 then n = w end
            if x < 640 and x > -128 then
                local g = (P_WAVE + (play_t // 8) % 4) + 1
                blit(T_PROPS, PX[g], PY[g], n * 8, 8, x, y - 4)
            end
            x = x + 128; w = w - 16
        end
    end
    if taken == 0 then draw_flags(c) else draw_won(c) end
    for i = 1, 2 do if RF[i].front == 0 then draw_roof(i, c) end end
    draw_camp(home_x, home_y, home_d, men_home - watch_of(men_home), 0, c)
    -- theirs: those who will march, and at their castle those who will come after a stolen flag
    local wait, watchers = waiting(), LV.chase - chasers
    if LV.endless == 1 then watchers = 0 end
    if goal_x == keep_x and goal_y == keep_y then wait = wait + watchers; watchers = 0 end
    if wait > 0 then draw_camp(goal_x, goal_y, LV.sd, wait, 1, c) end
    if watchers > 0 then draw_camp(keep_x, keep_y, keep_d, watchers, 1, c) end
    draw_harpoons(c)
    draw_prisons(c)
    draw_works(c)
    draw_team(1, c)
    draw_team(0, c)
    draw_marks(c)
    draw_dark(c)
    draw_fire(c)
    draw_flying(c)
    draw_lost_sight()
end

-- those who are not out: a third keep watch up on the roof (src/castle.lua), and have to fight
-- if rivals get that far.  The rest sit round the fire, as far as there is floor to sit on
CAMP_AT = { 24, 68, -26, 82, -40, 96, 10, -54, 110, -68 }
FIRE_AT = 46

function watch_of(n)                           -- how many of n are up there
    if n < 3 then return 0 end
    if n > 11 then return 4 end
    return (n + 1) // 3
end



function draw_camp(x, y, d, n, team, cam)
    local r = y >> 3
    ioports.gpu.texture = T_BLACK + team
    local k = 0
    for i = 1, 10 do
        if k == n then break end
        local at = x + CAMP_AT[i] * d
        local c = at >> 3
        if at > 8 and at < WIDE - 8 and solid(c, r) and cell(c, r - 1) == AIR then
            k = k + 1
            if at - cam > -30 and at - cam < 670 then
                local g = A_SIT + (play_t // 9 + i * 3) % N_SIT
                if i % 4 == 0 then g = A_NAP + (play_t // 11 + i) % N_NAP
                elseif i == 5 then g = A_IDLE + (play_t // 8 + i * 3) % N_IDLE end
                local f = -d
                if CAMP_AT[i] < FIRE_AT then f = d end
                put_d(g, at - cam, y, f)
            end
        end
    end
    local at = x + d * FIRE_AT
    if at - cam > -30 and at - cam < 670 and solid(at >> 3, r) then prop(P_CAMPFIRE + (play_t // 5) % 8, at - cam, y + 1) end
end



function draw_won(cam)                         -- their flag, going up beside our door
    local up = (gt - taken) // 2
    if up > 26 then up = 26 end
    ioports.gpu.texture = T_PROPS
    put_d(P_BANNER1 + 6 + (play_t // 6) % 6, back_x - cam + 22, back_y + 4 - up, -1)
end

function draw_card(j, x, on)
    local g, y = P_CARD, 321
    if on then g = P_CARD + 1; y = 318 end
    local have = HAVE[j]
    if not have then g = P_CARD + 2 end
    prop(g, x, y)
    if not have then alpha(110) end
    put(P_ICON + j - 1, x + 15, y + 34)
    if j == J_WALL then if free_on == 0 then number(P_FONTSI, x + 27, y + 5, stones // WALLCOST) end
    elseif job_left[j] >= 0 then number(P_FONTSI, x + 29, y + 5, job_left[j]) end
    opaque()
end

function draw_hud()
    prop(P_PANEL, 0, 316)
    local x, w, at = 5, 45, 5
    if n_offer > 8 then w = (376 - 43) // (n_offer - 1) end          -- held like a hand of cards
    look_over()
    for i = 1, n_offer do
        local j = OFFER[i]
        if j == job then at = x else draw_card(j, x, false) end
        x = x + w
    end
    draw_card(job, at, true)
    if job_show > 0 then
        job_show = job_show - 1
        local w = text_w(P_FONTSI, TX[X_HELP + job - 1]) + 20
        if job_show < 12 then alpha(job_show * 20) end
        rectfill(5, 294, w + 5, 312, rgba(246, 241, 230, 225))
        text(P_FONTSI, 14, 296, TX[X_HELP + job - 1])
        opaque()
    end
    -- the numbers
    x = 384
    for i = 2, 1, -1 do
        if i == 2 or LV.rn > 0 then
            local f, w = FL[i].st, X_F_THEIRS
            prop(P_FLAG1 + (i - 1) * 8 + (play_t // 6) % 8, x, 332)
            if i == 1 then w = X_F_SAFE end
            if f == F_CARRIED then
                w = X_F_GOT
                if (U[FL[i].u].team == 1) then w = X_F_STOLEN end
            elseif f == F_LYING then w = X_F_LYING end
            if i == 2 and taken > 0 then w = X_F_HOME end
            if i == 1 and f == F_CARRIED and (play_t // 12) % 2 == 0 then ioports.gpu.multiply = rgba(255, 150, 60) end
            text(P_FONTSP, x + 33, 319, TX[w])
            opaque()
            x = x + 98
        end
    end
    number(P_FONTSP, 612, 338, men_home)
    rectfill(589, 334, 610, 358, rgba(246, 241, 230))          -- one of ours, so he is black: on a light card, to be seen
    ioports.gpu.texture = T_BLACK
    spr(A_IDLE, 600, 357, 0.72, 0.72)
    local s = clock - gt // 60
    if clock == 0 then s = gt // 60 end        -- nobody is counting: how long it has been
    if s < 0 then s = 0 end
    if clock > 0 and s < 30 and (play_t // 15) % 2 == 0 then ioports.gpu.multiply = rgba(255, 150, 60) end
    x = number(P_FONTSP, 590, 319, s // 60)
    x = text(P_FONTSP, x, 319, ":")
    if s % 60 < 10 then x = number(P_FONTSP, x, 319, 0) end
    number(P_FONTSP, x, 319, s % 60)
    opaque()
    draw_tug(382, 338)
    if LV.endless == 1 then endless_hud() end
end

function share(x, from, to)                    -- how far along, in percent
    local k = (x - from) * 100 // (to - from)
    if k < 0 then return 0 end
    if k > 96 then return 96 end
    return k
end

-- the tug of war: their flag on its way to us pulls the knot right, ours going away pulls it left
function draw_tug(x, y)
    local w = 200
    rectfill(x - 2, y - 1, x + w + 2, y + 17, rgba(12, 11, 10))
    local k = 0
    if taken > 0 then k = 100 elseif stolen > 0 then k = -100
    else
        k = share(FL[2].x, keep_x, back_x)
        if LV.rn > 0 then k = k - share(FL[1].x, home_x, keep_x) end
    end
    local want = (w - 24) // 2 + k * (w - 24) // 200
    if tug == nil or play_t < 2 then tug = want end
    if tug < want then tug = tug + 1 elseif tug > want then tug = tug - 1 end
    local m = x + 12 + tug
    rectfill(x, y + 1, m, y + 15, rgba(58, 54, 49))
    rectfill(m, y + 1, x + w, y + 15, rgba(250, 247, 238))
    rectfill(x + 4, y + 7, x + w - 4, y + 9, rgba(176, 160, 126))
    local i = x + 8 + (tug % 9)
    ioports.gpu.texture = -1                   -- the strands: twenty times rectfill(i, y + 7, i + 2, y + 9), at a tenth of the cost
    ioports.gpu.region = 256
    ioports.gpu.multiply = rgba(96, 84, 62)
    ioports.gpu.scaleX = 3.0
    ioports.gpu.scaleY = 3.0
    ioports.gpu.y = y + 7
    while i < x + w - 5 do
        ioports.gpu.x = i
        ioports.gpu.draw("zoom")
        i = i + 9
    end
    opaque()
    rectfill(m - 2, y + 3, m + 2, y + 13, rgba(230, 86, 24))
    ioports.gpu.texture = T_PROPS
end

function draw_cursor()
    if tcata > 0 then
        local o = O[tcata]
        draw_arc(o, cam)
        prop(P_CURSOR + 1, o.x - cam, o.y - 18)
        tag(P_FONTSI, o.x - cam, o.y - 68, TX[X_RANGE])
        for i = 1, 3 do
            if i <= o.a then rectfill(o.x - cam - 23 + i * 11, o.y - 46, o.x - cam - 15 + i * 11, o.y - 43, rgba(230, 86, 24)) end
        end
        return
    end
    prop(P_CURSOR, cur_x - cam, cur_y)
    if target > 0 then
        local u = U[target]
        tag(P_FONTSI, u.x - cam, u.dy - 72, TX[X_RECALL])
    end
    local x, y = cur_x - cam, cur_y - 46
    if aimed == 1 then
        x = aim_x - cam; y = aim_y - 42
        if job == J_HARP then                  -- where it will be shot from, and the way of the rope
            local z, w = aim_c * 8 + 4 - cam, aim_r * 8 - ROPE_Y
            alpha(140); put_d(P_GUN, z, aim_r * 8, x - z); opaque()
            for i = 0, 11 do
                local k = i * 12 + play_t // 3 % 12
                put(P_DOT, z + (x - z) * k // 144, w + (aim_y - w) * k // 144)
            end
        end
        prop(P_CURSOR + 1, x, aim_y)
    else alpha(120) end
    if y < 20 then y = 20 end
    if x < 60 then x = 60 elseif x > 580 then x = 580 end
    tag(P_FONTSI, x, y, TX[X_JOB + job - 1])
    ioports.gpu.texture = T_BLACK              -- how many it takes
    for i = 1, CREW[job] do spr(A_IDLE, x + i * 9 - CREW[job] * 5 - 4, y - 6, 0.45, 0.45) end
    opaque()
end
