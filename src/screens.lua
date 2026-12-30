-- screens.lua: everything that is not the level itself

SCR_TITLE, SCR_LEVELS, SCR_HOW, SCR_INTRO, SCR_PLAY, SCR_PAUSE, SCR_RESULT = 1, 2, 3, 4, 5, 6, 7

function screen_go(s)
    scr = s
    st_t = 0
    sel = 1
    if s == SCR_TITLE then synth.play(tunes.title) end
end

function song_for(n)
    local s = level_song(n)
    if s == 1 then synth.play(tunes.march)
    elseif s == 2 then synth.play(tunes.sneak)
    elseif s == 3 then synth.play(tunes.castle)
    elseif s == 4 then synth.play(tunes.battle)
    elseif s == 5 then synth.play(tunes.fair)
    elseif s == 6 then synth.play(tunes.mine)
    elseif s == 7 then synth.play(tunes.siege)
    elseif s == 8 then synth.play(tunes.fronts)
    elseif s == 10 then synth.play(tunes.night)
    elseif s == 11 then synth.play(tunes.dungeon)
    elseif s == 12 then synth.play(tunes.relay)
    elseif s == 13 then synth.play(tunes.high)
    elseif s == 14 then synth.play(tunes.mob)
    elseif s == 15 then synth.play(tunes.road)
    elseif s == 16 then synth.play(tunes.works)
    else synth.play(tunes.finale) end
end

function begin_level(n, demo, free)
    free_on = free
    level_start(n, demo)
    if system.cycles() > FULL // 4 then system.wait() end      -- the first picture has a frame of its own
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
    blit(T_GROUND, 0, 240, 640, 80, 0, 280)
    blit(T_GROUND, 0, G_TOP, 640, 14, 0, 280 - TOP_UP)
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
    menu_item(1, 326, 136, TX[X_RAID])
    menu_item(2, 326, 162, TX[X_ENDLESS])
    menu_item(3, 326, 188, TX[X_HOW])
    menu_item(4, 326, 214, TX[X_LANG])
    if all_open == 1 then text_c(P_FONTSP, 320, 336, TX[X_ALL_OPEN]) else text_c(P_FONTSP, 320, 336, TX[X_TITLE_KEYS]) end
    local key = -1                             -- btnp says yes once a press: ask once, for the menu and for the code
    for i = 0, 10 do if btnp(i) then key = i end end
    local known = code_n                       -- how much of the code there was before this key
    if key >= 0 then code_key(key) end
    local turn = 0
    if sel == 4 and known < 4 then             -- in the middle of the code nothing else is to happen
        if key == 0 then turn = 2 elseif key == 1 then turn = 1 end
    end
    if key == 2 then sel = sel - 1; synth.sfx(tunes.pick) end
    if key == 3 then sel = sel + 1; synth.sfx(tunes.pick) end
    if sel < 1 then sel = 4 end
    if sel > 4 then sel = 1 end
    local chosen = key == 5 and known ~= 9
    if chosen and sel == 4 then turn = 1 end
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
        elseif sel == 2 then
            screen_go(SCR_LEVELS)
            sel = NLEV + 1
        else screen_go(SCR_HOW) end
    end
end

open_to = { 0, 0, 0 }                             -- how far each page is open

function find_open()                           -- two past the last one won on its page; three are always open
    for p = 1, 3 do
        local best = 1
        for i = 1, page_n(p - 1) do if STARS[(p - 1) * NPART + i] > 0 then best = i end end
        open_to[p] = (p - 1) * NPART + best + 2
    end
end

-- a certain code, on the title screen: every level is open until the console is switched off
CODE = { 2, 2, 3, 3, 0, 1, 0, 1, 6, 5, 4 }     -- up, up, down, down, left, right, left, right, B, A, start
code_n = 0
all_open = 0

function code_key(k)
    if k == CODE[code_n + 1] then code_n = code_n + 1
    elseif k == 2 then if code_n ~= 2 then code_n = 1 end      -- up, up and up again: the last two count
    else code_n = 0 end
    if code_n == #CODE then
        code_n = 0; all_open = 1
        synth.sfx(tunes.horn)
    end
end

function page_of(n) if n > NLEV then return 3 end return (n - 1) // NPART end
function page_at(p) if p == 3 then return NLEV end return p * NPART end          -- what comes before its first one
function page_n(p) return NPART end

