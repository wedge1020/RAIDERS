-- draw.lua: regions, sprites and the inked font

DYN = 4000                      -- a region number set anew for every draw that uses it
GW = {}                         -- width of every prop region

function draw_init()
    for tex = T_BLACK, T_WHITE do
        ioports.gpu.texture = tex
        for i = 0, FIG_COUNT - 1 do
            local x, y = (i % 21) * 48, (i // 21) * 48
            ioports.gpu.region = i
            ioports.gpu.minX = x
            ioports.gpu.minY = y
            ioports.gpu.maxX = x + 47
            ioports.gpu.maxY = y + 47
            ioports.gpu.hotX = x + 24
            ioports.gpu.hotY = y + 43
        end
    end
    ioports.gpu.texture = T_PROPS
    local k = 1
    for i = 0, PROP_COUNT - 1 do
        local x, y = PROPS[k], PROPS[k + 1]
        ioports.gpu.region = i
        ioports.gpu.minX = x
        ioports.gpu.minY = y
        ioports.gpu.maxX = x + PROPS[k + 2] - 1
        ioports.gpu.maxY = y + PROPS[k + 3] - 1
        ioports.gpu.hotX = PROPS[k + 4]
        ioports.gpu.hotY = PROPS[k + 5]
        GW[i + 1] = PROPS[k + 2]
        k = k + 6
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

-- the background, off pixels along, with the windmill at work (only background 0 has one)
function backdrop(k, off, t)
    blit(T_BACKS, off, k * 324, 640, 320, 0, 0)
    if k == 0 then prop(P_SAILS + (t // 5) % 24, MILL_X - off, MILL_Y) end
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
