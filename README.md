# RAIDERS

A puzzle of torches, pitchforks and poor planning, for the Vircon32 console, written in Lua
for v32lua. Black stick figures march out of your castle. White ones live in the castle you
want. Nobody listens to you, but they do take jobs.

15 levels. Three of them (6, 10 and 14) are played inside castles cut open.

## Playing

| Button | |
|---|---|
| D-pad | move the cursor (the view follows) |
| A | give the chosen job to the raider in the brackets, or set a catapult's range |
| B | jump to the next raider |
| L, R | choose a job |
| X (hold) | hurry, three times as fast |
| Y | freeze; you can still look round and give jobs |
| START | pause: go on, start over or finish, **show me how**, retreat |

Raiders walk until something stops them: they step up one cell (8 px), turn round at a wall,
fall off edges, and get dizzy after a fall of more than 11 cells. Get enough of them into the
white castle (or its strongroom) before too many rivals get into yours. The rope at the bottom
right shows who is winning. One star is the quota; three stars need the "gold" count.

| Job | |
|---|---|
| Climb | goes up every wall, for good |
| Brolly | falls gently, for good |
| Shield | stands still, stops arrows, turns everybody round. Again: at ease (free) |
| Build | ten steps up and forward, at once |
| Bash | tunnels at the next earth wall he meets |
| Dig | straight down, at once |
| Torch | burns wood he meets or walks on: palisades, hatches, bridges, *your* planks. Lights kegs |
| Pitchfork | wins three arguments with rivals, archers or catapult crews |

A raider has one pair of hands: a torch replaces a pitchfork, and the other way round.
Catapults throw whoever walks onto them. Levers lift a portcullis. Boulders and kegs dig.

Stars are kept on the memory card, only if it is blank or already belongs to RAIDERS.

## Building

    make            bin/RAIDERS.v32, and bin/RAIDERSOpt.v32 if v32opt is there (it takes a minute or so)
    make check      plays every level's solution in v32sim; each must win with its gold count
    make art levels make both sets of generated files again

Needs v32lua (`--#int`, `--#tone`), packrom and png2vircon; v32opt, v32sim and Python 3 with
cairocffi for the rest. `make ASSEMBLE=v32as` uses v32as. For `make check` set `BIOS=` to a
StandardBios.v32 if v32sim does not find one by itself. `tools/check.py --plain` checks that no
level wins with nothing done, `--opt` checks the optimised carts, and level numbers pick levels.

## How it is made

| | |
|---|---|
| `RAIDERS.lua`, `src/` | the game; the top of `RAIDERS.lua` says what each file does |
| `tools/levels.py` | the levels and a solution for each: **edit this to change or add levels** |
| `tools/figures.py` | the stick figures: a small skeleton, 23 animations, 220 frames a side |
| `tools/gen_art.py`, `strokefont.py` | paints every texture, the levels included, and the lettering |
| `music/raiders.tone` | seven tunes and the noises, for V32SYNTH |

- **Integers, no random numbers.** The simulation always plays out the same way, so a solution can
  be a list of "when raider 3 passes x = 440, give him a shield", and the pause menu can show it.
- **Digging without drawing on textures.** A level is one painted picture. Cells that are gone are
  painted over with the earth, the sky or the castle wall behind them, as runs kept per row and
  made again only when a row changes (`src/ground.lua`).
- **No memory is used while playing.** Everything comes from pools made at the start; there is no
  collector.

### Adding a level

Add a `level(...)` to `tools/levels.py`: draw the ground with `box`, `ramp`, `room` (castle
interior) and `teeth`, add things with `catapult`, `archer`, `keg`, `lobber` and `lever`, and give
it a `sol`. Then `make art && make && tools/check.py N`. A multiple of three levels fills a texture:
level 16 needs a `T_LEV6` line in `RAIDERS.lua` after `T_LEV5`, `levels6` in the Makefile's
`PNGS`, and `NLEV` in `src/save.lua`; the level list on screen has room for 15.