function unlocked(n) return all_open == 1 or n > NLEV or n <= open_to[(n - 1) // NPART + 1] end

function level_box(i, x, y)
    if i == sel then rectfill(x - 3, y - 3, x + 76, y + 63, rgba(220, 70, 20)) end
    rectfill(x, y, x + 72, y + 59, rgba(18, 17, 15))
    rectfill(x + 2, y + 2, x + 70, y + 57, rgba(246, 241, 230))
    if i <= 90 then blit(T_WALL, (i - 1) % 15 * 68, TW_Y + (i - 1) // 15 * 33, 67, 32, x + 3, y + 3)
    else blit(T_DECO, (i - 1) % 15 * 68, TH_Y + (i - 91) // 15 * 33, 67, 32, x + 3, y + 3) end
    if unlocked(i) then
        if i > NLEV then number(P_FONTSI, x + 5, y + 39, i - NLEV) else number(P_FONTSI, x + 5, y + 39, i) end
        if i > NLEV then                       -- an endless place: how many flags at best
            if BEST[i - NLEV] > 0 then
                prop(P_FLAG2, x + 26, y + 48)
                number(P_FONTSI, x + 68 - number_w(P_FONTSI, BEST[i - NLEV]), y + 39, BEST[i - NLEV])
            end
        else
            for s = 1, 3 do
                local g = P_SSTAR + 1
                if s <= STARS[i] then g = P_SSTAR end
                prop(g, x + 19 + s * 13, y + 47)
            end
        end
    else
        rectfill(x + 3, y + 3, x + 69, y + 57, rgba(60, 56, 51, 170))
        number(P_FONTSP, x + 5, y + 39, i)
    end
end

function levels_frame()                        -- four pages: 32 levels, 32 more, those with mobs and dark halls, and 32 endless places
    local page = page_of(sel)
    if st_t < 2 then find_open() end
    backdrop((page + 1) % 3, 90, st_t)
    rectfill(0, 321, 639, 359, rgba(60, 56, 51))
    text_c(P_FONTBI, 320, 8, TX[X_WHERE + page])
    for p = 0, 3 do                            -- which page this is
        local x = 560 + p * 18
        rectfill(x, 18, x + 11, 29, rgba(18, 17, 15))
        if p == page then rectfill(x + 2, 20, x + 9, 27, rgba(220, 70, 20)) else rectfill(x + 2, 20, x + 9, 27, rgba(246, 241, 230)) end
    end
    for i = 1, page_n(page) do level_box(page_at(page) + i, 10 + (i - 1) % 8 * 78, 44 + (i - 1) // 8 * 69) end
    local last, across = NLEV + NPLACE, 8
    if unlocked(sel) then text_c(P_FONTSP, 320, 322, TX[X_LEVEL + sel * 3 - 3]) else text_c(P_FONTSP, 320, 322, TX[X_NOT_YET]) end
    if page == 3 then text_c(P_FONTSP, 320, 341, TX[X_PLACE_KEYS]) else text_c(P_FONTSP, 320, 341, TX[X_LIST_KEYS]) end
    local was = sel
    if btnp(0) and sel > 1 then sel = sel - 1 end
    if btnp(1) and sel < last then sel = sel + 1 end
    if btnp(2) and sel - page_at(page) > across then sel = sel - across end
    if btnp(3) and sel + across <= last and page_of(sel + across) == page then sel = sel + across end
    if btnp(9) and page > 0 then sel = page_at(page - 1) + 1 end
    if btnp(10) and page < 3 then sel = page_at(page + 1) + 1 end
    if sel ~= was then synth.sfx(tunes.pick) end
    local go, free = btnp(5), btnp(7)
    if btnp(6) then screen_go(SCR_TITLE)
    elseif go or free and page < 3 then
        if not unlocked(sel) then synth.sfx(tunes.nope)
        elseif go then begin_level(sel, 0, 0)
        else begin_level(sel, 0, 1) end
    end
end

function how_frame()                           -- sel is the page: 1 the rules, 2 the jobs
    backdrop(1, 60, st_t)
    rectfill(0, 320, 639, 359, rgba(60, 56, 51))
    sheet(14, 6, 610, 310)
    if sel == 1 then
        text_c(P_FONTBI, 320, 18, TX[X_HOW])
        for i = 0, 4 do text(P_FONTSI, 30, 54 + i * 19, TX[X_RULES + i]) end
        for i = 5, 11 do text(P_FONTSI, 30, 60 + i * 20, TX[X_RULES + i]) end
        ioports.gpu.texture = T_BLACK
        put(A_WSACK + (st_t // 4) % 12, 510, 210)
        put(A_SWING + (st_t // 2) % N_SWING, 546, 210)
        put(A_SIT + (st_t // 9) % N_SIT, 582, 210)
        put(A_GUARD + (st_t // 6) % N_GUARD, 510, 262)
        put_d(A_TIED + (st_t // 8) % N_TIED, 564, 262, -1)
        text_c(P_FONTSP, 320, 334, TX[X_MORE])
    else
        for j = 1, NJOB do
            local y = j * 23 - 9
            ioports.gpu.texture = T_PROPS
            spr(P_ICON + j - 1, 46, y + 19, 0.85, 0.85)
            text(P_FONTSI, 68, y, TX[X_JOB + j - 1])
            text(P_FONTSI, 170, y, TX[X_HELP + j - 1])
        end
        text_c(P_FONTSP, 320, 334, TX[X_BACK])
    end
    local go = btnp(5)                         -- btnp says yes once a press: ask once
    if btnp(6) or (go and sel == 2) then synth.sfx(tunes.pick); screen_go(SCR_TITLE)
    elseif go then synth.sfx(tunes.pick); sel = 2 end
end

function level_tab(y)                          -- the level's number, on a tab over a sheet that begins at y
    local s, n = TX[X_NUMBER], level
    if n > NLEV then s = TX[X_PLACE]; n = n - NLEV end
    local w = text_w(P_FONTSP, s) + number_w(P_FONTSP, n)
    rectfill(320 - w // 2 - 12, y - 21, 320 + w // 2 + 12, y, rgba(18, 17, 15))
    number(P_FONTSP, text(P_FONTSP, 320 - w // 2, y - 18, s), y - 18, n)
end

function intro_frame()                         -- look from their keep back to ours
    play_t = play_t + 1
    local goal = home_x - 320
    if goal < 0 then goal = 0 end
    if goal > WIDE - 640 then goal = WIDE - 640 end
    if st_t > 40 then
        local e = goal - cam
        local v = (WIDE - 640) // 96           -- as long for a wide level as for any
        if e > v then e = v elseif e < -v then e = -v end
        cam = cam + e
    end
    draw_world()
    level_tab(74)
    sheet(90, 74, 460, 124)
    text_c(P_FONTBI, 320, 84, TX[X_LEVEL + level * 3 - 3])
    text_c(P_FONTSI, 320, 118, TX[X_LEVEL + level * 3 - 2])
    text_c(P_FONTSI, 320, 136, TX[X_LEVEL + level * 3 - 1])
    local x = 320 - (number_w(P_FONTSI, LV.n) + text_w(P_FONTSI, TX[X_BRING])) // 2
    x = number(P_FONTSI, x, 164, LV.n)
    text(P_FONTSI, x, 164, TX[X_BRING])
    if LV.endless == 1 then text_c(P_FONTSI, 320, 180, TX[X_NO_END])
    elseif free_on == 1 then text_c(P_FONTSI, 320, 180, TX[X_FREELY])
    elseif LV.held > 0 then text_c(P_FONTSI, 320, 180, TX[X_TIED])
    elseif (back_x ~= home_x or back_y ~= home_y) and LV.rn == 0 then text_c(P_FONTSI, 320, 180, TX[X_OTHER_DOOR])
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

step_most = 0                                  -- what a tick can cost: the dearest of late, slowly forgotten
owed = 0                                       -- ticks that a hurried frame had no room for
blind = 0                                      -- frames without a new picture, so far

function hurry_tick(t)
    sim_tick()
    t = system.cycles() - t
    step_most = step_most * 15 // 16
    if t > step_most then step_most = t end
end

function play_frame()
    play_t = play_t + 1
    if demo_on == 0 then play_input() end
    local steps = 1
    if btn(7) then steps = 3 end
    if frozen == 1 then steps = 0 end
    if steps < 3 then owed = 0; blind = 0 end
    if owed >= 2 and blind < 2 then            -- too much going on for ticks and a picture: ticks alone, the last picture stays
        blind = blind + 1
        steps = steps + owed
        for i = 1, steps do
            local t = system.cycles()
            if i > 1 and t + step_most * 5 // 4 > FULL * 94 // 100 then break end
            hurry_tick(t); owed = owed - 1
        end
        owed = owed + 3
        if owed > 6 then owed = 6 end
        if btnp(4) and over == 0 then synth.sfx(tunes.pick); screen_go(SCR_PAUSE) end
        return
    end
    blind = 0
    for i = 1, steps do                        -- hurrying: as many ticks as fit into the frame
        local t = system.cycles()
        if i > 1 and t + step_most * 5 // 4 + draw_cost > FULL * 86 // 100 then
            owed = owed + steps - i + 1
            break
        end
        hurry_tick(t)
    end
    if demo_on == 0 then aim_tick() end
    -- a picture that does not fit into what is left of this frame waits for the next one: half of it would flicker
    local drawn = system.cycles()
    if drawn + draw_cost + draw_cost // 16 > FULL * 96 // 100 then system.wait(); drawn = 0 end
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
    draw_mini(cam)
    draw_hud()
    drawn = system.cycles() - drawn
    if drawn > 0 then draw_cost = drawn end
    if demo_on == 1 and (play_t // 30) % 2 == 0 then tag(P_FONTBI, 320, top_y, TX[X_THIS_IS]) end
    if frozen == 1 then
        rectfill(0, 0, 639, 3, rgba(220, 70, 20)); rectfill(0, 312, 639, 315, rgba(220, 70, 20))
        tag(P_FONTBI, 320, top_y, TX[X_FROZEN])
    elseif steps == 3 then tag(P_FONTBI, 320, top_y, "> > >") end
    if btnp(4) and over == 0 then synth.sfx(tunes.pick); screen_go(SCR_PAUSE) end
    if over > 0 and over_t > 150 then
        if over == 1 and demo_on == 0 and free_on == 0 then save_stars(level, stars_for(n_in)) end
        screen_go(SCR_RESULT)
    end
end

function pause_frame()
    draw_world()
    draw_hud()
    rectfill(0, 0, 639, 315, rgba(30, 28, 25, 110))
    level_tab(60)
    sheet(180, 60, 280, 190)
    text_c(P_FONTSI, 320, 72, TX[X_LEVEL + level * 3 - 3])
    menu_item(1, 326, 96, TX[X_GO_ON])
    menu_item(2, 326, 128, TX[X_OVER])
    local n = 4                                -- nobody can show how to go on for ever
    if LV.endless == 1 then n = 3 else menu_item(3, 326, 160, TX[X_SHOW_ME]) end
    menu_item(n, 326, 64 + n * 32, TX[X_RETREAT])
    if btnp(4) or btnp(6) then scr = SCR_PLAY; return end
    if menu_move(n) then
        synth.sfx(tunes.assign)
        if sel == 1 then scr = SCR_PLAY
        elseif sel == 2 then begin_level(level, 0, free_on)
        elseif sel == 3 and n == 4 then begin_level(level, 1, 0)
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
    if LV.endless == 1 then endless_result(y)
    elseif over == 1 then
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
    if LV.endless == 0 then
        local x = 320 - (number_w(P_FONTSI, n_in) + number_w(P_FONTSI, LV.n) + text_w(P_FONTSI, TX[X_OF]) + text_w(P_FONTSI, TX[X_STANDING])) // 2
        x = number(P_FONTSI, x, y + 138, n_in)
        x = text(P_FONTSI, x, y + 138, TX[X_OF])
        x = number(P_FONTSI, x, y + 138, LV.n)
        text(P_FONTSI, x, y + 138, TX[X_STANDING])
    end
    if over == 1 and level < NLEV and free_on == 0 and demo_on == 0 then menu_item(1, 326, y + 158, TX[X_NEXT]) else menu_item(1, 326, y + 158, TX[X_AGAIN]) end
    menu_item(2, 326, y + 188, TX[X_MAP])
    if st_t > 30 and menu_move(2) then
        synth.sfx(tunes.assign)
        if sel == 2 then back_to_levels()
        elseif over == 1 and level < NLEV and demo_on == 0 and free_on == 0 then begin_level(level + 1, 0, 0)
        else begin_level(level, 0, free_on) end
    end
end

-- `make check`: play a level's solution as fast as the console can, then stop ---------------
function test_run()
    R_IN, R_LOST, R_RIVALS, R_OVER, R_TICKS, R_WHY = 0, 0, 0, 0, 0, 0
    level_start(TEST_LEVEL, 1 - TEST_PLAIN)
    while over == 0 do
        if raid_n > 0 then over = 1; n_in = n_all - n_lost; break end        -- in the endless raid one flag is proof enough
        if gt > 60000 then over = 2; why = 2; n_in = 0 end            -- no clock, and nobody does anything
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
