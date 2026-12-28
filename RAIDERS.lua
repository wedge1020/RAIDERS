--#title "RAIDERS"
--#version "4.0"
--#int
--#texture T_BLACK  "assets/figures_black.png"
--#texture T_WHITE  "assets/figures_white.png"
--#texture T_PROPS  "assets/props.png"
--#texture T_BACKS  "assets/backs.png"
--#texture T_WALL   "assets/backwall.png"
--#texture T_LEV1   "assets/levels1.png"
--#texture T_LEV2   "assets/levels2.png"
--#texture T_LEV3   "assets/levels3.png"
--#texture T_LEV4   "assets/levels4.png"
--#texture T_LEV5   "assets/levels5.png"
--#texture T_LEV6    "assets/levels6.png"
--#texture T_LEV7    "assets/levels7.png"
--#texture T_LEV8    "assets/levels8.png"
--#texture T_LEV9    "assets/levels9.png"
--#texture T_LEV10   "assets/levels10.png"
--#texture T_LEV11   "assets/levels11.png"
--#texture T_LEV12   "assets/levels12.png"
--#texture T_LEV13   "assets/levels13.png"
--#texture T_LEV14   "assets/levels14.png"
--#texture T_LEV15   "assets/levels15.png"
--#texture T_LEV16   "assets/levels16.png"
--#texture T_LEV17   "assets/levels17.png"
--#texture T_LEV18   "assets/levels18.png"
--#texture T_LEV19   "assets/levels19.png"
--#texture T_LEV20   "assets/levels20.png"
--#texture T_LEV21   "assets/levels21.png"
--#texture T_LEV22   "assets/levels22.png"
--#texture T_LEV23   "assets/levels23.png"
--#tilemap GRID "assets/levels.csv"
--#tone tunes "music/raiders.tone"

-- RAIDERS: a puzzle of torches, water balloons and poor planning, for Vircon32.
-- Written for v32lua in integer mode (--#int): the simulation is whole numbers
-- only and uses no random numbers, so a level always plays out the same way.
--
--   src/test_cfg.lua   what `make check` changes to play a level by itself
--   src/art_data.lua   made by tools/gen_art.py: animation and sprite numbers
--   src/level_data.lua made by tools/levels.py: the levels and their solutions
--   src/text_data.lua  made by tools/strings.py: every text, in three languages
--   src/draw.lua       regions, text, sprites
--   src/ground.lua     the grid: digging, building, fire, and drawing the holes
--   src/path.lua       who can get where: floods over the ground, one for every goal
--   src/units.lua      raiders and rivals: walking, fighting, falling
--   src/orders.lua     the jobs: where they can be done, the crews, and the work
--   src/things.lua     catapults, slingers, kegs, boulders, balloons, effects
--   src/flags.lua      the two flags: taken, dropped, brought home
--   src/castle.lua     the roofs, their guards, and the prisons
--   src/endless.lua    the raid without an end
--   src/play.lua       one level: rules, cursor, HUD
--   src/screens.lua    title, level list, how to play, results
--   src/save.lua       stars on the memory card

--#include "src/test_cfg.lua"
--#include "src/art_data.lua"
--#include "src/level_data.lua"
--#include "src/text_data.lua"
--#include "src/draw.lua"
--#include "src/ground.lua"
--#include "src/path.lua"
--#include "src/units.lua"
--#include "src/orders.lua"
--#include "src/things.lua"
--#include "src/flags.lua"
--#include "src/castle.lua"
--#include "src/endless.lua"
--#include "src/play.lua"
--#include "src/save.lua"
--#include "src/screens.lua"

function init()
    draw_init()
    ground_init()
    path_init()
    units_init()
    orders_init()
    things_init()
    flags_init()
    castle_init()
    save_load()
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
