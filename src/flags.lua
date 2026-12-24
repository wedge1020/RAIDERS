-- flags.lua: the two flags.  FL[1] is ours, FL[2] is theirs.
--
-- A flag is at its base, on somebody's back, or standing where its carrier was lost.
-- Whoever reaches a lost flag first picks it up: a thief heads for his own door with it,
-- an owner carries it back to its base, and either can be stopped on the way.  It never
-- jumps home by itself; one lost in a moat drifts to the bank.  Theirs brought to our way
-- home (back_x, back_y) wins; ours brought to their door (goal_x, goal_y) loses.  Ours
-- usually stands at our door, but a level can put it anywhere (post_x, post_y).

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

function flag_take(i, j)                       -- unit j takes flag i and heads where it should go
    local f, u = FL[i], U[j]
    f.st = F_CARRIED; f.u = j
    local mine = u.team == i - 1
    local goal = back_x
    if i == 1 then goal = goal_x end
    if mine and i == 1 then goal = post_x elseif mine then goal = keep_x end
    if goal > u.x then u.d = 1 else u.d = -1 end
    if mine then
        synth.sfx(tunes.assign)
        shout(W_PHEW, u.x, u.y - 52)
    elseif i == 2 then
        synth.sfx(tunes.horn)
        if grabbed == 0 then grabbed = gt end
        shout(W_OURS, u.x, u.y - 52)
    else
        synth.sfx(tunes.alarm)
        shout(W_THIEF, u.x, u.y - 52)
    end
end

function carries(u)                            -- 0, or the flag on this back
    if FL[1].st == F_CARRIED and U[FL[1].u] == u then return 1 end
    if FL[2].st == F_CARRIED and U[FL[2].u] == u then return 2 end
    return 0
end

function near(u, x, y)
    local dx, dy = u.x - x, u.y - y
    return dx > -4 and dx < 4 and dy > -9 and dy < 9
end

function at_door(u)                            -- called for walkers, every tick
    if u.team == 0 then
        if near(u, keep_x, keep_y) and u.d == -keep_d then
            if FL[2].st == F_BASE and carries(u) == 0 then flag_take(2, u.i) else u.d = keep_d end
        elseif FL[1].st == F_CARRIED and FL[1].u == u.i and near(u, post_x, post_y) then
            flag_home(1)                       -- ours is safe again
            if post_x == home_x then u.d = home_d end
            synth.sfx(tunes.inkeep)
        elseif FL[2].st == F_CARRIED and FL[2].u == u.i and near(u, back_x, back_y) then
            taken = gt
            flag_home(2)
        end
    else
        if near(u, post_x, post_y) and (post_x ~= home_x or u.d == -home_d) then
            if FL[1].st == F_BASE and carries(u) == 0 then flag_take(1, u.i) elseif post_x == home_x then u.d = home_d end
        elseif FL[2].st == F_CARRIED and FL[2].u == u.i and near(u, keep_x, keep_y) then
            flag_home(2)
            u.d = keep_d
        elseif FL[1].st == F_CARRIED and FL[1].u == u.i and near(u, goal_x, goal_y) then
            stolen = 1
            flag_home(1)
        end
    end
end

function flags_tick()
    for i = 1, 2 do
        local f = FL[i]
        if f.st == F_CARRIED then
            local u = U[f.u]
            f.x = u.x; f.y = u.y; f.d = u.d
            if u.on == 0 or u.st >= S_TUSSLE then
                f.st = F_LYING; f.u = 0
                f.y = (f.y // 4) * 4
                if u.st == S_BLOWN then f.y = f.y - 8 end
            end
        elseif f.st == F_LYING then
            local c, r = f.x >> 3, f.y // 8
            if f.y > 320 then flag_home(i)     -- off the world: nobody could ever reach it
            elseif cell(c, r) == MOAT then     -- afloat, making for the nearer bank
                f.y = LV.moat
                r = f.y >> 3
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
                    if u.on == 1 and u.st == S_WALK and near(u, f.x, f.y) and carries(u) == 0 then
                        flag_take(i, j)
                        break
                    end
                end
            end
        end
    end
end

function draw_flags(cam)                       -- behind the raiders
    ioports.gpu.texture = T_PROPS
    for i = 1, 2 do
        local f = FL[i]
        local g = P_BANNER1 + (i - 1) * 6 + (play_t // 6 + i * 3) % 6
        local x, y = f.x - cam, f.y
        if f.st == F_CARRIED then
            local u = U[f.u]
            x = draw_x(u) - cam - u.d * 4
            y = u.dy - 9 - ((u.x >> 2) & 1)
            if u.st == S_LOADED then x = x - u.d * 24; y = u.by - 9 end
        elseif f.st == F_BASE and (i == 2 or post_x == home_x) then x = x + f.d * 20 end
        put_d(g, x, y, -f.d)
    end
end

function draw_lost_sight()                     -- a flag on the move out of view: a marker at the edge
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
