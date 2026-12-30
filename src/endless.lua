-- endless.lua: the raid without an end.  32 places, no clock.  Every flag brought home counts one;
-- their castle puts up another, one more raider joins us with a present for the camp, all prisoners
-- are exchanged, and next time there is one more of them and they come a little faster.  It is over
-- when they get our flag, or everybody is tied up.
--
-- Nobody appears from nowhere: men for their roof, their slings and the chase are taken from those
-- who sit at their fire, so there are never more than n_march and those who were there at first.
-- When every one of them is tied up a newcomer sits down there after half a minute.

raid_quiet = 0                  -- how long their fire has been empty
raid_n, raid_t, raid_gift = 0, 0, 0             -- flags so far; how long the news is up; the present
GIFTS = { J_LADDER, J_BOW, J_ROPE, J_HARP, J_SHIELD, J_AUGER, J_TORCH, J_WALL, J_MOB }
MOST_US, MOST_THEM = 18, 16

function endless_load()
    raid_n = 0; raid_t = 0; raid_gift = 0; raid_quiet = 0
    if LV.endless == 1 then r_next = LV.rfirst end
end

function kits()                                -- they learn: from flag to flag more of what their level lists
    local n = #LV.kit
    if LV.endless == 1 and raid_n + 1 < n then n = raid_n + 1 end
    return n
end

function round_won()                           -- their flag is at our door
    raid_n = raid_n + 1
    raid_t = 260
    grabbed = 0; left_at = 0; chasers = 0
    save_best(level - NLEV, raid_n)
    if n_all < MOST_US then n_all = n_all + 1; men_home = men_home + 1 end
    raid_gift = GIFTS[(raid_n - 1) % #GIFTS + 1]
    if raid_gift == J_WALL then stones = stones + WALLCOST * 2 else restock(raid_gift) end
    if n_march < MOST_THEM then n_march = n_march + 1 end
    if r_every > 170 then r_every = r_every - 20 end
    r_next = gt + REST * 2                     -- time to draw breath
    set_free(0); set_free(1)
    synth.sfx(tunes.inkeep); synth.sfx(tunes.horn)
end

function endless_tick()
    if raid_t > 0 then raid_t = raid_t - 1 end
    if gt % 150 ~= 75 or over > 0 then return end
    if waiting() > 0 or nr > 0 then raid_quiet = 0
    else                                       -- all of them tied up: word gets round
        raid_quiet = raid_quiet + 1
        if raid_quiet >= 12 and n_march < MOST_THEM then n_march = n_march + 1; raid_quiet = 0; r_next = gt + REST end
    end
    if waiting() < 1 then return end
    local want = LV.guards + raid_n // 2
    if want > 4 then want = 4 end
    if r_guard < want and RF[2].u == 0 then r_guard = r_guard + 1; r_out = r_out + 1; return end
    if gt < r_next - REST then return end
    for i = 1, MAXO do                         -- somebody new at the sling, if nobody of ours is about
        local o = O[i]
        if o.gone > 0 and gt - o.gone > 1200 and lonely(o.x, o.y) then
            o.k = o.gk; o.gone = 0; o.st = 2; o.t = 0
            r_out = r_out + 1
            return
        end
    end
end

function lonely(x, y)
    for i = 1, nu do
        local u = LU[i]
        if u.on == 1 and u.x - x < 100 and x - u.x < 100 and u.y - y < 30 and y - u.y < 30 then return false end
    end
    return true
end

function endless_hud()                         -- the count, and the news
    local w = 70 + text_w(P_FONTSI, TX[X_BEST]) + number_w(P_FONTSI, BEST[level - NLEV]) + number_w(P_FONTBI, raid_n)
    rectfill(630 - w, 4, 634, 30, rgba(246, 241, 230, 225))
    prop(P_FLAG2 + (play_t // 6) % 8, 640 - w, 18)
    local x = number(P_FONTBI, 676 - w, 3, raid_n)
    x = text(P_FONTSI, x + 10, 10, TX[X_BEST])
    number(P_FONTSI, x, 10, BEST[level - NLEV])
    if raid_t == 0 then return end
    local s = TX[X_GIFT + (raid_n - 1) % #GIFTS]
    if raid_t % 20 < 16 or raid_t < 200 then tag(P_FONTBI, 320, top_y + 32, TX[X_ANOTHER]) end
    tag(P_FONTSI, 320, top_y + 68, s)
end

function endless_result(y)
    text_c(P_FONTBI, 320, y + 14, TX[X_LOST])
    prop(P_FLAG2 + (play_t // 6) % 8, 286, y + 92)
    number(P_FONTBI, 330, y + 62, raid_n)
    text_c(P_FONTSI, 320, y + 116, TX[X_LOSE_LINE + why - 1])
    local x = 320 - (text_w(P_FONTSI, TX[X_BEST]) + number_w(P_FONTSI, BEST[level - NLEV])) // 2
    x = text(P_FONTSI, x, y + 138, TX[X_BEST])
    number(P_FONTSI, x, y + 138, BEST[level - NLEV])
end
