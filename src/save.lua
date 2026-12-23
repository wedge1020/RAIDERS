-- save.lua: stars on the memory card: a mark word, then one word per level

SAVE_MARK = 7234611
NLEV = 15
STARS = {}

function card_ours()                           -- never touch another game's card
    if not ioports.mem.connected then return false end
    local w = memcard.load(0)
    if type(w) ~= "number" then return false end
    return w == SAVE_MARK
end

function card_blank()
    for i = -24, 0 do
        local w = memcard.load(i)
        if type(w) ~= "number" or w ~= 0 then return false end
    end
    return true
end

function save_load()
    for i = 1, NLEV do STARS[i] = 0 end
    if card_ours() then
        for i = 1, NLEV do
            local s = memcard.load(i)
            if type(s) == "number" and s > 0 and s < 4 then STARS[i] = s end
        end
    end
end

function save_stars(n, s)
    if s <= STARS[n] then return end
    STARS[n] = s
    if not ioports.mem.connected then return end
    if not card_ours() then
        if not card_blank() then return end
        memcard.title("RAIDERS")
        memcard.save(SAVE_MARK, 0)
        for i = 1, NLEV do memcard.save(STARS[i], i) end
    end
    memcard.save(s, n)
end
