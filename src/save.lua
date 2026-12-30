-- save.lua: the memory card: a mark word, one word per level for its stars, the language, and
-- the best of the endless raid.  A card from before there were 64 levels has zeros there

function set_language(n)                       -- 0 English, 1 Spanish, 2 French
    lang = n
    TX = TEXTS[n + 1]
end

SAVE_MARK = 7234611
NLEV = 96                       -- the endless raid's places come after them in LEVELS
NPART = 32                      -- levels on one page of the map
NPLACE = 32                     -- the endless places: the fourth page
BEST_SLOT = 65                  -- and one word more for each of those
                               -- (the levels from 65 on come after them: the first free word is 130 when there are 96)
LANG_SLOT = 16                  -- the first fifteen levels came before the language did

function slot(n)                               -- the word that keeps the stars of level n: levels change places, their stars go with them
    n = STAR_ID[n]
    if n < LANG_SLOT then return n end
    if n > 64 then return n + 33 end
    return n + 1
end
STARS, BEST = {}, {}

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
    for i = 1, NPLACE do BEST[i] = 0 end
    set_language(0)
    if card_ours() then
        local l = memcard.load(LANG_SLOT)
        if type(l) == "number" and (l == 1 or l == 2) then set_language(l) end
        for i = 1, NLEV do
            local s = memcard.load(slot(i))
            if type(s) == "number" and s > 0 and s < 4 then STARS[i] = s end
        end
        for i = 1, NPLACE do
            local s = memcard.load(BEST_SLOT + i)
            if type(s) == "number" and s > 0 and s < 10000 then BEST[i] = s end
        end
    end
end

function card_ready()                          -- ours, or blank and now ours
    if not ioports.mem.connected then return false end
    if card_ours() then return true end
    if not card_blank() then return false end
    memcard.title("RAIDERS")
    memcard.save(SAVE_MARK, 0)
    for i = 1, NLEV do memcard.save(STARS[i], slot(i)) end
    memcard.save(lang, LANG_SLOT)
    for i = 1, NPLACE do memcard.save(BEST[i], BEST_SLOT + i) end
    return true
end

function save_stars(n, s)
    if s <= STARS[n] then return end
    STARS[n] = s
    if card_ready() then memcard.save(s, slot(n)) end
end

function save_best(n, s)                       -- flags brought home in place n of the endless raid
    if s <= BEST[n] then return end
    BEST[n] = s
    if card_ready() then memcard.save(s, BEST_SLOT + n) end
end

function save_language()
    if card_ready() then memcard.save(lang, LANG_SLOT) end
end
