-- screens.lua: everything that is not the level itself

SCR_TITLE, SCR_LEVELS, SCR_HOW, SCR_INTRO, SCR_PLAY, SCR_PAUSE, SCR_RESULT = 1, 2, 3, 4, 5, 6, 7

function screen_go(s)
    scr = s
    st_t = 0
    sel = 1
    if s == SCR_TITLE then synth.play(tunes.title) end
end

function song_for(n)
    local s = LEVELS[n].song
    if s == 1 then synth.play(tunes.march)
    elseif s == 2 then synth.play(tunes.sneak)
    elseif s == 3 then synth.play(tunes.castle)
    elseif s == 4 then synth.play(tunes.battle)
    elseif s == 5 then synth.play(tunes.fair)
    elseif s == 6 then synth.play(tunes.mine)
    elseif s == 7 then synth.play(tunes.siege)
    elseif s == 8 then synth.play(tunes.fronts)
    else synth.play(tunes.finale) end
end

function begin_level(n, demo)
    level_start(n, demo)
    song_for(n)
    screen_go(SCR_INTRO)
end

function menu_move(n)
    if btnp(2) then sel = sel - 1; synth.sfx(tunes.pick) end
    if btnp(3) then sel = sel + 1; synth.sfx(tunes.pick) end
    if sel < 1 then sel = n end
    if sel > n then sel = 1 end
    return btnp(5)
end

