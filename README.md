# RAIDERS

A puzzle of torches, water balloons and poor planning, for the Vircon32
console, written in Lua for v32lua. It is capture the flag: black stick
figures camp round a fire at your castle and keep watch on its roof, white
ones at theirs. Each side's flag flies from the roof of its castle. Bring the
white one home, and keep the black one.

64 levels on two pages, and an endless raid. In the second half of the first
page the rivals bring gear of their own, and there is often a second front on
another floor. The second page is the long way round: bigger raids, more
floors, dungeons to empty, and no clock.

**[Play it in your browser](https://wedge1020.github.io/RAIDERS/)**, with nothing to install.

[![RAIDERS](docs/screenshots/title.png)](https://wedge1020.github.io/RAIDERS/)

| | |
|---|---|
| ![Raiders climb a wall between the two castles](docs/screenshots/fort.png) | ![A raider flies from a catapult over the moat](docs/screenshots/catapult.png) |
| Hold the Fort: over the wall, all of them at once | Burning Bridges: the quick way across |
| ![Freed prisoners run through a dungeon](docs/screenshots/dungeon.png) | ![Fights on two floors](docs/screenshots/fronts.png) |
| The Dungeon: everybody out | The Whole Orchestra: trouble on two floors |
| ![Rivals guard the roof of their keep](docs/screenshots/keep.png) | ![The map, with the stars won so far](docs/screenshots/map.png) |
| The Handle Is Inside: and so are they | The map: 64 levels, up to three stars each |

## Playing

Nobody marches. Point at a spot, choose an order and press A: its crew comes
out of the camp, finds its own way there, does it and goes home. If there is
no way there they say so, and nothing is spent.

| Button | |
|---|---|
| D-pad | move the cursor (the view follows) |
| A | give the chosen order at the cursor, or set a catapult's range |
| B | call home the raider at the cursor |
| L, R | choose an order |
| X (hold) | hurry, three times as fast |
| Y | freeze; you can still look round and give orders |
| START | pause: go on, start over, **show me how**, retreat |

| Order | Men | |
|---|---|---|
| Claim flag | 2 | sneak out for their flag, wherever it is, or ours if it is lying about nearer the cursor. If the one with the flag is lost the other goes back for it |
| Guard | 1 | stays there with three water balloons |
| Attack | 3 | go for the nearest rival, slinger or catapult crew, or up on their roof, two balloons each, then come home |
| Slinger | 1 | stays there and shoots balloons at the nearest rival within 25 cells: flat if he can, over the top if he must |
| Shield | 1 | stays there, shield in front or overhead, whichever balloon or rock lands first. One thing at a time: one in front and one from above together get him, and so do two rivals. He shoves off slingers and catapult crews he walks up to |
| Hook | 1 | throws a hook up a wall and climbs, or hooks the edge and goes down: the same order, up to 18 cells. The rope stays, for anybody |
| Ladder | 2 | carried between them; laid over a gap or raised at a wall (14 cells at most). It stays, and it burns |
| Dig | 3 | one picks a tunnel through earth, one carries what falls to a heap, one takes it home, where it is stones. Our own walls can be dug up again too |
| Auger | 1 | twists a hole through the floor, up to 8 cells deep, and falls through |
| Wall | 2 | four cells of wall for four stones. Rivals have to hack through it |
| Torch | 1 | sets fire to wood, or to a keg, and runs |

Guards, slingers and shields stay until they are called home; a slingshot or
a shield that comes home can go out again, and a guard comes out with three
balloons again.

**The chase.** In many levels some of the rivals at their fire do not march,
but come out with two balloons each as soon as your man leaves with their
flag. A running figure at the edge of the screen is one of them, out of view.
Leave a guard or two on the way.

**Who goes.** An order is taken by whoever is nearest, out of the men at home
and those who are walking home with nothing left to do. One who has thrown
balloons has to go in for more before he can guard or attack again. Ladders
are kept at home: two men carry one out, or, with only one at home, he brings
it alone and the nearest man helps to put it up.

**On the quiet.** A claim is a leapfrog. The man in the lead dashes ahead,
drops flat and looks round with his binoculars while the other lies and waits
for a sign. When nobody is about he beckons; the other runs up, past him, and
is the lead from there on. Flat on the ground they are not seen, and balloons
shot level go over them. Once they have the flag they both run for it.

**Pace.** Whoever is given a task runs to it. The two who carry the stones
walk, two with a ladder trot, and going home empty-handed is a stroll.

**Fights.** Two men in range stop and throw, one balloon each at a time. The
balloons burst against each other until one side has run out, and the last
one gets him wet. Whoever had more walks on with the rest; with as many each,
both are soaked. The balloons over a head are how many he has, if it is more
than one.

**The roofs.** Whoever wants a flag goes in at the castle door and comes out
on the roof, where every guard has to be beaten, one after the other. A
guard up there has one balloon. Theirs are part of the level; yours are the
lookouts, a third of whoever is at home, up to four.

**Prisoners.** Anybody soaked, splashed, squashed or dropped is tied up with
rope and sits by the stake past the camp fire at the other side's castle, or
in a dungeon. Whoever of his own side comes by stops and unties the lot. That
takes two seconds, the bar over him shows how far he is, and soaking him stops
it: so keep an eye on your stake, and on whoever is busy at theirs. It is the
same for both sides, and taking a flag frees nobody. A claim crew comes by on
its way to the castle; the one who runs with the flag does not stop. For a
dungeon, or when there is no time to lose, send a guard to the stake: he unties
whoever is there, and later whoever is brought. The freed have no balloons:
they run home and leave flags and fights alone. If all of your raiders are
prisoners at once, you have lost.

**Back again.** Your own men who are freed can be sent out again as soon as
they are home, in every level. On the first page freed rivals have had enough.
On most of the second page, and in the endless raid, they sit down at their
fire for a moment and then march again. Some of those levels begin with
prisoners tied up already.

**The clock.** Levels 1 to 32 have one. Later ones only show how long it has
been.

**The flags.** A flag is heavy, so whoever carries one is a little slower
than whoever is after him. If he is lost the flag stays where he fell, and
whoever gets there first picks it up: a thief runs on with it, an owner
carries it back to its castle, and either can be stopped on the way. In one
level your flag stands on a roof that can be climbed.

Drops of up to 11 cells are fine. Catapults throw anybody whose way leads
over them, rivals included. Standing by a lever pulls it.

Winning is  one star. The  other two are for  how many raiders  were not
lost.

## The endless raid

Four places, no clock. Every white flag brought home counts one. Then their
castle puts up another, all prisoners on both sides go free, one more raider
joins you with a present (a ladder, a slingshot, a hook ...), and there is one
more of them, a little quicker and with a little more gear. It is over when they
get your flag, or when all of you are tied up. The best count of each place is
kept on the memory card.

## Free play

X instead of A on the map plays a level with every order, as often as you
like, and no clock. It earns no stars.

## Everything else

L and R turn the pages of the map. The first three levels of a page are always
open; after that, two past the last one won.

The title menu's last line changes the language: English,  Spanish or
French. Stars, records and the language are kept on  the memory card, only if it is
blank or already belongs to RAIDERS.

## Building

The basic build process (what most will do to build the CART):

```
	make clean  # clear out build byproducts
    make        # bin/RAIDERS.v32 and optionally bin/RAIDERSOpt.v32, bin/RAIDERS.v32z
```

v32opt needs about three minutes. `make bin/RAIDERS.v32` builds just the plain
cartridge, in seconds.

Where `v32pack` (it comes with v32sim) is installed as well, `bin/RAIDERS.v32z`
is made from `bin/RAIDERSOpt.v32`: the same cartridge compressed, 2 MB instead
of 31, for v32emu and v32sim. The stock emulator does not take it. Long sounds
would become Ogg Vorbis (`PACKFLAGS=--lossy=vorbis`), but RAIDERS has none: its
music is played by V32SYNTH from short waves, so nothing is lost.

The web page is `web/index.html`. A push to `main` that changes it, its two
pictures or `bin/RAIDERS.v32z` publishes it again (`.github/workflows/pages.yml`).
It plays that file as it is committed, so after a change to the game: `make`,
then commit `bin/RAIDERS.v32z` too. It is the only thing in `bin/` that git keeps.

Most will  not need to continue  to these following steps.  They are more
for testing, and management of assets.

To perform some tests:

```
    make check  # plays every level's solution in v32sim;  each must  win
	            # with three stars; then the rules of flags, fights and orders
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
carts, and level numbers pick levels.  `tools/trace.py 18 out.png` plays a
level's solution, prints what everybody did and when, and draws the paths
over a plan of the level: the way to tune one.

## How it is made

| | |
|---|---|
| `RAIDERS.lua`, `src/` | the game; the top of `RAIDERS.lua` says what each file does |
| `src/endless.lua` | the endless raid |
| `src/bats.lua` | bats. They live indoors, leave when somebody walks by, and play no part in anything |
| `src/castle.lua` | the roofs, the duels up there, and the prisons |
| `tools/levels.py` | the levels and a solution for each: **edit this to change or add levels** |
| `tools/strings.py` | every text, in English, Spanish and French: **edit this to change the wording** (level texts keep their English in `levels.py`), then `make art`; a text too wide for its place stops the build |
| `tools/figures.py` | the stick figures: a small skeleton, 47 animations a side |
| `tools/gen_art.py`, `strokefont.py` | paints every texture and the lettering, and works out which pieces of them each level is made of |
| `music/raiders.tone` | fifteen tunes and the noises, for V32SYNTH |

- **Integers, no  random numbers.** The  simulation always plays  out the
  same way, so a solution can be a list of "at this tick, this order, here",
  and the pause menu can show it.

- **Everybody walks  downhill.** For every  order the ground  is flooded from
  its spot, a few cells a tick  (`src/path.lua`), and each raider steps to the
  neighbour that is nearer. Ropes, ladders, drops and catapults are just more
  neighbours, and when the ground changes the floods run again.

- **All levels share their ground.** Earth, stone, wood and castle walls are
  sheets as big as the world, and a level is a list of the pieces it shows of
  them (`assets/pieces.csv`, about forty a level). When a level starts each
  piece becomes a GPU region, with its hot spot where the world begins; after
  that, drawing one is a region number and a draw. A new level costs no
  texture, only its little picture for the map.

- **Level data stays in ROM.** `assets/level_data.csv` is one long row of
  numbers, read when a level starts (`src/levels.lua`). As a Lua table it was a
  third of the program, and most of v32opt's work.

- **Digging  without  drawing  on  textures.** Cells that  are gone are
  painted over with  the earth, the sky or the  castle wall behind  them, as
  runs kept  per row and  made again only when a row changes
  (`src/ground.lua`).

- **No memory is  used while playing.** Everything comes  from pools made
  at the start; there is no collector. Starting a level takes a few hundred
  words for its data.

### Adding a level

Add  a `level(...)`  to `tools/levels.py`:  draw the  ground with  `box`,
`ramp`, `room` (castle interior) and `teeth`, add things with `catapult`,
`archer` (a slinger), `keg`, `lobber`  and `lever`, and give it a  `sol`. For a second
front there are `home2` (another door of ours; a crew uses the nearer one),
`sally` and `sally2` (where rivals come from), `post` (where our flag
stands, if it is to be walked to), `roof` and `kroof` (a castle that is not
drawn as a front needs a roof), `guards` (men on theirs),
`kit` (what rivals carry, in turn), `spots` (where one with a rope, ladder or
torch puts it to use) and `chase` (how many come after us). Then `make art &&
make && tools/check.py N`. Always do `make art` after changing the ground: it is
what updates the pieces. `bats` says how many hang about indoors. Every new level
counts in `NLEV` in `src/save.lua`, and 32 of them make a page of the map.
