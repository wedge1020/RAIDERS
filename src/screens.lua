-- screens.lua: everything that is not the level itself

SCR_TITLE, SCR_LEVELS, SCR_HOW, SCR_INTRO, SCR_PLAY, SCR_PAUSE, SCR_RESULT = 1, 2, 3, 4, 5, 6, 7
WIN_LINE = { "THEY WILL WANT THAT CASTLE BACK.", "NOBODY READ THE LEASE. WE LIVE HERE NOW.", "THE SNACKS WERE IN THE EAST TOWER." }
LOSE_LINE = { "THEY ARE IN YOUR KITCHEN.", "EVERYBODY WENT HOME FOR TEA.", "TOO FEW RAIDERS LEFT TO CARRY THE LOOT." }

function screen_go(s)
    scr = s
    st_t = 0
    sel = 1
    if s == SCR_TITLE then synth.play(tunes.title) end
end

function song_for(n)
    if LEVELS[n].song == 1 then synth.play(tunes.march)
    elseif LEVELS[n].song == 2 then synth.play(tunes.sneak)
    elseif LEVELS[n].song == 3 then synth.play(tunes.castle)
    else synth.play(tunes.battle) end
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
        put(A_WFORK + (st_t // 4) % 12, x - text_w(P_FONTBI, s) // 2 - 26, y + 24)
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

function backdrop(k, off)
    blit(T_BACKS, off, k * 324, 640, 320, 0, 0)
end

-- title: a raid goes one way, and comes back the other, faster -------------------------
function title_frame()
    local off = (st_t // 3) % 384
    if off > 192 then off = 384 - off end
    backdrop(0, off)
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
            if i % 3 == 0 then g = A_WTORCH elseif i % 3 == 1 then g = A_WFORK end
            put(g + (st_t // 3 + i * 5) % 12, p * 2 - 180 - i * 30, 280)
        end
    else
        p = p - 550
        ioports.gpu.texture = T_BLACK
        for i = 0, 5 do put_d(A_FLEE + (st_t // 3 + i * 3) % N_FLEE, 640 - p * 2 + i * 32, 280, -1) end
        ioports.gpu.texture = T_WHITE
        for i = 0, 9 do put_d(A_WFORK + (st_t // 3 + i * 5) % 12, 880 - p * 2 + i * 28, 280, -1) end
    end
    local y = 66
    if st_t < 40 then y = 66 - (40 - st_t) * (40 - st_t) // 8 end
    if st_t >= 40 and st_t < 52 then y = 66 + ((52 - st_t) % 4) - 2 end
    if st_t == 40 then synth.sfx(tunes.thud) end
    prop(P_LOGO, 362, y)
    text_c(P_FONTSI, 320, 116, "A PUZZLE OF TORCHES, PITCHFORKS AND POOR PLANNING")
    menu_item(1, 320, 150, "RAID")
    menu_item(2, 320, 182, "HOW TO RAID")
    text_c(P_FONTSP, 320, 336, "UP, DOWN: CHOOSE     A: GO")
    if menu_move(2) then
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

function thumb(tex, sx, sy, w, h, x, y)        -- a picture shrunk to 106 x 38
    ioports.gpu.texture = tex
    ioports.gpu.region = DYN
    ioports.gpu.minX = sx
    ioports.gpu.minY = sy
    ioports.gpu.maxX = sx + w - 1
    ioports.gpu.maxY = sy + h - 1
    ioports.gpu.x = x
    ioports.gpu.y = y
    ioports.gpu.scaleX = 106.0 / float(w)
    ioports.gpu.scaleY = 38.0 / float(h)
    ioports.gpu.draw("zoom")
end

function levels_frame()
    backdrop(2, 90)
    rectfill(0, 320, 639, 359, rgba(60, 56, 51))
    text_c(P_FONTBI, 320, 8, "WHERE TO TODAY?")
    for i = 1, NLEV do
        local c, r = (i - 1) % 5, (i - 1) // 5
        local x, y = 13 + c * 124, 46 + r * 90
        if i == sel then rectfill(x - 4, y - 4, x + 122, y + 84, rgba(220, 70, 20)) end
        sheet(x, y, 114, 76)
        -- the level itself, small
        local lv = LEVELS[i]
        thumb(T_BACKS, 0, lv.bg * 324, 832, 296, x + 4, y + 4)
        thumb(T_LEV1 + (i - 1) // 3, 0, ((i - 1) % 3) * 324 + 24, 1024, 296, x + 4, y + 4)
        if unlocked(i) then
            for s = 1, 3 do
                local g = P_STAR + 1
                if s <= STARS[i] then g = P_STAR end
                prop(g, x + 38 + s * 21, y + 59)
            end
            number(P_FONTBI, x + 8, y + 46, i)
        else
            rectfill(x + 4, y + 4, x + 109, y + 41, rgba(60, 56, 51, 170))
            text(P_FONTSI, x + 10, y + 53, "NOT YET")
        end
    end
    text_c(P_FONTSP, 320, 322, LEVELS[sel].name)
    text_c(P_FONTSP, 320, 341, "A: RAID     B: BACK")
    if btnp(0) and sel > 1 then sel = sel - 1; synth.sfx(tunes.pick) end
    if btnp(1) and sel < NLEV then sel = sel + 1; synth.sfx(tunes.pick) end
    if btnp(2) and sel > 5 then sel = sel - 5; synth.sfx(tunes.pick) end
    if btnp(3) and sel < NLEV - 4 then sel = sel + 5; synth.sfx(tunes.pick) end
    if btnp(6) then screen_go(SCR_TITLE)
    elseif btnp(5) then
        if unlocked(sel) then begin_level(sel, 0) else synth.sfx(tunes.nope) end
    end
end

function how_frame()
    backdrop(1, 60)
    rectfill(0, 320, 639, 359, rgba(60, 56, 51))
    sheet(14, 8, 610, 306)
    text(P_FONTSI, 30, 18, "RAIDERS WALK UNTIL SOMETHING STOPS THEM. HAND OUT JOBS SO THAT")
    text(P_FONTSI, 30, 34, "ENOUGH OF THEM REACH THE WHITE KEEP. KEEP RIVALS OUT OF YOURS.")
    for j = 1, 8 do
        local y = 33 + j * 25
        prop(P_ICON + j - 1, 46, y + 18)
        text(P_FONTSI, 66, y, JOB_NAME[j])
        text(P_FONTSI, 178, y, JOB_HELP[j])
    end
    text(P_FONTSI, 30, 262, "A: GIVE JOB, OR SET A CATAPULT   B: JUMP TO NEXT RAIDER")
    text(P_FONTSI, 30, 278, "L, R: CHOOSE JOB   X (HOLD): HURRY   Y: FREEZE, AND STILL GIVE JOBS")
    text(P_FONTSI, 30, 294, "START: PAUSE MENU, WITH A SOLUTION IF YOU ARE STUCK")
    text_c(P_FONTSP, 320, 334, "A: BACK")
    if btnp(5) or btnp(6) then synth.sfx(tunes.pick); screen_go(SCR_TITLE) end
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
    text_c(P_FONTBI, 320, 84, LV.name)
    text_c(P_FONTSI, 320, 118, LV.hint1)
    text_c(P_FONTSI, 320, 136, LV.hint2)
    local x = 178
    x = number(P_FONTSI, x, 164, LV.n)
    x = text(P_FONTSI, x, 164, " RAIDERS, ")
    x = number(P_FONTSI, x, 164, LV.quota)
    x = text(P_FONTSI, x, 164, " TO TAKE THE KEEP")
    if LV.rn > 0 then
        x = text(P_FONTSI, 178, 180, "LOSE IF ")
        x = number(P_FONTSI, x, 180, LV.rlimit)
        text(P_FONTSI, x, 180, " RIVALS GET INTO YOURS")
    end
    draw_hud()
    if (st_t // 30) % 2 == 0 then text_c(P_FONTSI, 320, 206, "A: BEGIN") end
    if btnp(5) or btnp(4) or (demo_on == 1 and st_t > 150) then
        cam = goal
        play_t = 2
        job_show = 150
        screen_go(SCR_PLAY)
    end
end

function play_frame()
    play_t = play_t + 1
    if demo_on == 0 then play_input() end
    local steps = 1
    if btn(7) then steps = 3 end
    if frozen == 1 then steps = 0 end
    for i = 1, steps do sim_tick() end
    if demo_on == 1 then
        -- watch the raider in front
        local best = home_x
        for i = 1, MAXU do
            local u = U[i]
            if u.on == 1 and u.team == 0 and u.st < S_LOST and (u.x - best) * home_d > 0 then best = u.x end
        end
        if cur_x < best then cur_x = cur_x + 3 end
        if cur_x > best + 4 then cur_x = cur_x - 3 end
    end
    follow_cursor()
    draw_world()
    if demo_on == 0 and over == 0 then draw_cursor() end
    draw_hud()
    if demo_on == 1 and (play_t // 30) % 2 == 0 then text_c(P_FONTBI, 320, 8, "THIS IS HOW") end
    if frozen == 1 then
        rectfill(0, 0, 639, 3, rgba(220, 70, 20)); rectfill(0, 312, 639, 315, rgba(220, 70, 20))
        text_c(P_FONTBI, 320, 8, "FROZEN")
    elseif steps == 3 then text_c(P_FONTBI, 320, 8, "> > >") end
    if taken > 0 and over == 0 and gt - taken < 200 then
        sheet(170, 40, 300, 58)
        text_c(P_FONTBI, 320, 46, "KEEP TAKEN!")
        text_c(P_FONTSI, 320, 74, "START: FINISH NOW")
    end
    if btnp(4) then synth.sfx(tunes.pick); screen_go(SCR_PAUSE) end
    if over > 0 and over_t > 70 then
        if over == 1 and demo_on == 0 then save_stars(level, stars_for(n_in)) end
        screen_go(SCR_RESULT)
    end
end

function pause_frame()
    draw_world()
    draw_hud()
    rectfill(0, 0, 639, 315, rgba(30, 28, 25, 110))
    sheet(190, 60, 260, 190)
    text_c(P_FONTSI, 320, 72, LV.name)
    menu_item(1, 326, 96, "GO ON")
    if taken > 0 then menu_item(2, 326, 128, "FINISH") else menu_item(2, 326, 128, "START OVER") end
    menu_item(3, 326, 160, "SHOW ME HOW")
    menu_item(4, 326, 192, "RETREAT")
    if btnp(4) or btnp(6) then scr = SCR_PLAY; return end
    if menu_move(4) then
        synth.sfx(tunes.assign)
        if sel == 1 then scr = SCR_PLAY
        elseif sel == 2 then
            if taken > 0 then
                if demo_on == 0 then save_stars(level, stars_for(n_in)) end
                over = 1; synth.play(tunes.win)
                screen_go(SCR_RESULT)
            else begin_level(level, 0) end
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
        text_c(P_FONTBI, 320, y + 14, "THE KEEP IS OURS!")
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
        text_c(P_FONTSI, 320, y + 116, WIN_LINE[s])
    else
        text_c(P_FONTBI, 320, y + 14, "RAID OVER")
        ioports.gpu.texture = T_BLACK
        for i = 0, 3 do put_d(A_FLEE + (play_t // 3 + i * 3) % N_FLEE, 494 - (play_t * 2 + i * 40) % 350, y + 98, -1) end
        text_c(P_FONTSI, 320, y + 116, LOSE_LINE[why])
    end
    local x = 246
    x = number(P_FONTSI, x, y + 138, n_in)
    x = text(P_FONTSI, x, y + 138, " OF ")
    x = number(P_FONTSI, x, y + 138, LV.n)
    text(P_FONTSI, x, y + 138, " MADE IT INSIDE")
    if over == 1 and level < NLEV then menu_item(1, 326, y + 158, "NEXT RAID") else menu_item(1, 326, y + 158, "AGAIN") end
    menu_item(2, 326, y + 188, "MAP")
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
        if gt % 4 == 0 then system.wait() end
    end
    R_IN = n_in; R_LOST = n_lost; R_RIVALS = r_in; R_OVER = over; R_TICKS = gt; R_WHY = why
    test_end()
end

function test_end()
    while true do system.halt() end
end
