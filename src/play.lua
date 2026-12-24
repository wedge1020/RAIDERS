-- play.lua: one level, from the first horn to the last raider

job_left = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 }
sol_done = {}

function level_start(n, demo)
    level = n
    LV = LEVELS[n]
    demo_on = demo
    ground_load(n)
    units_clear()
    home_x, home_y, home_d = LV.hx, LV.hy, LV.hd
    keep_x, keep_y, keep_d = LV.kx, LV.ky, LV.kd
    back_x, back_y = LV.bx, LV.by
    post_x, post_y = LV.fx, LV.fy      -- where our flag stands
    goal_x, goal_y = LV.sx, LV.sy      -- the door rivals come from, and carry it to
    n_out, n_field, n_lost = 0, 0, 0
    r_out, n_rivals = 0, 0
    flag_home(1); flag_home(2)
    grabbed, stolen = 0, 0             -- when theirs was first taken; ours is gone for good
    things_load(LV)
    for j = 1, NJOB do job_left[j] = LV.jobs[j] end
    job = 1
    while job < NJOB and job_left[job] == 0 do job = job + 1 end
    any_job = job_left[job]            -- 0: a level of catapults alone
    for i = 1, #LV.sol // 7 do sol_done[i] = 0 end
    gt = 0                             -- game ticks
    play_t = 0                         -- frames shown
    taken = 0                          -- their flag is home (tick it happened)
    over = 0                           -- 0 playing, 1 won, 2 lost; over_t counts
    over_t = 0
    why = 0                            -- 1 rivals, 2 time, 3 too few left
    shake = 0
    frozen = 0
    cur_x, cur_y, cur_v = home_x + home_d * 70, home_y - 14, 0
    target, tcata = 0, 0
    job_show = 0
    cam = keep_x - 320
    clamp_cam()
end

function clamp_cam()
    if cam < 0 then cam = 0 end
    if cam > 384 then cam = 384 end
end

