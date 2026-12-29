-- bats.lua: they hang about indoors, and leave when somebody walks by underneath.  Only to look at:
-- nobody on his feet is held up by a bat.  Whoever hangs on a rope is: he stops and waves (src/harpoon.lua)
MAXBAT = 16
BAT = {}
for i = 1, MAXBAT do BAT[i] = { hx = 0, hy = 0, x = 0, y = 0, d = 1, t = 0, st = 0, wake = 0, room = 0, dive = 0 } end
n_bat = 0
B_HANG, B_FLY, B_AWAY, B_BACK = 0, 1, 2, 3
FLIGHT = 260                    -- ticks until one has flown out of sight, into the distance
AWAY = 1500                     -- and until it dares to come back

function bats_load()
    n_bat = #LV.bats // 2
    if n_bat > MAXBAT then n_bat = MAXBAT end
    for i = 1, n_bat do
        local b = BAT[i]
        b.hx = LV.bats[i * 2 - 1]; b.hy = LV.bats[i * 2]
        b.x = b.hx * 8; b.y = b.hy * 8; b.st = B_HANG; b.t = i * 37; b.wake = 0; b.dive = 0
        local h = 1                            -- down to the floor under it: what goes on below that is none of its business
        while h < 14 and not solid(b.hx >> 3, (b.hy >> 3) + h) do h = h + 1 end
        b.room = h * 8 + 8
    end
end

function by_a_bat(b, near)                     -- the way somebody walks under its place, or 0
    bat_dive = 0
    if n_hang > 0 then                         -- somebody on a rope, of either side, is near enough from further off
        for i = 1, na do
            local u = LA[i]
            if u.hang > 0 and u.on == 1 and u.y > b.hy and u.y - b.hy <= b.room + 90 and u.x - b.hx < near + 40 and b.hx - u.x < near + 40 then
                bat_dive = u.y - 24            -- and it goes and has a look at him
                if u.x < b.hx then return -1 end
                return 1
            end
        end
    end
    for i = 1, nu do
        local u = LU[i]
        local h = u.y - b.hy
        if u.on == 1 and h > 0 and h <= b.room and u.x - b.hx < near and b.hx - u.x < near then return u.d end
    end
    return 0
end

function bats_tick()
    for i = 1, n_bat do
        local b = BAT[i]
        b.t = b.t + 1
        if b.st == B_FLY then
            bat_flies(b)
            if n_hang > 0 and b.t % 4 == 0 then bat_near(b) end
        elseif b.st == B_HANG then
            if b.wake > 0 then
                b.wake = b.wake - 1
                if b.wake == 0 then b.st = B_FLY; b.t = 0 end
            elseif (gt + i) % 8 == 0 then
                local d = by_a_bat(b, 30)
                if d ~= 0 then
                    synth.sfx(tunes.bats)
                    b.d = d; b.wake = 1; b.dive = bat_dive
                    for k = 1, n_bat do        -- one wakes the others
                        local o = BAT[k]
                        local far = o.hx - b.hx
                        if far < 0 then far = -far end
                        if o.st == B_HANG and o.wake == 0 and o.hy == b.hy and far < 170 then
                            o.wake = 6 + far // 8 + k % 3 * 5
                            o.d = d; o.dive = bat_dive
                            if k % 4 == 3 then o.d = -d end
                        end
                    end
                end
            end
        elseif b.t > AWAY + i * 90 and (gt + i) % 8 == 0 then
            if by_a_bat(b, 90) == 0 then b.st = B_HANG; b.x = b.hx * 8; b.y = b.hy * 8; b.wake = 0; b.t = -40 end
        end
    end
end

function bat_flies(b)                          -- in eighths of a pixel; it turns at walls
    local t = b.t
    local x, y = b.x + b.d * (11 + (t + b.hx) % 40 // 8), b.y
    if y >> 3 < b.dive then y = y + 16         -- down to whoever hangs on a rope
    elseif t < 26 and b.dive == 0 then y = y + 12                  -- first it drops, and then it flutters up and down
    elseif (t + b.hx) % 56 < 30 then y = y - 9 + t % 7
    else y = y + 9 - t % 5 end
    if solid((x + b.d * 80) >> 6, y >> 6) then b.d = -b.d else b.x = x end
    local ahead = y + 96                       -- not into the floor, nor the ceiling
    if y < b.y then ahead = y - 90 end
    if not solid(b.x >> 6, ahead >> 6) then b.y = y end
    if y >> 3 >= b.dive then b.dive = 0 end
    if t >= FLIGHT then b.st = B_AWAY; b.t = 0; b.dive = 0 end
end

function draw_bats(cam)
    if n_bat == 0 then return end
    ioports.gpu.texture = T_PROPS
    for i = 1, n_bat do
        local b = BAT[i]
        local x = (b.x >> 3) - cam
        if x > -16 and x < 656 then
            if b.st == B_HANG and b.t > 0 then
                local g = P_BAT
                if b.wake > 0 or b.t % 300 > 270 then g = P_BAT + 1 end
                put(g, x, b.y >> 3)
            elseif b.st == B_FLY then
                ioports.gpu.region = P_BAT + 2 + (b.t // 4 + i) % 4
                ioports.gpu.x = x
                ioports.gpu.y = b.y >> 3
                local left = FLIGHT - b.t
                if left > 80 then ioports.gpu.draw()
                else                           -- the further, the smaller
                    ioports.gpu.scaleX = float(left + 6) / 86.0
                    ioports.gpu.scaleY = float(left + 6) / 86.0
                    ioports.gpu.draw("zoom")
                end
            end
        end
    end
end
