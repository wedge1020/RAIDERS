-- play.lua: one level, from the first horn to the last raider

JOB_NAME = { "CLIMB", "BROLLY", "SHIELD", "BUILD", "BASH", "DIG", "TORCH", "PITCHFORK" }
JOB_HELP = { "A ROPE FOR EVERY WALL, FOR GOOD.", "FALLS GENTLY, WITH DIGNITY.", "STANDS FIRM. STOPS ARROWS AND FRIENDS. AGAIN: AT EASE.",
             "TEN STEPS UP AND FORWARD, RIGHT NOW.", "TUNNELS AT THE NEXT EARTH WALL.", "STRAIGHT DOWN, RIGHT NOW.",
             "BURNS ANY WOOD HE MEETS. ALSO UNDERFOOT.", "WINS THREE ARGUMENTS. ARCHERS COUNT." }

job_left = { 0, 0, 0, 0, 0, 0, 0, 0 }
sol_done = {}

function level_start(n, demo)
    level = n
    LV = LEVELS[n]
    demo_on = demo
    ground_load(n)
    units_clear()
    home_x, home_y, home_d = LV.hx, LV.hy, LV.hd
    keep_x, keep_y, keep_d = LV.kx, LV.ky, LV.kd
    n_out, n_field, n_lost, n_in = 0, 0, 0, 0
    r_out, n_rivals, r_in = 0, 0, 0
    things_load(LV)
    for j = 1, 8 do job_left[j] = LV.jobs[j] end
    job = 1
    while job < 8 and job_left[job] == 0 do job = job + 1 end
    any_job = job_left[job]            -- 0: a level of catapults alone
    for i = 1, #LV.sol // 7 do sol_done[i] = 0 end
    gt = 0                             -- game ticks
    play_t = 0                         -- frames shown
    taken = 0                          -- the keep is ours (tick it happened)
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
    keep_pop = 0
end

function clamp_cam()
    if cam < 0 then cam = 0 end
    if cam > 384 then cam = 384 end
end

function raid_in(u)
    u.on = 0
    n_field = n_field - 1
    n_in = n_in + 1
    keep_pop = 20
    synth.sfx(tunes.inkeep)
    fx_add(P_PUFF, 6, 4, keep_x, keep_y - 10, 0, -4)
    if n_in == LV.quota then
        taken = gt
        synth.sfx(tunes.horn)
        for i = 1, MAXU do                     -- shields may come home now
            local s = U[i]
            if s.on == 1 and s.team == 0 and s.st == S_SHIELD then go(s, S_WALK) end
        end
    end
end

function rival_in(u)
    u.on = 0
    n_rivals = n_rivals - 1
    r_in = r_in + 1
    synth.sfx(tunes.alarm)
    shout(W_BONK, home_x, home_y - 44)
end

function spawn_tick()
    if n_out < LV.n and gt >= 60 + n_out * LV.every then
        n_out = n_out + 1
        n_field = n_field + 1
        unit_new(0, home_x, home_y, home_d, n_out)
        if n_out == 1 then synth.sfx(tunes.horn) end
    end
    if taken == 0 and r_out < LV.rn and gt >= LV.rfirst + r_out * LV.revery then
        r_out = r_out + 1
        n_rivals = n_rivals + 1
        unit_new(1, keep_x, keep_y, keep_d, r_out)
    end
end

function solution_tick()               -- the level's own solution, played by the rules
    local s = LV.sol
    for i = 1, #s // 7 do
        if sol_done[i] == 0 then
            local k = i * 7 - 6
            local j = s[k]
            if gt >= s[k + 4] then
                if j == 9 then
                    local o = O[s[k + 1]]
                    -- things are numbered; a catapult is found by its place in the list
                    o.a = s[k + 2]
                    sol_done[i] = 1
                else
                    local who, x, d = s[k + 1], s[k + 2], s[k + 3]
                    for q = 1, MAXU do
                        local u = U[q]
                        if u.on == 1 and u.team == 0 and (who == 0 or u.n == who) then
                            if (d == 0 or (u.d == d and (u.x - x) * d >= 0)) and u.y >= s[k + 5] and u.y <= s[k + 6]
                               and can_do(u, j) and (job_left[j] > 0 or u.st == S_SHIELD) then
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
    if demo_on == 1 then solution_tick() end
    for i = 1, MAXU do
        local u = U[i]
        if u.on == 1 then unit_tick(u) end
    end
    if gt % 2 == 0 then meetings() end
    things_tick()
    fire_tick()
    fx_tick()
    if shake > 0 then shake = shake - 1 end
    if keep_pop > 0 then keep_pop = keep_pop - 1 end
    if over == 0 then judge() else over_t = over_t + 1 end
end

