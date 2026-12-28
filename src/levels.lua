-- levels.lua: reads a level from ROM.  LDATA is one long row of numbers, cut into lines of 16: first
-- where each level begins, then the levels.  level_data.lua knows what follows what
ld_at = 0

function next_number()
    local p = ld_at
    ld_at = p + 1
    return tilemap.get(LDATA, p % 16, p // 16)
end

function next_list()                           -- how many, and then those
    local t = {}
    for i = 1, next_number() do t[i] = next_number() end
    return t
end

function level_read(n)                         -- a few hundred words, only when a level starts
    ld_at = n - 1
    ld_at = next_number()
    local l = {}
    level_fields(l)
    return l
end

function level_song(n)
    ld_at = n - 1
    ld_at = next_number() + 1
    return next_number()
end
