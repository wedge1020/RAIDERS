-- draw.lua: regions, sprites and the inked font

DYN = 4000                      -- a region number set anew for every draw that uses it
GW = {}                         -- width of every prop region
PX, PY = {}, {}                 -- and where it is

LOAD_MOST = 180000              -- cycles of a frame that getting ready may use
function breathe()              -- in a long job: is it time for the next frame?
    if system.cycles() > LOAD_MOST then system.wait() end
end

-- a new table t gets n zeros, all at once: filling it one by one costs a hundred cycles each and leaves room for 16384
function zeros(t, n)
    __asm__("MOV R0, {n}\nPUSH R0\nCALL __malloc_owned\nIADD SP, 1\nMOV CR, {n}\nMOV DR, R0\nMOV SR, 0\nSETS\nMOV R1, {t}\nAND R1, 0x003FFFFF\nMOV [R1+2], R0\nMOV R2, {n}\nMOV [R1], R2\nMOV [R1+1], R2")
end

function draw_init()
    for tex = T_BLACK, T_WHITE do
        ioports.gpu.texture = tex
        for i = 0, FIG_COUNT - 1 do
            local x, y = (i % FIG_ACROSS) * FIG_W, (i // FIG_ACROSS) * FIG_H
            ioports.gpu.region = i
            ioports.gpu.minX = x
            ioports.gpu.minY = y
            ioports.gpu.maxX = x + FIG_W - 1
            ioports.gpu.maxY = y + FIG_H - 1
            ioports.gpu.hotX = x + FIG_X
            ioports.gpu.hotY = y + FIG_Y
            if i & 31 == 0 then breathe() end
        end
    end
    ioports.gpu.texture = T_PROPS
    local k = 1
    for i = 0, PROP_COUNT - 1 do
        local x, w, h = PROPS[k], PROPS[k + 1], PROPS[k + 2]      -- pairs, + 1024 each, in twelve bits: where, how big, where to hold it
        local y = (x >> 12) - 1024
        x = (x & 4095) - 1024
        ioports.gpu.region = i
        ioports.gpu.minX = x
        ioports.gpu.minY = y
        ioports.gpu.maxX = x + (w & 4095) - 1025
        ioports.gpu.maxY = y + (w >> 12) - 1025
        ioports.gpu.hotX = (h & 4095) - 1024
        ioports.gpu.hotY = (h >> 12) - 1024
        PX[i + 1] = x; PY[i + 1] = y
        GW[i + 1] = (w & 4095) - 1024
        k = k + 3
        if i & 31 == 0 then breathe() end
    end
end

-- a rectangle of a texture, drawn 1:1 with its top left corner at x, y
function blit(tex, sx, sy, w, h, x, y)
    ioports.gpu.texture = tex
    ioports.gpu.region = DYN
    ioports.gpu.minX = sx
    ioports.gpu.minY = sy
    ioports.gpu.maxX = sx + w - 1
    ioports.gpu.maxY = sy + h - 1
    ioports.gpu.x = x
    ioports.gpu.y = y
    ioports.gpu.draw()
end

-- the sky ----------------------------------------------------------------------------
-- Background k, off pixels along, at time t.  What moves in it lies on the same texture: clouds
-- that drift (the bigger, the faster), the rays of the sun (only in background 0, like the
-- windmill) and glints on the stars of background 1
SKY_W = 960                     -- a cloud that has left on the right comes back on the left after so much

SKY = {}                        -- what is up there now, five numbers each: which of SKY_R, left, top, right, bottom
for i = 1, 160 do SKY[i] = 0 end
sky_n, sky_k, sky_at, sky_off = 0, -1, -1, 0

function sky_add(n, x, y)                      -- hot spot at x, y of the background
    local q, i = n * 6, sky_n
    x = x - SKY_R[q - 1]; y = y - SKY_R[q]
    SKY[i + 1] = n; SKY[i + 2] = x; SKY[i + 3] = y
    SKY[i + 4] = x + SKY_R[q - 3]; SKY[i + 5] = y + SKY_R[q - 2]
    sky_n = i + 5
    if y < sky_top then sky_top = y end
    if SKY[i + 5] > sky_low then sky_low = SKY[i + 5] end
end

function sky_list(k, t)                        -- worked out anew every fourth frame, it moves slowly enough
    if k == sky_k and t // 4 == sky_at then return end
    sky_k = k; sky_at = t // 4; sky_n = 0
    sky_top = 320; sky_low = 0
    if k == 0 then sky_add(5 + (t // 9) % 12, SUN_X, SUN_Y) end
    if k == 1 then
        for i = 1, #STARRY, 2 do                 -- each in its own time
            local p = (t + i * 53) % (170 + i % 7 * 26)
            if p < 40 then
                p = p // 8
                if p > 2 then p = 4 - p end
                sky_add(17 + p, STARRY[i], STARRY[i + 1])
            end
        end
    end
    local l = CLOUDS[k + 1]
    for i = 1, #l, 4 do
        sky_add(l[i] + 1, (l[i + 1] + 60 + t * l[i + 3] // 96) % SKY_W - 60, l[i + 2])
    end
end

function backdrop(k, off, t)
    sky_off = off
    sky_list(k, t)
    blit(T_BACKS, off, k * 324, 640, 320, 0, 0)
    sky_moves(0, 0, 640, 320)
    if k == 0 then prop(P_SAILS + (t // 5) % 24, MILL_X - off, MILL_Y) end
end

function sky_patch(x, y, w, h)                 -- the same again, but only this much of it: where ground is gone
    blit(T_BACKS, x + sky_off, sky_k * 324 + y, w, h, x, y)
    if y < sky_low and y + h > sky_top then sky_moves(x, y, w, h) end
end

function sky_moves(x, y, w, h)                 -- what is up there, as far as it lies in this part of the screen
    local x2, y2 = x + w + sky_off, y + h
    x = x + sky_off                            -- from here on in the background's own pixels
    for i = 1, sky_n, 5 do
        local t, b = SKY[i + 2], SKY[i + 4]
        if t < y2 and b > y then
            local l, r = SKY[i + 1], SKY[i + 3]
            if l < x2 and r > x then
                local q = SKY[i] * 6
                local u, v = SKY_R[q - 5] - l, SKY_R[q - 4] - t
                if l < x then l = x end
                if t < y then t = y end
                if r > x2 then r = x2 end
                if b > y2 then b = y2 end
                blit(T_BACKS, u + l, v + t, r - l, b - t, l - sky_off, t)
            end
        end
    end
end

-- region n of the selected texture, unscaled, in the current colour
function put(n, x, y)
    ioports.gpu.region = n
    ioports.gpu.x = x
    ioports.gpu.y = y
    ioports.gpu.draw()
end

function prop(n, x, y)
    ioports.gpu.texture = T_PROPS
    put(n, x, y)
end

-- the same, facing left when d < 0
function put_d(n, x, y, d)
    ioports.gpu.region = n
    ioports.gpu.x = x
    ioports.gpu.y = y
    if d < 0 then
        ioports.gpu.scaleX = -1.0
        ioports.gpu.scaleY = 1.0
        ioports.gpu.draw("zoom")
    else
        ioports.gpu.draw()
    end
end

function alpha(a) ioports.gpu.multiply = rgba(255, 255, 255, a) end
function opaque() ioports.gpu.multiply = -1 end

-- text: font is P_FONTSI, P_FONTSP (small, ink or paper), P_FONTBI or P_FONTBP (big)
function text_w(font, s)
    local w, tight = 0, 1
    if font >= P_FONTBI then tight = 3 end
    for i = 1, #s do w = w + GW[font + string.byte(s, i) - 31] - tight end
    return w
end

function text(font, x, y, s)
    ioports.gpu.texture = T_PROPS
    ioports.gpu.y = y
    local tight = 1
    if font >= P_FONTBI then tight = 3 end
    for i = 1, #s do
        local ch = string.byte(s, i)
        local g = font + ch - 32
        if ch > 32 then
            ioports.gpu.region = g
            ioports.gpu.x = x
            ioports.gpu.draw()
        end
        x = x + GW[g + 1] - tight
    end
    return x
end

-- on a slip of paper, for words that lie over the scenery
function tag(font, x, y, s)
    local w, h = text_w(font, s), 16
    if font >= P_FONTBI then h = 29 end
    x = x - w // 2
    rectfill(x - 7, y - 3, x + w + 6, y + h + 1, rgba(18, 17, 15))
    rectfill(x - 5, y - 1, x + w + 4, y + h - 1, rgba(246, 241, 230))
    text(font, x, y, s)
end

function number_w(font, n)
    local w, tight = 0, 1
    if font >= P_FONTBI then tight = 3 end
    repeat
        w = w + GW[font + 17 + n % 10] - tight
        n = n // 10
    until n == 0
    return w
end

function text_c(font, x, y, s) text(font, x - text_w(font, s) // 2, y, s) end

-- a whole number, digit by digit: builds no string
function number(font, x, y, n)
    ioports.gpu.texture = T_PROPS
    ioports.gpu.y = y
    local tight, p = 1, 1
    if font >= P_FONTBI then tight = 3 end
    while p * 10 <= n do p = p * 10 end
    while p > 0 do
        local g = font + 16 + (n // p) % 10
        ioports.gpu.region = g
        ioports.gpu.x = x
        ioports.gpu.draw()
        x = x + GW[g + 1] - tight
        p = p // 10
    end
    return x
end

-- a sheet of paper with an ink edge
function sheet(x, y, w, h)
    rectfill(x + 4, y + 5, x + w + 4, y + h + 5, rgba(20, 18, 16, 90))
    rectfill(x, y, x + w, y + h, rgba(18, 17, 15))
    rectfill(x + 3, y + 3, x + w - 3, y + h - 3, rgba(246, 241, 230))
end