function judge()
    local left = LV.n - n_out + n_field
    if r_in >= LV.rlimit and LV.rn > 0 and taken == 0 then over = 2; why = 1
    elseif left == 0 then
        if taken > 0 then over = 1 else over = 2; why = 3 end
    elseif taken == 0 and n_in + left < LV.quota then over = 2; why = 3
    elseif gt >= LV.time * 60 then
        if taken > 0 then over = 1 else over = 2; why = 2 end
    end
    if over == 1 then synth.play(tunes.win) end
    if over == 2 then synth.play(tunes.lose) end
end

function stars_for(n)
    if n >= LV.gold then return 3 end
    if n * 2 >= LV.quota + LV.gold then return 2 end
    if n >= LV.quota then return 1 end
    return 0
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
    for i = 1, 8 do
        job = job + d
        if job > 8 then job = 1 end
        if job < 1 then job = 8 end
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
            if can_do(u, job) and (job_left[job] > 0 or (u.st == S_SHIELD and job == J_SHIELD)) then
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
    blit(T_BACKS, bgx, bgy, 640, 320, 0, 0)
    -- flags stand behind the towers
    if LV.hf > 0 then draw_flag(home_x - c + 1, LV.hf, P_FLAG1) end
    if LV.kf > 0 then
        if taken == 0 then draw_flag(keep_x - c + 1, LV.kf, P_FLAG2)
        else
            local up = 40 - (gt - taken)
            if up < 0 then up = 0 end
            draw_flag(keep_x - c + 1, LV.kf + up, P_FLAG1)
        end
    end
    draw_ground(level, c, bgy, bgx)
    if keep_pop > 0 then prop(P_SPARK + keep_pop % 3, keep_x - c, keep_y - 44) end
    if taken > 0 then crowd(c) end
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
    draw_team(1, c)
    draw_team(0, c)
    draw_badges(c)
    draw_fire(c)
    draw_flying(c)
end

function crowd(c)                              -- those inside dance on their roof
    if LV.kf == 0 then return end
    ioports.gpu.texture = T_BLACK
    local n = n_in
    if n > 7 then n = 7 end
    for i = 0, n - 1 do
        local dx = (i % 7) * 13 - 39
        local y = keep_y - 84
        if dx < -30 or dx > 30 then y = keep_y - 110 elseif dx > -14 and dx < 14 then y = keep_y - 132 end
        put(A_CHEER + (play_t // 4 + i * 3) % N_CHEER, keep_x - c + dx, y)
    end
end

function draw_hud()
    prop(P_PANEL, 0, 316)
    local x = 5
    for j = 1, 8 do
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
        local w = text_w(P_FONTSI, JOB_HELP[job]) + 20
        if job_show < 12 then alpha(job_show * 20) end
        rectfill(5, 294, w + 5, 312, rgba(246, 241, 230, 225))
        text(P_FONTSI, 14, 296, JOB_HELP[job])
        opaque()
    end
    -- the numbers
    x = text(P_FONTSP, 382, 319, "IN ")
    x = number(P_FONTSP, x, 319, n_in)
    x = text(P_FONTSP, x, 319, "/")
    number(P_FONTSP, x, 319, LV.quota)
    x = text(P_FONTSP, 456, 319, "LEFT ")
    number(P_FONTSP, x, 319, LV.n - n_out + n_field)
    local s = LV.time - gt // 60
    if s < 0 then s = 0 end
    if s < 30 and (play_t // 15) % 2 == 0 then ioports.gpu.multiply = rgba(255, 150, 60) end
    x = number(P_FONTSP, 574, 319, s // 60)
    x = text(P_FONTSP, x, 319, ":")
    if s % 60 < 10 then x = number(P_FONTSP, x, 319, 0) end
    number(P_FONTSP, x, 319, s % 60)
    opaque()
    draw_tug(382, 338)
end

-- the tug of war: our raiders pull the knot right, theirs pull it left
function draw_tug(x, y)
    local w = 248
    rectfill(x - 2, y - 1, x + w + 2, y + 17, rgba(12, 11, 10))
    local k = n_in * 100 // LV.quota
    if k > 100 then k = 100 end
    if LV.rn > 0 then k = k - r_in * 100 // LV.rlimit end
    if k < -100 then k = -100 end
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
        text_c(P_FONTSI, o.x - cam, o.y - 62, "RANGE")
        for i = 1, 3 do
            if i <= o.a then rectfill(o.x - cam - 23 + i * 11, o.y - 46, o.x - cam - 15 + i * 11, o.y - 43, rgba(230, 86, 24)) end
        end
        return
    end
    if target > 0 then
        local u = U[target]
        prop(P_CURSOR + 1, u.x - cam, u.dy - 14)
        if can_do(u, job) then
            if u.st == S_SHIELD and job == J_SHIELD then text_c(P_FONTSI, u.x - cam, u.dy - 52, "AT EASE")
            else text_c(P_FONTSI, u.x - cam, u.dy - 52, JOB_NAME[job]) end
        end
        return
    end
    prop(P_CURSOR, cur_x - cam, cur_y)
end
