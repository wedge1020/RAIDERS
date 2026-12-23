# RAIDERS

A  puzzle of  torches, pitchforks  and  poor planning,  for the  Vircon32
console, written in  Lua for v32lua. It is capture  the flag: black stick
figures march  out of your  castle to fetch the  white flag and  bring it
home. White  ones would like  your black  flag. Nobody takes  orders, but
they do take jobs.

15 levels.  Three of them  (6, 10 and 14)  are played inside  castles cut
open.

## Playing

| Button | |
|---|---|
| D-pad | move the cursor (the view follows) |
| A | give the chosen job to the raider in the brackets, or set a catapult's range |
| B | jump to the next raider |
| L, R | choose a job |
| X (hold) | hurry, three times as fast |
| Y | freeze; you can still look round and give jobs |
| START | pause: go on, start over, **show me how**, retreat |

Raiders walk  until something stops them:  they step up one  cell (8 px),
turn round at a wall, fall off edges,  and get dizzy after a fall of more
than 11 cells.

**The flags.**  The first raider to  reach the white castle's  door takes
its flag and  turns for home; the  rest turn round with him.  Bring it to
your door (or, where  there is no way back up, to  your other black door)
and you win. Rivals do the same with yours, and you lose. If a carrier is
lost the flag stays where he fell.  Whoever gets there first picks it up:
a thief  runs on with  it, an  owner carries it  back to its  castle, and
either can be stopped on the way. One lost in a moat drifts to the nearer
bank. The rope at the bottom right shows which flag is further from home.

Winning is  one star. The  other two are for  how many raiders  are still
standing.

| Job | |
|---|---|
| Climb | goes up every wall, for good |
| Rappel | hooks the edge and ropes down any drop, for good |
| Shield | stands still, stops arrows, turns everybody round. Again: at ease (free) |
| Ladder | carried until it is needed: laid over the next gap, or raised at the next wall (14 cells at most). It stays, and everybody can use it both ways, rivals too |
| Bash | tunnels at the next earth wall he meets |
| Auger | twists a hole through the floor where he stands, up to 8 cells deep; it opens when he is through |
| Torch | sets fire to the next wood he meets, even underfoot: palisades, hatches, bridges, ladders. Or a keg. One fire each |
| Pitchfork | wins three arguments with rivals, archers or catapult crews |

A  raider has  one pair  of  hands: a  torch,  a pitchfork  or a  ladder,
whichever he  got last. Catapults  throw whoever walks onto  them. Levers
lift a portcullis. Boulders and kegs dig.

The title menu's third line changes the language: English,  Spanish or
French.

Stars and the language are kept on  the memory card, only if it is blank
or already belongs to RAIDERS.

## Building

The basic build process (what most will do to build the CART):

```
	make clean  # clear out build byproducts
    make        # bin/RAIDERS.v32 and optionally bin/RAIDERSOpt.v32
```

Most will  not need to continue  to these following steps.  They are more
for testing, and management of assets.

To perform some tests:

```
    make check  # plays every level's solution in v32sim;  each must  win
	            # with three stars; then the flag rules
```

To regenerate game assets:

```
    make art    # generate texture assets
	make levels # generate level data
	make music  # generate sound assets
```

Needs  v32lua  (`--#int`,  `--#tone`), packrom  and  png2vircon;  v32opt,
v32sim and  Python 3 with  cairocffi for the rest.  `make ASSEMBLE=v32as`
uses v32as. For `make check` set  `BIOS=` to a StandardBios.v32 if v32sim
does not find  one by itself. `tools/check.py --plain`  checks that doing
nothing  never earns  more than  one star,  `--opt` checks  the optimised
carts, and level numbers pick levels.

## How it is made

| | |
|---|---|
| `RAIDERS.lua`, `src/` | the game; the top of `RAIDERS.lua` says what each file does |
| `tools/levels.py` | the levels and a solution for each: **edit this to change or add levels** |
| `tools/strings.py` | every text, in English, Spanish and French: **edit this to change the wording** (level texts keep their English in `levels.py`), then `make art`; a text too wide for its place stops the build |
| `tools/figures.py` | the stick figures: a small skeleton, 26 animations, 250 frames a side |
| `tools/gen_art.py`, `strokefont.py` | paints every texture, the levels included, and the lettering |
| `music/raiders.tone` | seven tunes and the noises, for V32SYNTH |

- **Integers, no  random numbers.** The  simulation always plays  out the
  same way, so a solution can be a list of "when raider 3 passes x = 440,
  give him a shield", and the pause menu can show it.

- **Digging  without  drawing  on  textures.** A  level  is  one  painted
  picture. Cells that  are gone are painted over with  the earth, the sky
  or the  castle wall behind  them, as runs kept  per row and  made again
  only when a row changes (`src/ground.lua`).

- **No memory is  used while playing.** Everything comes  from pools made
  at the start; there is no collector.

### Adding a level

Add  a `level(...)`  to `tools/levels.py`:  draw the  ground with  `box`,
`ramp`, `room` (castle interior) and `teeth`, add things with `catapult`,
`archer`, `keg`,  `lobber` and `lever`, and  give it a `sol`.  Then `make
art &&  make &&  tools/check.py N`.  A multiple of  three levels  fills a
texture: level 16 needs a  `T_LEV6` line in `RAIDERS.lua` after `T_LEV5`,
`levels6` in  the Makefile's  `PNGS`, and  `NLEV` in  `src/save.lua`; the
level list on screen has room for 15.