function menu_item(i, x, y, s)
    if i == sel then
        ioports.gpu.texture = T_BLACK
        put(A_WBALL + (st_t // 4) % 12, x - text_w(P_FONTBI, s) // 2 - 26, y + 24)
        text_c(P_FONTBI, x, y, s)
    else
        alpha(130)
        text_c(P_FONTBI, x, y, s)
        opaque()
    end
end

function screen_frame()
    st_t = st_t + 1
    if scr == SCR_PLAY then play_frame()
    elseif scr == SCR_TITLE then title_frame()
    elseif scr == SCR_LEVELS then levels_frame()
    elseif scr == SCR_HOW then how_frame()
    elseif scr == SCR_INTRO then intro_frame()
    elseif scr == SCR_PAUSE then pause_frame()
    else result_frame() end
end

-- title: a raid goes one way, and comes back the other, faster -------------------------
function title_frame()
    local off = (st_t // 3) % 384
    if off > 192 then off = 384 - off end
    backdrop(0, off, st_t)
    blit(T_LEV1, 0, 239, 260, 81, 0, 279)
    blit(T_LEV1, 0, 239, 260, 81, 260, 279)
    blit(T_LEV1, 0, 239, 120, 81, 520, 279)
    local p = st_t % 1100
    if p < 550 then
        ioports.gpu.texture = T_WHITE
        for i = 0, 3 do put(A_FLEE + (st_t // 3 + i * 3) % N_FLEE, p * 2 - 180 - i * 34 + 160, 280) end
        ioports.gpu.texture = T_BLACK
        for i = 0, 7 do
            local g = A_WALK
            if i % 3 == 0 then g = A_WTORCH elseif i % 3 == 1 then g = A_WBALL end
            put(g + (st_t // 3 + i * 5) % 12, p * 2 - 180 - i * 30, 280)
        end
    else
        p = p - 550
        ioports.gpu.texture = T_BLACK
        for i = 0, 5 do put_d(A_FLEE + (st_t // 3 + i * 3) % N_FLEE, 640 - p * 2 + i * 32, 280, -1) end
        ioports.gpu.texture = T_WHITE
        for i = 0, 9 do put_d(A_WBALL + (st_t // 3 + i * 5) % 12, 880 - p * 2 + i * 28, 280, -1) end
    end
    local y = 66
    if st_t < 40 then y = 66 - (40 - st_t) * (40 - st_t) // 8 end
    if st_t >= 40 and st_t < 52 then y = 66 + ((52 - st_t) % 4) - 2 end
    if st_t == 40 then synth.sfx(tunes.thud) end
    prop(P_LOGO, 362, y)
    text_c(P_FONTSI, 320, 116, TX[X_TAGLINE])
    menu_item(1, 326, 142, TX[X_RAID])
    menu_item(2, 326, 172, TX[X_HOW])
    menu_item(3, 326, 202, TX[X_LANG])
    text_c(P_FONTSP, 320, 336, TX[X_TITLE_KEYS])
    local turn = 0
    if sel == 3 then
        if btnp(0) then turn = 2 elseif btnp(1) then turn = 1 end
    end
    local chosen = menu_move(3)
    if chosen and sel == 3 then turn = 1 end
    if turn > 0 then
        set_language((lang + turn) % 3)
        save_language()
        synth.sfx(tunes.assign)
    elseif chosen then
        synth.sfx(tunes.assign)
        if sel == 1 then
            screen_go(SCR_LEVELS)
            sel = 1
            while sel < NLEV and STARS[sel] > 0 do sel = sel + 1 end
        else screen_go(SCR_HOW) end
    end
end

function unlocked(n)                           -- two past the last one won
    if n < 4 then return true end
    local best = 0
    for i = 1, NLEV do if STARS[i] > 0 then best = i end end
    return n <= best + 2
end

function thumb(tex, sx, sy, w, h, x, y)        -- a picture shrunk to 67 x 32
    ioports.gpu.texture = tex
    ioports.gpu.region = DYN
    ioports.gpu.minX = sx
    ioports.gpu.minY = sy
    ioports.gpu.maxX = sx + w - 1
    ioports.gpu.maxY = sy + h - 1
    ioports.gpu.x = x
    ioports.gpu.y = y
    ioports.gpu.scaleX = 67.0 / float(w)
    ioports.gpu.scaleY = 32.0 / float(h)
    ioports.gpu.draw("zoom")
end

function levels_frame()
    backdrop(2, 90, st_t)
    rectfill(0, 321, 639, 359, rgba(60, 56, 51))
    text_c(P_FONTBI, 320, 8, TX[X_WHERE])
    for i = 1, NLEV do
        local c, r = (i - 1) % 8, (i - 1) // 8
        local x, y = 10 + c * 78, 44 + r * 69
        if i == sel then rectfill(x - 3, y - 3, x + 76, y + 63, rgba(220, 70, 20)) end
        rectfill(x, y, x + 72, y + 59, rgba(18, 17, 15))
        rectfill(x + 2, y + 2, x + 70, y + 57, rgba(246, 241, 230))
        local lv = LEVELS[i]
        thumb(T_BACKS, 0, lv.bg * 324, 832, 296, x + 3, y + 3)
        thumb(T_LEV1 + (i - 1) // 3, 0, ((i - 1) % 3) * 324 + 24, 1024, 296, x + 3, y + 3)
        if unlocked(i) then
            number(P_FONTSI, x + 5, y + 39, i)
            for s = 1, 3 do
                local g = P_SSTAR + 1
                if s <= STARS[i] then g = P_SSTAR end
                prop(g, x + 19 + s * 13, y + 47)
            end
        else
            rectfill(x + 3, y + 3, x + 69, y + 57, rgba(60, 56, 51, 170))
            number(P_FONTSP, x + 5, y + 39, i)
        end
    end
    if unlocked(sel) then text_c(P_FONTSP, 320, 322, TX[X_LEVEL + sel * 3 - 3]) else text_c(P_FONTSP, 320, 322, TX[X_NOT_YET]) end
    text_c(P_FONTSP, 320, 341, TX[X_LIST_KEYS])
    if btnp(0) and sel > 1 then sel = sel - 1; synth.sfx(tunes.pick) end
    if btnp(1) and sel < NLEV then sel = sel + 1; synth.sfx(tunes.pick) end
    if btnp(2) and sel > 8 then sel = sel - 8; synth.sfx(tunes.pick) end
    if btnp(3) and sel <= NLEV - 8 then sel = sel + 8; synth.sfx(tunes.pick) end
    if btnp(6) then screen_go(SCR_TITLE)
    elseif btnp(5) then
        if unlocked(sel) then begin_level(sel, 0) else synth.sfx(tunes.nope) end
    end
end

function how_frame()                           -- sel is the page: 1 the rules, 2 the jobs
    backdrop(1, 60, st_t)
    rectfill(0, 320, 639, 359, rgba(60, 56, 51))
    sheet(14, 6, 610, 310)
    if sel == 1 then
        text_c(P_FONTBI, 320, 18, TX[X_HOW])
        for i = 0, 4 do text(P_FONTSI, 30, 54 + i * 19, TX[X_RULES + i]) end
        for i = 5, 10 do text(P_FONTSI, 30, 60 + i * 21, TX[X_RULES + i]) end
        ioports.gpu.texture = T_BLACK
        put(A_WSACK + (st_t // 4) % 12, 510, 210)
        put(A_SWING + (st_t // 2) % N_SWING, 546, 210)
        put(A_SIT + (st_t // 9) % N_SIT, 582, 210)
        put(A_GUARD + (st_t // 6) % N_GUARD, 510, 262)
        put_d(A_TIED + (st_t // 8) % N_TIED, 564, 262, -1)
        text_c(P_FONTSP, 320, 334, TX[X_MORE])
    else
        for j = 1, NJOB do
            local y = j * 27 - 9
            prop(P_ICON + j - 1, 46, y + (j == J_LADDER and 22 or 19))
            text(P_FONTSI, 68, y, TX[X_JOB + j - 1])
            text(P_FONTSI, 170, y, TX[X_HELP + j - 1])
        end
        text_c(P_FONTSP, 320, 334, TX[X_BACK])
    end
    local go = btnp(5)                         -- btnp says yes once a press: ask once
    if btnp(6) or (go and sel == 2) then synth.sfx(tunes.pick); screen_go(SCR_TITLE)
    elseif go then synth.sfx(tunes.pick); sel = 2 end
end

function intro_frame()                         -- look from their keep back to ours
    play_t = play_t + 1
    local goal = home_x - 320
    if goal < 0 then goal = 0 end
    if goal > 384 then goal = 384 end
    if st_t > 40 then
        local e = goal - cam
        if e > 4 then e = 4 elseif e < -4 then e = -4 end
        cam = cam + e
    end
    draw_world()
    sheet(90, 74, 460, 124)
    text_c(P_FONTBI, 320, 84, TX[X_LEVEL + level * 3 - 3])
    text_c(P_FONTSI, 320, 118, TX[X_LEVEL + level * 3 - 2])
    text_c(P_FONTSI, 320, 136, TX[X_LEVEL + level * 3 - 1])
    local x = 320 - (number_w(P_FONTSI, LV.n) + text_w(P_FONTSI, TX[X_BRING])) // 2
    x = number(P_FONTSI, x, 164, LV.n)
    text(P_FONTSI, x, 164, TX[X_BRING])
    if (back_x ~= home_x or back_y ~= home_y) and LV.rn == 0 then text_c(P_FONTSI, 320, 180, TX[X_OTHER_DOOR])
    elseif LV.rn > 0 then text_c(P_FONTSI, 320, 180, TX[X_COMING]) end
    draw_hud()
    tag(P_FONTSI, 320, 210 + (st_t // 20) % 2, TX[X_BEGIN])
    if btnp(5) or btnp(4) or (demo_on == 1 and st_t > 150) then
        cam = goal
        play_t = 2
        job_show = 150
        screen_go(SCR_PLAY)
    end
end

step_at = 0

function play_frame()
    play_t = play_t + 1
    if demo_on == 0 then play_input() end
    local steps = 1
    if btn(7) then steps = 3 end
    if frozen == 1 then steps = 0 end
    for i = 1, steps do                        -- hurrying: as many ticks as fit into the frame
        local t = system.cycles()
        if i > 1 and t + (t - step_at) * 3 // 2 + draw_cost > FULL * 86 // 100 then break end
        step_at = t
        sim_tick()
    end
    if demo_on == 0 then aim_tick() end
    local drawn = system.cycles()
    if demo_on == 1 then
        -- watch whoever was sent out last, or the flag
        local best = cur_x
        if watch > 0 and U[watch].on == 1 then best = U[watch].x end
        if FL[2].st == F_CARRIED then best = FL[2].x end
        if cur_x < best - 4 then cur_x = cur_x + 5 end
        if cur_x > best + 4 then cur_x = cur_x - 5 end
    end
    follow_cursor()
    draw_world()
    if demo_on == 0 and over == 0 then draw_cursor() end
    draw_hud()
    drawn = system.cycles() - drawn
    if drawn > 0 then draw_cost = drawn end
    if demo_on == 1 and (play_t // 30) % 2 == 0 then tag(P_FONTBI, 320, 8, TX[X_THIS_IS]) end
    if frozen == 1 then
        rectfill(0, 0, 639, 3, rgba(220, 70, 20)); rectfill(0, 312, 639, 315, rgba(220, 70, 20))
        tag(P_FONTBI, 320, 8, TX[X_FROZEN])
    elseif steps == 3 then tag(P_FONTBI, 320, 8, "> > >") end
    if btnp(4) and over == 0 then synth.sfx(tunes.pick); screen_go(SCR_PAUSE) end
    if over > 0 and over_t > 150 then
        if over == 1 and demo_on == 0 then save_stars(level, stars_for(n_in)) end
        screen_go(SCR_RESULT)
    end
end

function pause_frame()
    draw_world()
    draw_hud()
    rectfill(0, 0, 639, 315, rgba(30, 28, 25, 110))
    sheet(180, 60, 280, 190)
    text_c(P_FONTSI, 320, 72, TX[X_LEVEL + level * 3 - 3])
    menu_item(1, 326, 96, TX[X_GO_ON])
    menu_item(2, 326, 128, TX[X_OVER])
    menu_item(3, 326, 160, TX[X_SHOW_ME])
    menu_item(4, 326, 192, TX[X_RETREAT])
    if btnp(4) or btnp(6) then scr = SCR_PLAY; return end
    if menu_move(4) then
        synth.sfx(tunes.assign)
        if sel == 1 then scr = SCR_PLAY
        elseif sel == 2 then
            begin_level(level, 0)
        elseif sel == 3 then begin_level(level, 1)
        else back_to_levels() end
    end
end

function back_to_levels()
    screen_go(SCR_LEVELS)
    sel = level
    synth.play(tunes.title)
end

function result_frame()
    play_t = play_t + 1
    draw_world()
    rectfill(0, 0, 639, 359, rgba(30, 28, 25, 90))
    local y = 56
    if st_t < 16 then y = 56 - (16 - st_t) * 20 end
    sheet(120, y, 400, 226)
    if over == 1 then
        text_c(P_FONTBI, 320, y + 14, TX[X_WON])
        local s = stars_for(n_in)
        for i = 1, 3 do
            local g, z = P_BSTAR + 1, float(1)
            if i <= s and st_t > 14 + i * 16 then
                g = P_BSTAR
                if st_t < 22 + i * 16 then z = 1.0 + float(22 + i * 16 - st_t) * 0.2 end
                if st_t == 15 + i * 16 then synth.sfx(tunes.inkeep) end
            end
            ioports.gpu.texture = T_PROPS
            spr(g, 212 + i * 54, y + 80, z, z)
        end
        text_c(P_FONTSI, 320, y + 116, TX[X_WIN_LINE + s - 1])
    else
        text_c(P_FONTBI, 320, y + 14, TX[X_LOST])
        ioports.gpu.texture = T_BLACK
        for i = 0, 5 do put_d(A_TIED + (play_t // 8 + i * 3) % N_TIED, 248 + i * 29, y + 98, 1 - i % 2 * 2) end
        text_c(P_FONTSI, 320, y + 116, TX[X_LOSE_LINE + why - 1])
    end
    local x = 320 - (number_w(P_FONTSI, n_in) + number_w(P_FONTSI, LV.n) + text_w(P_FONTSI, TX[X_OF]) + text_w(P_FONTSI, TX[X_STANDING])) // 2
    x = number(P_FONTSI, x, y + 138, n_in)
    x = text(P_FONTSI, x, y + 138, TX[X_OF])
    x = number(P_FONTSI, x, y + 138, LV.n)
    text(P_FONTSI, x, y + 138, TX[X_STANDING])
    if over == 1 and level < NLEV then menu_item(1, 326, y + 158, TX[X_NEXT]) else menu_item(1, 326, y + 158, TX[X_AGAIN]) end
    menu_item(2, 326, y + 188, TX[X_MAP])
    if st_t > 30 and menu_move(2) then
        synth.sfx(tunes.assign)
        if sel == 2 then back_to_levels()
        elseif over == 1 and level < NLEV and demo_on == 0 then begin_level(level + 1, 0)
        else begin_level(level, 0) end
    end
end

-- `make check`: play a level's solution as fast as the console can, then stop ---------------
function test_run()
    R_IN, R_LOST, R_RIVALS, R_OVER, R_TICKS, R_WHY = 0, 0, 0, 0, 0, 0
    level_start(TEST_LEVEL, 1 - TEST_PLAIN)
    while over == 0 do
        sim_tick()
        if TEST_TRACE == 1 and gt % 12 == 0 then trace() end
        if gt % 4 == 0 then system.wait() end
    end
    R_IN = n_in; R_LOST = n_lost; R_RIVALS = grabbed; R_OVER = over; R_TICKS = gt; R_WHY = why
    test_end()
end

function trace()                               -- for tools/trace.py: where everybody is
    if trace_n == nil then trace_n = 0 end
    for i = 1, MAXU do
        local u = U[i]
        if u.on == 1 then
            local y = u.y
            if y < 0 then y = 0 end
            memcard.save(gt, trace_n)
            memcard.save(u.st * 1000 + u.team * 100000 + u.n * 1000000 + carries(u) * 100 + u.job, trace_n + 1)
            memcard.save(u.x * 1000 + y, trace_n + 2)
            trace_n = trace_n + 3
        end
    end
end

function test_end()
    while true do system.halt() end
end
