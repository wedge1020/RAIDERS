# RAIDERS

A puzzle of torches, water balloons and poor planning, for the Vircon32
console, written in Lua for v32lua. It is capture the flag: black stick
figures camp round a fire at your castle and keep watch on its roof, white
ones at theirs. Each side's flag flies from the roof of its castle. Bring the
white one home, and keep the black one.

96 levels on three pages, and 32 places for an endless raid on a fourth. The first page is for learning the ropes: every
order, every kind of place and every nuisance comes up once, on its own. The second mixes them, with company from both
sides. The third is for people who liked the second. Twelve of the 96 are twice as wide as the others.

## Playing

Nobody marches. Point at a spot, choose an order and press A: its crew comes
out of the camp, finds its own way there, does it and goes home. If there is
no way there they say so, and nothing is spent.

| Button | |
|---|---|
| D-pad | move the cursor (the view follows) |
| A | give the chosen order at the cursor, or set a catapult's range |
| B | call home the raider at the cursor |
| L, R | choose an order; the grey ones are passed over |
| X (hold) | hurry, up to three times as fast; when a lot is going on, with fewer pictures |
| Y (hold) | everything stops until you let go: the cursor flies, L and R go straight to one castle or the other, and you can give orders |
| START | pause: go on, start over, **show me how**, retreat |

| Order | Men | |
|---|---|---|
| Claim flag | 2 | sneak out for their flag, wherever it is, or ours if it is lying about nearer the cursor. If the one with the flag is lost the other goes back for it |
| Guard | 1 | stays there with three water balloons |
| Attack | 3 | go for the nearest rival, slinger or catapult crew, or up on their roof, two balloons each, then come home |
| Slinger | 1 | stays there and shoots balloons at the nearest rival within 25 cells: flat if he can, over the top if he must |
| Shield | 1 | stays there, shield in front or overhead, whichever balloon or rock lands first. One thing at a time: one in front and one from above together get him, and so do two rivals. He shoves off slingers and catapult crews he walks up to |
| Hook | 1 | throws a hook up a wall and climbs, or hooks the edge and goes down: the same order, up to 18 cells. The rope stays, for anybody |
| Ladder | 2 | carried between them; laid over a gap or raised at a wall (14 cells at most). Pointing at a gap, or at either edge of it, lays it across. It stays, and it burns |
| Dig | 3 | one picks a tunnel through earth, one carries what falls to a heap, one takes it home, where it is stones. Our own walls can be dug up again too |
| Auger | 1 | twists a hole through the floor, up to 8 cells deep, and falls through |
| Wall | 2 | four cells of wall for four stones. Rivals have to hack through it |
| Torch | 1 | sets fire to wood, to a keg or to a harpoon's rope, and runs; or lights the lamp in a dark hall |
| Harpoon | 1 | shoots a rope across, up to 44 cells and no steeper than one up in one along. Point at the wall or the edge it is to bite into; a dotted line shows where he will shoot from |
| Mob | 4 | march there together with torches and pitchforks, burn what is wooden there, and go home. Three at home at least, one mob at a time |

Guards, slingers and shields stay until they are called home; a slingshot or
a shield that comes home can go out again, and a guard comes out with three
balloons again.

**Dark halls.** Nobody of yours goes into one until its lamp is lit: by a torch, or by a mob on its way
past. They can always find the way out. Rivals live there and need no light; all you see of them is a pair
of eyes, and nobody slings at what he cannot see. Some lamps have rivals who mind, and put them out again when they
come by.

**Mobs.** Nobody stands up to one, however many balloons he has: guards, slingers and catapult crews drop everything and
run home, and so do yours when theirs comes. Only a shield stops a mob. Slingers do from afar: a mob of
less than three goes home. Two mobs that meet soak each other.

**Harpoons.** The point goes into earth or wood, never into stone, and the rope
stays, for anybody of either side. Whoever crosses it goes hand over hand and
has no hand free: he cannot throw or hold a shield, and one balloon knocks him
off. He lets go by himself where that is a short way and no more than 11 cells
deep. Two men with a ladder do not cross. A torch at its post (or at the wall,
if there is a floor) burns it, and it falls when the ground at either end goes.
Bats come and look at whoever hangs there, and he stops to wave them away.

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
they are home, in every level. In the easier levels freed rivals have had enough.
In many of the others, and in the endless raid, they sit down at their
fire for a moment and then march again. Some levels begin with
prisoners tied up already.

