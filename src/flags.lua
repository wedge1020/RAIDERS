-- flags.lua: the two flags.  FL[1] is ours, FL[2] is theirs.  And the roofs they fly from
--
-- A flag is at its base, on somebody's back, or standing where its carrier was lost.  Its base
-- is the top of its castle (src/castle.lua): whoever wants it goes in by the door and comes out
-- up there; x, y are the door's meanwhile.  A level can put ours where it can be walked to
-- instead (LV.phys, post_x, post_y).  Whoever reaches a lost flag first picks it up: a thief
-- heads for his own door with it, an owner carries it back to its base, and either can be
-- stopped on the way.  It never jumps home by itself; one lost in a moat drifts to the bank.
-- Theirs brought home to any door of ours wins; ours brought to a door of theirs loses.

F_BASE, F_CARRIED, F_LYING = 0, 1, 2
FL = {}

function flags_init()
    for i = 1, 2 do FL[i] = { st = 0, x = 0, y = 0, u = 0, d = 1 } end
end

function flag_home(i)
    local f = FL[i]
    f.st = F_BASE; f.u = 0
    if i == 1 then f.x = post_x; f.y = post_y; f.d = home_d else f.x = keep_x; f.y = keep_y; f.d = keep_d end
end

function flag_take(i, j)                       -- unit j takes flag i; field_of() knows where it should go
    local f, u = FL[i], U[j]
    f.st = F_CARRIED; f.u = j
    local x, y = u.x, u.y - 52
    if u.st == S_TOWER then x = RF[i].x; y = RF[i].yc - 52 end
    if u.team == 0 and u.ord > 0 then u.ord = 0; u.plan = P_HOME end
    u.ladder = 0; u.torch = 0
    if u.st ~= S_IDLE then go(u, S_IDLE) end
    if u.team == i - 1 then
        synth.sfx(tunes.assign)
        shout(W_PHEW, x, y)
    elseif i == 2 then
        synth.sfx(tunes.horn)
        if grabbed == 0 then grabbed = gt end
        shout(W_OURS, x, y)
    else
        synth.sfx(tunes.alarm)
        shout(W_THIEF, x, y)
    end
end

function flag_there(u, i)                      -- unit u has brought flag i where it wanted to go
    if u.team == 0 and i == 2 then
        flag_home(2)
        if LV.endless == 1 then round_won() else taken = gt end
    elseif u.team == 0 then flag_home(1); synth.sfx(tunes.inkeep); u.plan = P_HOME
    elseif i == 1 then stolen = 1; flag_home(1)
    else flag_home(2); u.plan = P_HOME; synth.sfx(tunes.inkeep) end
    go(u, S_IDLE)
end

function carries(u)                            -- 0, or the flag on this back
    if FL[1].st == F_CARRIED and U[FL[1].u] == u then return 1 end
    if FL[2].st == F_CARRIED and U[FL[2].u] == u then return 2 end
    return 0
end

function near(u, x, y)
    local dx, dy = u.x - x, u.y - y
    return dx > -7 and dx < 7 and dy > -9 and dy < 9
end

function flags_tick()
    for i = 1, 2 do
        local f = FL[i]
        if f.st == F_CARRIED then
            local u = U[f.u]
            f.x = u.x; f.y = u.y; f.d = u.d
            if u.on == 0 or u.st >= S_LOST then
                f.st = F_LYING; f.u = 0
                f.y = (f.y // 4) * 4
                if u.st == S_BLOWN then f.y = f.y - 8 end
            end
        elseif f.st == F_LYING then
            local c, r = f.x >> 3, f.y // 8
            if f.y > 320 then flag_home(i)     -- off the world: nobody could ever reach it
            elseif cell(c, r) == MOAT then     -- afloat, making for the nearer bank
                while cell(c, r - 1) == MOAT do r = r - 1 end
                f.y = r * 8
                local go_to = 0
                for k = 1, 60 do
                    if solid(c - k, r) then go_to = -1; break end
                    if solid(c + k, r) then go_to = 1; break end
                end
                if gt % 2 == 0 then f.x = f.x + go_to end
                c = f.x >> 3
                if solid(c, r) then            -- washed up
                    while r > 0 and (solid(c, r) or solid(c, r - 1)) do r = r - 1 end
                    f.x = c * 8 + 4 + go_to * 8
                    f.y = r * 8
                end
            elseif not solid(c, r) then
                f.y = f.y + 4
            else
                if solid(c, r - 1) then f.y = f.y - 8 end
                for j = 1, MAXU do
                    local u = U[j]
                    if u.on == 1 and u.st == S_WALK and near(u, f.x, f.y) and u.free == 0 and u.scare == 0 and carries(u) == 0 and (u.team == 1 or i == 1 or u.job == J_CLAIM) and u.load == 0 then
                        flag_take(i, j)
                        break
                    end
                end
            end
        end
    end
end

function draw_flags(cam)                       -- behind the raiders; those at base are up on the roofs
    ioports.gpu.texture = T_PROPS
    for i = 1, 2 do
        local f = FL[i]
        local g = P_BANNER1 + (i - 1) * 6 + (play_t // 6 + i * 3) % 6
        local x, y = f.x - cam, f.y
        local show = f.st == F_LYING or i == 1 and LV.phys == 1
        if f.st == F_CARRIED then
            local u = U[f.u]
            show = u.st ~= S_TOWER
            draw_at(u, on_edge(u))
            x = at_x - cam - u.d * 4
            y = at_y - 9 - ((u.x >> 2) & 1)
            if u.st == S_LOADED then x = x - u.d * 24; y = u.by - 9 end
        end
        if show then put_d(g, x, y, -f.d) end
    end
end

function draw_lost_sight()                     -- a flag on the move out of view: a marker at the edge
    if chasers > 0 and FL[2].st > F_BASE and (play_t // 8) % 3 > 0 then        -- and whoever is after it
        ioports.gpu.texture = T_WHITE
        for i = 1, nr do
            local u = LR[i]
            if u.on == 1 and u.plan == P_CHASE and u.st < S_LOST and (u.x < cam - 8 or u.x > cam + 648) then
                local x, d = 16, 1
                if u.x > cam then x = 624; d = -1 end
                put_d(A_RBALL + (play_t // 4) % 10, x, u.dy, d)
            end
        end
    end
    if (play_t // 10) % 3 == 0 then return end
    ioports.gpu.texture = T_PROPS
    for i = 1, 2 do
        local f = FL[i]
        if f.st > F_BASE and (f.x < cam - 8 or f.x > cam + 648) then
            local x, y, d = 22, f.y, 1
            if f.x > cam then x = 618; d = -1 end
            if y < 60 then y = 60 end
            if y > 300 then y = 300 end
            put_d(P_BANNER1 + (i - 1) * 6 + (play_t // 6) % 6, x, y, d)
            rectfill(x - 14, y + 2, x + 14, y + 5, rgba(220, 70, 20))
            ioports.gpu.texture = T_PROPS
        end
    end
end
