--#title "RAIDERS"
--#version "8.1"
--#int
--#texture T_BLACK  "assets/figures_black.png"
--#texture T_WHITE  "assets/figures_white.png"
--#texture T_PROPS  "assets/props.png"
--#texture T_BACKS  "assets/backs.png"
--#texture T_WALL   "assets/backwall.png"
--#texture T_DECO    "assets/deco.png"
--#texture T_GROUND  "assets/ground.png"
--#tilemap GRID "assets/levels.csv"
--#tilemap LDATA "assets/level_data.csv"
--#tilemap PIECES "assets/pieces.csv"
--#tone tunes "music/raiders.tone"

-- RAIDERS: a puzzle of torches, water balloons and poor planning, for Vircon32.
-- Written for v32lua in integer mode (--#int): the simulation is whole numbers
-- only and uses no random numbers, so a level always plays out the same way.
--
--   src/test_cfg.lua   what `make check` changes to play a level by itself
--   src/art_data.lua   made by tools/gen_art.py: animation and sprite numbers
--   src/level_data.lua made by tools/levels.py: what a level consists of
--   src/levels.lua     reads one from ROM
--   src/text_data.lua  made by tools/strings.py: every text, in three languages
--   src/draw.lua       regions, text, sprites
--   src/ground.lua     the grid: digging, building, fire, and drawing the holes
--   src/path.lua       who can get where: floods over the ground, one for every goal
--   src/units.lua      raiders and rivals: walking, fighting, falling
--   src/orders.lua     the jobs: where they can be done, the crews, and the work
--   src/things.lua     catapults, slingers, kegs, boulders, balloons, effects
--   src/harpoon.lua    ropes shot across, and whoever hangs on them
--   src/dark.lua       halls without a light, and mobs with torches and pitchforks
--   src/flags.lua      the two flags: taken, dropped, brought home
--   src/castle.lua     the roofs, their guards, and the prisons
--   src/bats.lua       bats, for the look of it
--   src/endless.lua    the raid without an end
--   src/play.lua       one level: rules, cursor, HUD
--   src/screens.lua    title, level list, how to play, results
--   src/save.lua       stars on the memory card

--#include "src/test_cfg.lua"
--#include "src/art_data.lua"
system.wait()
--#include "src/level_data.lua"
--#include "src/levels.lua"
--#include "src/text_data.lua"
system.wait()
--#include "src/draw.lua"
--#include "src/ground.lua"
--#include "src/path.lua"
--#include "src/units.lua"
system.wait()
--#include "src/orders.lua"
--#include "src/things.lua"
--#include "src/harpoon.lua"
--#include "src/dark.lua"
--#include "src/flags.lua"
--#include "src/castle.lua"
--#include "src/bats.lua"
--#include "src/endless.lua"
--#include "src/play.lua"
system.wait()
--#include "src/save.lua"
--#include "src/screens.lua"

function init()
    draw_init(); breathe()
    ground_init(); breathe()
    path_init(); breathe()
    units_init(); breathe()
    orders_init(); breathe()
    things_init(); breathe()
    dark_init(); breathe()
    mob_init(); breathe()
    harpoons_init(); breathe()
    flags_init(); breathe()
    castle_init()
    save_load()
    system.wait()
    if TEST_LEVEL > 0 then
        test_run()
    elseif TEST_SHOW > 0 then
        begin_level(TEST_SHOW, 1, 0)
    else
        screen_go(SCR_TITLE)
    end
end

function game_loop()
    screen_frame()
end