**The clock.** Only the first page has one. Later levels show how long it has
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

32 places, no clock, all of them open. Every white flag brought home counts one. Then their
castle puts up another, all prisoners on both sides go free, one more raider
joins you with a present (a ladder, a slingshot, a hook, a harpoon ...), and there is one
more of them, a little quicker and with a little more gear: whatever you can order they
can do too, except that each of them works alone. Where there is no way across
at first, they make one if you do not. It is over when they
get your flag, or when all of you are tied up. The best count of each place is
kept on the memory card.

22 of the places are **twice as wide** as a level, and in ten of them castles have three, four or
five floors that people live and fight on: ladders inside, windows to get in by with a hook or a
harpoon, now and then a cellar. The strip at the top shows all of it, with the part in view marked:
red dots are yours, white ones theirs, and the two little squares the flags. It fades when the cursor
is behind it.

## Free play

X instead of A on the map plays a level with every order, as often as you
like, and no clock. It earns no stars.

## Everything else

L and R turn the pages of the map. The first three levels of a page are always
open; after that, two past the last one won. (On the title screen: up, up, down, down, left,
right, left, right, B, A, START. A trumpet, and all of them are open until you switch off.
Stars are earned as ever.)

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
| `src/dark.lua` | dark halls and their lamps, and the mobs |
| `src/harpoon.lua` | the ropes shot across, who hangs on them, and the bats that mind |
| `src/castle.lua` | the roofs, the duels up there, and the prisons |
| `tools/levels.py` | the levels and a solution for each: **edit this to change or add levels** |
| `tools/strings.py` | every text, in English, Spanish and French: **edit this to change the wording** (level texts keep their English in `levels.py`), then `make art`; a text too wide for its place stops the build |
| `tools/figures.py` | the stick figures: a small skeleton, 50 animations a side |
| `tools/gen_art.py`, `strokefont.py` | paints every texture and the lettering, and works out which pieces of them each level is made of |
| `music/raiders.tone` | nineteen tunes (sixteen for the levels) and the noises, for V32SYNTH |

- **Integers, no  random numbers.** The  simulation always plays  out the
  same way, so a solution can be a list of "at this tick, this order, here",
  and the pause menu can show it.

- **Everybody walks  downhill.** For every  order the ground  is flooded from
  its spot, a few cells a tick  (`src/path.lua`), and each raider steps to the
  neighbour that is nearer. Ropes, ladders, drops and catapults are just more
  neighbours, and when the ground changes the floods run again.

- **All levels share their ground.** Earth, stone, wood and castle walls are
  sheets as big as a level (a wide one begins them again half way), and a level is a list of the pieces it shows of
  them (`assets/pieces.csv`, some forty a level, and up to four hundred in a wide
  one, which draws only those in view). When a level starts each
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

- **A frame is enough.** The ground of a level is read a few rows a frame, so
  that the music goes on; what could be asked of everybody on the field is asked
  only when it matters (`roll_call`, `on_edge`, `look_over`). A picture that would
  not fit into what is left of a frame is drawn in the next one, whole: a frame
  late, but it does not flicker. When `X` is held and ticks and
  picture do not fit into one frame, up to two frames out of three are ticks only.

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
`kit` (what rivals carry, in turn), `spots` (where one with a tool puts it to
use; for an endless place `spots(l, harpoon=[(column, row)], ...)`) and `chase` (how many come after us). Then `make art &&
make && tools/check.py N`. Always do `make art` after changing the ground: it is
what updates the pieces. A wide endless place is a `wide(...)`, 256 columns instead of 128: `castle(l, right, a, b, floors, top)`
builds one of several floors on the left, or its mirror image on the right, `house` one that is nobody's, `Side(l, 0).rungs(c, r0, r1)`
puts a ladder in, `stretch` and `twice` make a wide place of a narrow one, and `plan` writes the usual solution. `PLACES` says which
ones are in the game, and in what order. There is room for 36 wide ones on the texture with the little plans. `l.hall(c0, r0, c1, r1, c, r, minded)` makes a box of
cells dark, with its lamp over the floor `r` at column `c`; the kit `mob` is four rivals at once. `bats` says how many hang about indoors. Every new level
has a place in `TRAINING`, `MEDIUM` or `HARD`, 32 to a page of the map. `l.id` is the number by which the
memory card knows it: levels can change places, and the stars go with them. An
endless one is a `place(...)`, comes after all of them, and counts in `NPLACE`.