function spawn_tick()
    if n_out < LV.n and gt >= 60 + n_out * LV.every then
        n_out = n_out + 1
        n_field = n_field + 1
        if LV.h2n > 0 and n_out % LV.h2n == 0 then unit_new(0, LV.h2x, LV.h2y, LV.h2d, n_out)
        else unit_new(0, home_x, home_y, home_d, n_out) end
        if n_out == 1 then synth.sfx(tunes.horn) end
    end
    if over == 0 and r_out < LV.rn and gt >= LV.rfirst + r_out * LV.revery then
        r_out = r_out + 1
        n_rivals = n_rivals + 1
        local u = nil
        if LV.r2n > 0 and r_out % LV.r2n == 0 then u = unit_new(1, LV.r2x, LV.r2y, LV.r2d, r_out)
        else u = unit_new(1, LV.sx, LV.sy, LV.sd, r_out) end
        if u then equip(u, LV.kit[(r_out - 1) % #LV.kit + 1]) else n_rivals = n_rivals - 1 end
    end
end

function equip(u, k)                           -- what a rival brings along
    if k == 1 then u.fork = 2
    elseif k == 2 then u.shield = 1
    elseif k == 3 or k == 7 then u.climb = 1 end
    if k == 4 or k == 7 then u.rope = 1
    elseif k == 5 then u.torch = 1
    elseif k == 6 then u.ladder = 1 end
end

function solution_tick()               -- the level's own solution, played by the rules
    local s = LV.sol
    for i = 1, #s // 7 do
        if sol_done[i] == 0 then
            local k = i * 7 - 6
            local j = s[k]
            if gt >= s[k + 4] then
                if j == 99 then
                    local o = O[s[k + 1]]
                    -- things are numbered; a catapult is found by its place in the list
                    o.a = s[k + 2]
                    sol_done[i] = 1
                else
                    local who, x, d = s[k + 1], s[k + 2], s[k + 3]
                    for q = 1, nu do
                        local u = LU[q]
                        if u.on == 1 and u.team == 0 and (who == 0 or u.n == who) then
                            if (d == 0 or (u.d == d and (u.x - x) * d >= 0)) and u.y >= s[k + 5] and u.y <= s[k + 6]
                               and can_do(u, j) and (job_left[j] > 0 or not costs(u, j)) then
                                job = j
                                give_job(u, j)
                                sol_done[i] = 1
                                cur_x = u.x; cur_y = u.y - 14
                                break
                            end
                        end
                    end
                end
            end
        end
    end
end

function sim_tick()
    gt = gt + 1
    spawn_tick()
    roll_call()
    if demo_on == 1 then solution_tick() end
    for i = 1, MAXU do
        local u = U[i]
        if u.on == 1 and (over ~= 1 or u.st >= S_LOADED or u.st == S_FALL or u.team == 1) then unit_tick(u) end
    end
    if gt % 2 == 0 then meetings() end
    things_tick()
    flags_tick()
    fire_tick()
    fx_tick()
    if shake > 0 then shake = shake - 1 end
    if over == 0 then judge() else over_t = over_t + 1 end
end

function judge()
    local left = LV.n - n_out + n_field
    if taken > 0 then over = 1
    elseif stolen == 1 then over = 2; why = 1
    elseif left == 0 then over = 2; why = 3
    elseif gt >= LV.time * 60 then over = 2; why = 2 end
    if over == 1 then
        synth.play(tunes.win)
        n_in = LV.n - n_lost
        for i = 1, MAXU do                     -- everybody down tools
            local u = U[i]
            if u.on == 1 and u.team == 0 and u.st < S_LOADED and u.st ~= S_FALL then go(u, S_WALK) end
        end
    end
    if over == 2 then n_in = LV.n - n_lost; synth.play(tunes.lose) end
end

function stars_for(n)                          -- raiders still standing when the flag comes home
    if n >= LV.gold then return 3 end
    if n >= LV.quota then return 2 end
    return 1
end

-- the cursor --------------------------------------------------------------------------
function find_target()
    target = 0; tcata = 0
    local best = 700
    for i = 1, MAXU do
        local u = U[i]
        if any_job > 0 and u.on == 1 and u.team == 0 and u.st < S_LOADED then
            local dx, dy = u.x - cur_x, u.y - 14 - cur_y
            local q = dx * dx + dy * dy
            if q < best then
                if not can_do(u, job) then q = q + 400 end      -- rather one who can take the job
                if q < best then best = q; target = i end
            end
        end
    end
    if target == 0 then
        for i = 1, MAXO do
            local o = O[i]
            if o.k == K_CATA then
                local dx, dy = o.x - cur_x, o.y - 14 - cur_y
                if dx * dx + dy * dy < 1100 then tcata = i end
            end
        end
    end
end

function next_job(d)
    if any_job == 0 then return end
    for i = 1, NJOB do
        job = job + d
        if job > NJOB then job = 1 end
        if job < 1 then job = NJOB end
        if LV.jobs[job] > 0 then break end
    end
    job_show = 150
    synth.sfx(tunes.pick)
end

function next_raider()                         -- the next one to the right, then round again
    local best, first, bi, fi = 9999, 9999, 0, 0
    for i = 1, MAXU do
        local u = U[i]
        if u.on == 1 and u.team == 0 and u.st < S_LOADED then
            if u.x > cur_x + 6 and u.x < best then best = u.x; bi = i end
            if u.x < first then first = u.x; fi = i end
        end
    end
    if bi == 0 then bi = fi end
    if bi > 0 then cur_x = U[bi].x; cur_y = U[bi].y - 14; synth.sfx(tunes.pick) end
end

function play_input()
    local mx, my = 0, 0
    if btn(0) then mx = -1 end
    if btn(1) then mx = mx + 1 end
    if btn(2) then my = -1 end
    if btn(3) then my = my + 1 end
    if mx ~= 0 or my ~= 0 then
        if cur_v < 28 then cur_v = cur_v + 1 end
        local v = 2 + cur_v // 5
        cur_x = cur_x + mx * v
        cur_y = cur_y + my * v
        if cur_x < 4 then cur_x = 4 end
        if cur_x > 1019 then cur_x = 1019 end
        if cur_y < 8 then cur_y = 8 end
        if cur_y > 312 then cur_y = 312 end
    else
        cur_v = 0
    end
    if btnp(9) then next_job(-1) end
    if btnp(10) then next_job(1) end
    if btnp(6) then next_raider() end
    if btnp(8) then frozen = 1 - frozen; synth.sfx(tunes.pick) end
    find_target()
    if btnp(5) then
        if target > 0 then
            local u = U[target]
            if can_do(u, job) and (job_left[job] > 0 or not costs(u, job)) then
                give_job(u, job)
                fx_add(P_SPARK, 3, 4, u.x, u.y - 34, 0, -6)
            else
                synth.sfx(tunes.nope)
            end
        elseif tcata > 0 then
            local o = O[tcata]
            o.a = o.a % 3 + 1
            synth.sfx(tunes.creak)
        else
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

-- drawing ------------------------------------------------------------------------------
function draw_flag(x, y, g)
    prop(g + (play_t // 6) % 8, x, y)
end

function draw_world()
    local c = cam
    if shake > 0 then
        c = c + ((shake * 7) % 5 - 2) * shake // 8
        if c < 0 then c = 0 end
        if c > 384 then c = 384 end
    end
    ground_update_rows()
    local bgx, bgy = c // 2, LV.bg * 324
    backdrop(LV.bg, bgx, play_t)
    -- a castle flies its flag while it has it
    if LV.hf > 0 and FL[1].st == F_BASE then draw_flag(home_x - c + 1, LV.hf, P_FLAG1) end
    if LV.kf > 0 and FL[2].st == F_BASE and taken == 0 then draw_flag(keep_x - c + 1, LV.kf, P_FLAG2) end
    draw_ground(level, c, bgy, bgx)
    draw_things(c)
    -- the moat laps
    if LV.moat > 0 then
        ioports.gpu.texture = T_PROPS
        local w, x = LV.moatw, LV.moatx - c
        while w > 0 do
            local n = 16
            if w < 16 then n = w end
            if x < 640 and x > -128 then
                local g = (P_WAVE + (play_t // 8) % 4) * 6
                blit(T_PROPS, PROPS[g + 1], PROPS[g + 2], n * 8, 8, x, LV.moat - 4)
            end
            x = x + 128; w = w - 16
        end
    end
    if taken == 0 then draw_flags(c) else draw_won(c) end
    draw_tools(c)
    draw_team(1, c)
    draw_team(0, c)
    draw_badges(c)
    draw_fire(c)
    draw_flying(c)
    draw_lost_sight()
end

function draw_won(cam)                         -- their flag, going up beside ours
    local up = (gt - taken) // 2
    if up > 26 then up = 26 end
    ioports.gpu.texture = T_PROPS
    put_d(P_BANNER1 + 6 + (play_t // 6) % 6, back_x - cam + 22, back_y + 4 - up, -1)
    put_d(P_BANNER1 + (play_t // 6 + 3) % 6, back_x - cam - 22, back_y, 1)
end

function draw_hud()
    prop(P_PANEL, 0, 316)
    local x = 5
    for j = 1, NJOB do
        if LV.jobs[j] > 0 then
            local g, y = P_CARD, 321
            if j == job then g = P_CARD + 1; y = 318 end
            if job_left[j] == 0 then g = P_CARD + 2 end
            prop(g, x, y)
            if job_left[j] == 0 then alpha(110) end
            put(P_ICON + j - 1, x + 15, y + 34)
            number(P_FONTSI, x + 29, y + 5, job_left[j])
            opaque()
            if j == job and job_left[j] == 0 then rectfill(x + 4, y + 32, x + 38, y + 33, rgba(220, 70, 20)) end
            x = x + 45
        end
    end
    if job_show > 0 and any_job > 0 then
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
    number(P_FONTSP, 612, 338, LV.n - n_out + n_field)
    ioports.gpu.texture = T_WHITE
    spr(A_IDLE, 600, 356, 0.72, 0.72)
    local s = LV.time - gt // 60
    if s < 0 then s = 0 end
    if s < 30 and (play_t // 15) % 2 == 0 then ioports.gpu.multiply = rgba(255, 150, 60) end
    x = number(P_FONTSP, 590, 319, s // 60)
    x = text(P_FONTSP, x, 319, ":")
    if s % 60 < 10 then x = number(P_FONTSP, x, 319, 0) end
    number(P_FONTSP, x, 319, s % 60)
    opaque()
    draw_tug(382, 338)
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
    while i < x + w - 5 do rectfill(i, y + 7, i + 2, y + 9, rgba(96, 84, 62)); i = i + 9 end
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
    if target > 0 then
        local u = U[target]
        prop(P_CURSOR + 1, u.x - cam, u.dy - 14)
        if can_do(u, job) then
            if at_ease(u, job) then tag(P_FONTSI, u.x - cam, u.dy - 56, TX[X_EASE])
            else tag(P_FONTSI, u.x - cam, u.dy - 56, TX[X_JOB + job - 1]) end
        end
        return
    end
    prop(P_CURSOR, cur_x - cam, cur_y)
end
