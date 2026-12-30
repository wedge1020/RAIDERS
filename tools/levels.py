#!/usr/bin/env python3
"""Every level of RAIDERS, as data.

A level is a grid of 128 x 40 cells of 8 px (1024 x 320 px), a wide one of 256 x 40.  Cell kinds:
  +10 inside a castle: its back wall shows where earth or wood is gone
  +20 (only in levels.csv) somebody can stand on it: a node of src/path.lua
  0 air   1 earth (dig, bash, blast, boulder)   2 stone (nothing hurts it)
  3 wood (burns)   4 a ladder laid flat (burns)   5 moat (splash)

`make levels` writes assets/levels.csv (all grids, one under the other),
assets/level_data.csv (all the rest) and src/level_data.lua, which reads that.  gen_art.py works out each level's pieces from
the same grids: run `make art` after changing one.

Solutions: every level carries one, played by SHOW ME HOW in the pause menu and
by `make check`, which proves in v32sim that the level can be won.  A step is
  (job, x, y, not_before_tick [, men])        -200: 200 ticks after all before it is done
"give this order with the cursor at x, y", as soon as there are `men` in the camp
(the whole crew if left out); one that is refused is tried again a second later. Or
  ("aim", catapult, range, tick)       ("recall", x, y, tick)
"""
import os, sys
import strings
W, H = 128, 40                 # W: of a level that is not wide; else its own l.W
AIR, EARTH, STONE, WOOD, PLANK, MOAT = range(6)
LADDER = 6                     # only a house's own, see rungs(); as in src/ground.lua
CREW = [2, 1, 3, 1, 1, 1, 2, 3, 1, 2, 1, 1, 4]                # as in src/orders.lua
JOBS = ["claim", "guard", "attack", "bow", "shield", "rope", "ladder", "dig", "auger", "wall", "torch", "harpoon", "mob"]
KITS = dict(none=0, balloons=1, shield=2, both=3, rope=4, torch=5, ladder=6, harpoon=7, auger=8, bow=9, guard=10, dig=11, wall=12, mob=13)      # what rivals bring
def front(y):                          # heights of a castle front whose door is at y: middle tower, side towers, wall between
    top = max(50, min(118, y - 62)); return top, max(46, top - 22), max(46, top - 48)
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def stands(g, c, r):                   # a floor with three cells of air over it: node_calc() in src/path.lua, for a level nobody has touched
    return 0 < c < len(g[0]) - 1 and r > 2 and (0 < g[r][c] < MOAT or LADDER in (g[r][c], g[r - 1][c])) and not any(g[r - k][c] not in (AIR, LADDER) for k in (1, 2, 3))


class Level:
    def __init__(s, name, hint1, hint2, n, quota, gold, time=360, bg=0, stones=0, chase=0, fight=None, guards=None, wide=0, **jobs):
        s.name, s.hint1, s.hint2 = name, hint1, hint2
        s.n, s.quota, s.gold, s.time, s.bg, s.stones, s.chase = n, quota, gold, time, bg, stones, chase
        s.W = 256 if wide else W
        s.dark = []                    # halls without a light: first column and row, last column and row, see hall()
        s.rungs = []                   # ladders that belong to the house: column, first row, how many
        s.guards = guards              # men on their roof, with a balloon each
        s.shift = 0                    # rows to move the whole level down, for some sky over a roof
        s.roof, s.kroof = None, None   # home, keep: x, y, half width of a roof, if it is not a castle front's
        s.fight, s.given = fight, jobs     # claim, guard and attack need only men; so does digging
        assert set(jobs) <= set(JOBS), jobs
        s.g = [[AIR] * s.W for _ in range(H)]
        s.home = (64, 240, 1)          # door: x, floor y, way out
        s.keep = (960, 240, -1)
        s.back = None                  # another door to bring the flag to; nobody comes out of it
        s.rivals = (0, 0, 0)           # how many, every, first at
        s.kit = ["none"]              # handed out to rivals in turn, see KITS
        s.sally = None                 # the door rivals come from and run back to, if not the keep
        s.home2 = s.sally2 = None      # a second door: x, y, way (rivals: and every how many-th uses it)
        s.spots = []                   # (kit, x, y): where a rival with a rope, ladder or torch puts it to use
        s.post = None                  # where our flag stands, if not on the roof: somewhere it can be walked to
        s.obj, s.sol = [], []
        s.again = 0                    # 1: rivals who were freed, or came home, march again
        s.most = 0                     # no more rivals than this under way at once
        s.held = s.rheld = 0           # prisoners from the start: ours at their place, theirs at ours
        s.jail = None                  # x, y, way: where ours are kept, if not past their camp fire
        s.endless = 0
        s.bats = None                  # how many hang about indoors; 3 where there is an indoors
        s.song = 1                     # 1 march, 2 sneak, 3 castle, 4 battle, 5 fair, 6 mine, 7 siege, 8 fronts, 9 finale, 10 night, 11 dungeon, 12 relay, 13 high, 14 mob, 15 road, 16 works
        s.inside = [[0] * s.W for _ in range(H)]
        s.style = ("front", "front")   # home, keep: a castle front, or a "door" inside one
        s.view = None                  # what the level card shows: x, y

    def box(s, k, c0, r0, c1, r1):     # inclusive
        for r in range(max(r0, 0), min(r1, H - 1) + 1):
            for c in range(max(c0, 0), min(c1, s.W - 1) + 1):
                s.g[r][c] = k
        return s

    def ramp(s, k, c0, r0, c1, r1, bottom=H - 1):
        """ground whose surface runs from row r0 at c0 to row r1 at c1"""
        for c in range(c0, c1 + 1):
            r = round(r0 + (r1 - r0) * (c - c0) / max(1, c1 - c0))
            s.box(k, c, r, c, bottom)
        return s

    def room(s, c0, r0, c1, r1):       # castle interior: air with a wall behind it
        s.box(AIR, c0, r0, c1, r1)
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1): s.inside[r][c] = 1
        return s

    def teeth(s, c0, c1, r):           # battlements one cell high: walkers step over them
        for c in range(c0, c1 + 1, 4): s.box(STONE, c, r, c + 1, r)
        return s

    # a lever at c, r opens the gate in column gc, `h` cells high from row gr
    def lever(s, c, r, gc, gr, h): s.obj.append((5, c * 8 + 4, r * 8, 1, gc, gr, h)); return s
    def catapult(s, c, r, d=1, power=1): s.obj.append((1, c * 8 + 4, r * 8, d, power, 0, 0)); return s
    # high = True: he also shoots over things, and at people above or below him
    def archer(s, c, r, d=-1, high=False): s.obj.append((2, c * 8 + 4, r * 8, d, int(high), 0, 0)); return s
    def hall(s, c0, r0, c1, r1, c, r, minded=0, lit=0):
        """dark until somebody has lit the lamp over the floor r at column c; minded: rivals who come by put it out again"""
        s.dark.append((c0, r0, c1, r1)); s.obj.append((6, c * 8 + 4, r * 8, 1, minded, len(s.dark), lit)); return s
    def keg(s, c, r):                    s.obj.append((3, c * 8 + 4, r * 8, 1, 0, 0, 0)); return s
    # a rival catapult: vx, vy in 1/16 px a tick, a boulder every `every` ticks
    def lobber(s, c, r, d, vx, vy, every): s.obj.append((4, c * 8 + 4, r * 8, d, vx, vy, every)); return s


L = []
def level(*a, **k):
    l = Level(*a, **k); L.append(l); return l

# ================================================================== learning the ropes
l = level("KNOCK KNOCK", "SOMEBODY LEFT A HILL IN THE WAY.", "SEND THE DIGGERS: ONE PICKS, ONE CARRIES, ONE COUNTS.",
          8, 6, 8, dig=1)
l.box(EARTH, 0, 30, 127, 39)
l.box(EARTH, 49, 15, 63, 30).box(EARTH, 52, 13, 60, 15)
l.ramp(EARTH, 76, 30, 84, 26, 30).ramp(EARTH, 85, 26, 93, 30, 30)
l.sol = [("dig", 386, 226, 60), ("claim", 0, 0, 1000)]

l = level("MIND THE GAP", "THE MOAT IS COLD AND FULL OF OPINIONS.", "A LADDER GOES OVER A GAP. A HOOK GOES UP A WALL, AND DOWN.",
          9, 7, 9, ladder=1, rope=2)
l.box(EARTH, 0, 30, 47, 39).box(EARTH, 60, 30, 127, 39).box(MOAT, 48, 36, 59, 39)
l.box(STONE, 45, 30, 47, 39).box(STONE, 60, 30, 62, 39).box(STONE, 82, 20, 90, 29)
l.sol = [("ladder", 432, 230, 60), ("rope", 650, 200, 400), ("rope", 734, 200, 700), ("claim", 0, 0, 900)]

l = level("TORCHES, PLEASE", "WOOD BURNS. BRIDGES ARE ALSO WOOD.", "FIRE IS NOT A PICKY EATER.",
          9, 7, 9, torch=2, ladder=1, bg=1)
l.song = 2
l.box(EARTH, 0, 30, 59, 39).box(EARTH, 74, 30, 127, 39).box(MOAT, 60, 36, 73, 39)
l.box(WOOD, 36, 20, 37, 29).box(WOOD, 60, 30, 73, 30).box(WOOD, 74, 19, 75, 29)
l.box(STONE, 57, 31, 59, 39).box(STONE, 74, 30, 76, 39)
l.sol = [("torch", 290, 200, 60), ("torch", 600, 180, 600), ("ladder", 536, 232, 1500), ("claim", 0, 0, 2200)]

l = level("THE LONG WAY DOWN", "THEIR KEEP IS DOWNSTAIRS. NOBODY BUILT STAIRS.", "WHAT GOES DOWN MUST COME HOME BY THE OTHER DOOR.",
          9, 7, 9, auger=2, dig=1)
l.song = 2
l.home = (64, 96, 1); l.keep = (960, 256, -1)
l.back = (64, 256)
l.box(EARTH, 0, 12, 72, 17).box(STONE, 70, 4, 73, 17).box(STONE, 44, 12, 58, 17)
l.box(EARTH, 38, 22, 92, 26).box(STONE, 90, 16, 92, 26).box(STONE, 62, 22, 68, 26)
l.box(EARTH, 0, 32, 127, 39).box(EARTH, 100, 16, 103, 31)
l.shift = 3
l.sol = [("auger", 492, 82, 60), ("auger", 600, 162, 900), ("dig", 790, 242, 1500), ("claim", 0, 0, 2400)]

l = level("RETURN TO SENDER", "POINT AT A CATAPULT AND PRESS A TO SET ITS RANGE.", "THE RAIDERS DID NOT READ THE WAIVER.",
          8, 6, 8, bg=2)
l.box(EARTH, 0, 30, 40, 39).box(STONE, 38, 30, 40, 39).box(MOAT, 41, 36, 88, 39)
l.box(STONE, 52, 30, 65, 39).box(EARTH, 55, 30, 62, 34).box(EARTH, 89, 30, 127, 39).box(STONE, 89, 30, 91, 39)
l.catapult(36, 30, 1, 1).catapult(63, 30, 1, 1).catapult(92, 30, -1, 1).catapult(54, 30, -1, 1)
l.sol = [("aim", 1, 2, 60), ("aim", 2, 3, 120), ("aim", 3, 3, 180), ("aim", 4, 2, 240), ("claim", 0, 0, 300)]

l = level("HOME INVASION", "NOBODY ANSWERS THE DOOR. TRY THE ROOF.", "THE HATCH IS WOOD. THE LEVER ONLY WANTS SOMEBODY BESIDE IT.",
          10, 7, 10, torch=1, dig=1, bg=0, fight=1, guards=1)
l.song = 3; l.style = ("front", "door"); l.view = (400, 120)
l.home = (64, 144, 1); l.keep = (356, 248, 1)
l.back = (752, 248)
l.box(EARTH, 0, 18, 22, 39).box(STONE, 20, 18, 22, 39).box(MOAT, 23, 36, 33, 39).box(EARTH, 101, 31, 127, 39)
l.box(STONE, 34, 12, 100, 39).room(37, 13, 97, 20).room(37, 22, 97, 30)
l.box(STONE, 34, 11, 35, 11).box(STONE, 97, 7, 100, 11)
l.room(60, 12, 63, 12).box(WOOD, 60, 12, 63, 12)
l.room(88, 21, 91, 21)
l.box(EARTH, 64, 22, 69, 30)
l.catapult(16, 18, 1, 1).lever(45, 21, 78, 13, 8)
l.kroof = (788, 56, 11)
l.sol = [("aim", 1, 3, 60), ("torch", 490, 96, 70), ("guard", 364, 154, 700), ("dig", 570, 234, 1300), ("attack", 356, 210, 2200), ("claim", 0, 0, 3300)]

l = level("BRING A TOWEL", "ONE SLINGER. MANY DRY SHIRTS.", "SEND THE SHIELD TO WHERE THE TROUBLE IS.",
          10, 7, 10, shield=1, auger=1, fight=1, bg=1, guards=1)
l.song = 2
l.home = (64, 144, 1); l.keep = (960, 224, -1)
l.back = (64, 224)
l.box(STONE, 0, 18, 100, 20).box(EARTH, 0, 18, 58, 20).box(EARTH, 71, 18, 84, 20)
l.box(STONE, 99, 4, 101, 20)
l.box(EARTH, 0, 28, 127, 39)
l.archer(95, 18)
l.sol = [("shield", 756, 130, 60), ("auger", 620, 130, 1200), ("attack", 960, 186, 1700), ("claim", 0, 0, 2600)]

l = level("UNINVITED GUESTS", "THEY HAVE A LEVEL TO WIN TOO. YOURS.", "A GUARD WINS THREE ARGUMENTS. ATTACKERS COME IN THREES.",
          12, 8, 11, auger=1, ladder=1, chase=2, guards=1)
l.song = 4
l.box(EARTH, 0, 30, 127, 39).box(AIR, 40, 30, 84, 39).box(MOAT, 40, 37, 84, 39).box(EARTH, 40, 30, 84, 31)
l.box(STONE, 37, 30, 39, 39).box(STONE, 85, 30, 87, 39)
l.rivals = (9, 150, 60)
l.sol = [("guard", 300, 226, 60), ("guard", 260, 226, 200), ("guard", 220, 226, 400), ("recall", 300, 226, 1290), ("recall", 260, 226, 1690), ("guard", 860, 226, 2400), ("guard", 840, 226, 2400), ("attack", 960, 202, 2500), ("claim", 0, 0, 2700)]

l = level("OVER THE TOP", "THE KEG IS ON THEIR SIDE. THE FIRE IS ON YOURS.", "LIGHT IT, THEN LEAVE. IN THAT ORDER.",
          9, 7, 9, rope=1, torch=1)
l.song = 2
l.box(EARTH, 0, 30, 127, 39).box(STONE, 56, 30, 76, 32)
l.box(EARTH, 62, 15, 65, 29).box(EARTH, 66, 22, 66, 29).keg(68, 30)
l.sol = [("rope", 490, 200, 60), ("torch", 548, 226, 960), ("claim", 0, 0, 2100)]

l = level("DOWN THE TOWER", "FOUR FLOORS, NO STAIRS, ONE CRANKY SLINGER.", "SHOWER FIRST, CARPENTRY SECOND.",
          11, 8, 11, torch=1, shield=1, fight=1, bg=1, guards=1)
l.song = 3; l.style = ("front", "door"); l.view = (420, 90)
l.home = (64, 136, 1); l.keep = (644, 288, -1)
l.back = (420, 288)
l.box(EARTH, 0, 17, 39, 39).box(STONE, 36, 6, 92, 39)
l.box(AIR, 36, 6, 39, 16).room(40, 8, 89, 16).room(40, 18, 89, 24).room(40, 26, 89, 35)
l.box(AIR, 36, 4, 92, 6).teeth(41, 90, 6).box(STONE, 36, 7, 92, 7).box(STONE, 36, 8, 39, 11)
l.room(63, 17, 66, 17).box(STONE, 67, 8, 69, 17)
l.room(40, 25, 43, 25).box(WOOD, 58, 26, 59, 35)
l.box(EARTH, 93, 36, 127, 39).room(40, 36, 41, 35)
l.archer(47, 25, 1)
l.kroof = (640, 56, 34)
l.sol = [("shield", 388, 186, 60), ("torch", 460, 270, 1100), ("attack", 644, 250, 1900), ("claim", 0, 0, 2300)]

l = level("SPECIAL DELIVERY", "THEY KEEP THROWING ROCKS AT THEIR OWN WALL.", "IT WOULD BE RUDE TO INTERRUPT. YET.",
          12, 8, 11, shield=1, fight=1, chase=2, bg=2, guards=1)
l.box(EARTH, 0, 30, 127, 39).box(STONE, 52, 30, 74, 32)
l.box(EARTH, 61, 14, 63, 29).box(EARTH, 60, 12, 64, 14)
l.lobber(104, 30, -1, -64, -126, 130)
l.sol = [("shield", 832, 226, 900), ("guard", 890, 226, 2700), ("guard", 870, 226, 2700), ("claim", 0, 0, 2800)]

l = level("BURNING BRIDGES", "THEY FOUND THE BRIDGE. HOW NICE FOR THEM.", "A CATAPULT WORKS FOR ANYBODY. MIND ITS RANGE.",
          12, 7, 10, torch=1, chase=2, bg=1, guards=1)
l.song = 4
l.box(EARTH, 0, 30, 47, 39).box(MOAT, 48, 36, 68, 39).box(EARTH, 69, 30, 127, 39)
l.box(STONE, 45, 30, 47, 39).box(STONE, 69, 30, 71, 39).box(WOOD, 48, 30, 68, 30)
l.catapult(40, 30, 1, 1).catapult(76, 30, -1, 3)
l.rivals = (5, 120, 60)
l.sol = [("aim", 2, 1, 40), ("torch", 390, 236, 60), ("aim", 1, 3, 900), ("guard", 640, 226, 1000), ("guard", 660, 226, 1100), ("guard", 880, 226, 2600), ("guard", 860, 226, 2600), ("recall", 876, 226, 3300), ("guard", 880, 226, 3320), ("attack", 960, 202, 4300), ("aim", 2, 3, 4300), ("claim", 0, 0, 5000)]

l = level("TUG OF WAR", "A GATE, A MOAT, A HILL AND A SLINGER.", "ONE THING AT A TIME. PREFERABLY IN THAT ORDER.",
          13, 9, 12, time=420, torch=1, ladder=1, dig=1, shield=1, bg=2, guards=1)
l.song = 4
l.box(EARTH, 0, 30, 45, 39).box(MOAT, 46, 36, 57, 39).box(EARTH, 58, 30, 127, 39)
l.box(WOOD, 32, 19, 33, 29).box(STONE, 43, 30, 45, 39).box(STONE, 58, 30, 60, 39)
l.box(EARTH, 68, 17, 80, 29).box(EARTH, 71, 15, 78, 16)
l.archer(87, 30)
l.rivals = (5, 200, 900)
l.sol = [("torch", 260, 200, 60), ("ladder", 416, 232, 500), ("dig", 534, 226, 900), ("guard", 468, 226, 1700), ("guard", 460, 226, 1700), ("guard", 452, 226, 1700), ("shield", 690, 226, 3700), ("claim", 0, 0, 4300)]

l = level("TWO HOUSES", "THEIR GATE IS SHUT. SO ARE THEY, BEHIND IT.", "THE LEVER IS ON THEIR ROOF. SO IS THE BAD IDEA.",
          13, 9, 12, time=420, chase=0, bg=2, guards=2)
l.song = 4; l.style = ("door", "door"); l.view = (640, 100)
l.home = (76, 208, 1); l.keep = (948, 208, -1)
l.box(MOAT, 40, 36, 85, 39)
l.box(STONE, 0, 14, 39, 39).room(3, 15, 36, 25).room(37, 21, 39, 25).teeth(0, 39, 13)
l.box(STONE, 84, 15, 127, 39).room(87, 16, 124, 25).room(84, 22, 86, 25).box(STONE, 124, 11, 127, 14)
l.box(WOOD, 40, 26, 83, 26).box(STONE, 54, 26, 61, 39).box(STONE, 70, 27, 71, 39).box(STONE, 47, 27, 48, 39).box(STONE, 77, 27, 78, 39)
l.catapult(58, 26, 1, 1).lever(104, 15, 85, 22, 4)
l.rivals = (8, 140, 60)
l.roof = (76, 112, 44); l.kroof = (1006, 88, 11)
l.sol = [("aim", 1, 3, 30), ("guard", 640, 194, 60), ("guard", 600, 194, 100), ("guard", 560, 194, 150), ("guard", 836, 106, 700), ("attack", 948, 178, 2350), ("claim", 0, 0, 2600)]

l = level("RAIDERS!", "EVERYTHING THEY HAVE. EVERYTHING YOU HAVE LEFT.", "MIND THE KEG. MIND THE DROP. MIND THE MANNERS.",
          15, 9, 13, time=420, torch=2, chase=3, bg=0, guards=2)
l.song = 4
l.home = (64, 112, 1)
l.back = (428, 192)
l.box(EARTH, 0, 14, 30, 39).box(STONE, 28, 14, 30, 39).box(MOAT, 31, 36, 45, 39)
l.box(STONE, 46, 14, 67, 39).box(AIR, 65, 18, 67, 23).room(50, 18, 64, 23).box(EARTH, 50, 14, 63, 17)
l.box(STONE, 46, 10, 47, 13).box(STONE, 66, 9, 67, 13).box(WOOD, 65, 18, 66, 23)
l.box(EARTH, 68, 25, 127, 39).ramp(EARTH, 84, 25, 94, 30).box(AIR, 84, 22, 94, 29).ramp(EARTH, 84, 25, 94, 30).box(AIR, 95, 22, 127, 29)
l.box(STONE, 68, 25, 84, 39).ramp(STONE, 84, 25, 94, 30)
l.catapult(24, 14, 1, 1).keg(57, 14).lobber(107, 30, -1, -48, -110, 300)
l.sol = [("aim", 1, 3, 30), ("torch", 460, 98, 60), ("torch", 524, 170, 800), ("attack", 856, 226, 1340), ("guard", 880, 226, 2400), ("guard", 860, 226, 2400), ("guard", 890, 226, 2450), ("attack", 960, 210, 2350), ("claim", 0, 0, 2600)]

# ================================================================== the second half: two hands full
l = level("HARD HATS", "WHAT GOES UP COMES DOWN HERE.", "THE SHIELD GOES OVER HIS HEAD WHEN IT HAS TO.",
          11, 8, 11, shield=1, fight=1, bg=2, guards=1)
l.song = 7
l.box(EARTH, 0, 30, 127, 39).ramp(EARTH, 14, 30, 20, 26, 30).ramp(EARTH, 21, 26, 28, 30, 30)
l.box(STONE, 44, 30, 72, 32).box(STONE, 92, 30, 108, 32)
l.lobber(102, 30, -1, -64, -126, 84)
l.sol = [("shield", 812, 226, 60), ("claim", 0, 0, 1400)]

l = level("THE HIGH GROUND", "THEY BRING THEIR OWN LADDERS. VERY THOUGHTFUL.", "A SLINGER SHOOTS FAR, AND OVER THINGS.",
          13, 9, 12, bow=2, rope=1, chase=2, bg=0, guards=1)
l.song = 8
l.home = (64, 168, 1)
l.box(EARTH, 0, 30, 127, 39).box(EARTH, 0, 21, 44, 30).box(STONE, 43, 21, 45, 30)
l.ramp(EARTH, 66, 30, 74, 26, 30).ramp(EARTH, 75, 26, 83, 30, 30)
l.rivals = (9, 150, 60); l.kit = ["ladder", "none", "balloons"]; l.spots = [("ladder", 372, 200)]
l.sol = [("bow", 330, 154, 60), ("bow", 300, 154, 100), ("guard", 270, 154, 300), ("rope", 372, 200, 2300), ("guard", 890, 226, 2700), ("guard", 910, 226, 2700), ("claim", 0, 0, 4000)]

l = level("MEANWHILE, DOWNSTAIRS", "YOU GO UPSTAIRS. THEY COME DOWNSTAIRS.", "DIGGERS BRING HOME STONES. BUILDERS KNOW WHERE THEY GO.",
          15, 11, 14, dig=1, shield=1, bow=1, wall=1, chase=2, bg=1, guards=1)
l.song = 8
l.home = (64, 128, 1); l.keep = (960, 128, -1); l.home2 = (64, 256, 1); l.sally = (960, 256, -1)
l.box(STONE, 0, 16, 127, 18).box(EARTH, 20, 16, 50, 18).box(EARTH, 0, 32, 127, 39)
l.box(EARTH, 56, 6, 62, 15).box(EARTH, 58, 4, 61, 6)
l.archer(98, 16)
l.rivals = (8, 200, 100); l.kit = ["none", "shield", "balloons"]
l.sol = [("bow", 200, 242, 60), ("guard", 270, 242, 60), ("guard", 250, 242, 100), ("dig", 440, 114, 160), ("wall", 300, 242, 700), ("shield", 778, 114, 1200), ("guard", 880, 114, 1900), ("guard", 900, 114, 1900), ("claim", 0, 0, 2100)]

l = level("SURROUNDED", "GOOD NEWS: WE CAN ATTACK IN ANY DIRECTION.", "A WALL BUYS TIME. A SLINGER SPENDS IT.",
          14, 10, 13, stones=8, wall=1, bow=2, bg=2, guards=2)
l.song = 4; l.view = (320, 130)
l.home = (516, 192, 1); l.keep = (960, 240, -1); l.sally2 = (40, 240, 1, 2)
l.box(EARTH, 0, 30, 127, 39).ramp(EARTH, 34, 30, 46, 24, 30).box(EARTH, 47, 24, 82, 30).ramp(EARTH, 83, 24, 95, 30, 30)
l.box(STONE, 60, 24, 69, 26)
l.rivals = (12, 130, 60); l.kit = ["none", "none", "balloons"]
l.sol = [("bow", 620, 178, 60), ("bow", 430, 178, 60), ("wall", 390, 178, 80), ("guard", 640, 178, 200), ("guard", 660, 178, 300), ("attack", 960, 210, 1650), ("claim", 0, 0, 1900)]

l = level("MIND THE LADDER", "SOME OF THEM HAVE LADDERS. DO NOT LET THEM USE THEM.", "THEIR DOOR IS DOWNSTAIRS. MAKE YOUR OWN STAIRS.",
          13, 7, 10, auger=1, bow=2, chase=3, bg=1, guards=1)
l.song = 5; l.view = (420, 90)
l.home = (64, 136, 1); l.keep = (960, 224, -1); l.sally = (960, 136, -1); l.back = (64, 224)
l.box(EARTH, 0, 17, 66, 19).box(STONE, 0, 17, 20, 19).box(STONE, 50, 17, 68, 19).box(STONE, 80, 17, 127, 19).box(EARTH, 0, 28, 127, 39)
l.rivals = (8, 260, 60); l.kit = ["ladder", "none"]; l.spots = [("ladder", 592, 136)]
l.style = ("front", "door"); l.box(STONE, 123, 12, 127, 16); l.kroof = (1002, 96, 13)
l.sol = [("bow", 530, 122, 60), ("bow", 506, 122, 60), ("guard", 500, 122, 200), ("auger", 300, 122, 300), ("guard", 860, 210, 1000), ("guard", 840, 210, 1000), ("guard", 880, 210, 1300), ("claim", 0, 0, 1200)]

l = level("CROSSFIRE", "TWO SLINGERS. ONE SHIELD. DO THE ARITHMETIC.", "HE CANNOT LOOK FORWARD AND UP AT THE SAME TIME.",
          13, 9, 12, shield=2, bow=2, fight=1, bg=0, guards=1)
l.song = 6; l.view = (420, 90)
l.box(EARTH, 0, 30, 127, 39).box(STONE, 74, 25, 90, 26).box(STONE, 50, 30, 75, 32)
l.archer(75, 25, -1, True).archer(80, 30, -1)
l.sol = [("shield", 480, 226, 60), ("bow", 464, 226, 150), ("bow", 450, 226, 150), ("shield", 632, 226, 1300), ("claim", 0, 0, 2300)]

l = level("TWO AT A TIME", "NOW THEY HAVE SHIELDS. HOW UNFAIR.", "A SHIELD STOPS ONE THING AT A TIME. SEND TWO.",
          15, 11, 14, bow=2, wall=1, stones=4, chase=2, bg=2, guards=2)
l.song = 7
l.box(EARTH, 0, 30, 127, 39).ramp(EARTH, 20, 30, 28, 26, 30).ramp(EARTH, 29, 26, 37, 30, 30)
l.rivals = (8, 230, 60); l.kit = ["shield", "none", "both", "balloons"]
l.sol = [("bow", 180, 226, 60), ("bow", 150, 226, 60), ("guard", 400, 226, 80), ("guard", 390, 226, 120), ("guard", 380, 226, 800), ("guard", 370, 226, 900), ("attack", 440, 226, 1400), ("guard", 890, 226, 2700), ("guard", 870, 226, 2700), ("attack", 960, 210, 2750), ("claim", 0, 0, 3000)]

l = level("THE MINE", "THE WAY IN IS DOWN. THE WAY DOWN IS UP TO YOU.", "THE KEG IS NOT FOR DRINKING.",
          15, 10, 13, auger=2, torch=1, bow=2, rope=1, bg=1, guards=1)
l.song = 6; l.style = ("front", "door"); l.view = (400, 100)
l.home = (64, 80, 1); l.keep = (120, 256, 1); l.back = (960, 256); l.sally = (960, 80, -1)
l.box(EARTH, 0, 10, 127, 39).room(4, 16, 123, 20).room(4, 25, 123, 31)
l.box(STONE, 0, 10, 24, 15).box(STONE, 52, 10, 127, 15).box(STONE, 0, 21, 80, 24).box(STONE, 96, 21, 127, 24)
l.box(EARTH, 62, 16, 65, 20).box(STONE, 122, 16, 123, 20).keg(60, 21)
l.rivals = (9, 190, 60); l.kit = ["none", "none", "balloons"]
l.shift = 3; l.box(AIR, 4, 22, 10, 24).room(4, 22, 10, 24).box(STONE, 4, 28, 9, 31); l.kroof = (56, 224, 16)
l.sol = [("bow", 460, 66, 60), ("bow", 440, 66, 60), ("guard", 420, 66, 200), ("auger", 250, 66, 300), ("torch", 484, 154, 800), ("auger", 710, 154, 1500), ("claim", 0, 0, 2100)]

l = level("AIR MAIL", "THERE IS NO ROAD UP. THERE IS A CATAPULT.", "THE RETURN POST HAS TO BE ADDRESSED TOO.",
          14, 9, 12, torch=1, shield=1, chase=2, bg=0, guards=1)
l.song = 5; l.view = (330, 120)
l.keep = (960, 160, -1); l.sally = (960, 240, -1)
l.box(EARTH, 0, 30, 40, 39).box(STONE, 39, 30, 40, 39).box(MOAT, 41, 36, 62, 39).box(EARTH, 63, 30, 127, 39).box(STONE, 63, 30, 64, 39)
l.box(WOOD, 41, 30, 62, 30).box(STONE, 56, 20, 127, 22).box(EARTH, 82, 20, 90, 22)
l.catapult(35, 30, 1, 2).catapult(66, 20, -1, 1).archer(98, 20)
l.rivals = (10, 130, 60); l.kit = ["none", "balloons"]
l.sol = [("torch", 336, 236, 60), ("aim", 1, 3, 300), ("aim", 2, 2, 320), ("shield", 778, 146, 340), ("guard", 880, 146, 900), ("claim", 0, 0, 1100)]

l = level("HOLD THE FORT", "THE FLAG IS ON THE ROOF. THEY ARE GOOD AT ROOFS.", "YOU HAVE A DOOR UP THERE TOO.",
          16, 12, 15, bow=2, shield=1, rope=2, chase=2, bg=2, guards=2)
l.song = 7; l.style = ("door", "front"); l.view = (370, 100)
l.home = (560, 240, 1); l.home2 = (590, 112, -1); l.post = (520, 112); l.sally2 = (40, 240, 1, 2)
l.box(EARTH, 0, 30, 127, 39).box(STONE, 54, 14, 82, 30).room(58, 17, 78, 20).room(58, 23, 82, 29).teeth(54, 82, 13)
l.archer(110, 30).box(STONE, 92, 19, 94, 29)
l.rivals = (10, 190, 60); l.kit = ["none", "rope"]; l.spots = [("rope", 428, 180)]
l.roof = (520, 112, 60)
l.sol = [("bow", 470, 98, 60), ("guard", 490, 98, 80), ("rope", 732, 200, 100), ("rope", 764, 200, 500), ("shield", 872, 226, 800), ("guard", 700, 226, 200), ("guard", 896, 226, 1400), ("guard", 876, 226, 1400), ("attack", 960, 210, 1450), ("claim", 0, 0, 1700)]

l = level("KEEP OFF THE BRIDGE", "WE NEED THAT BRIDGE. THEY BROUGHT TORCHES.", "GET ACROSS FIRST. THEN BE RUDE FROM A DISTANCE.",
          14, 10, 13, bow=2, shield=1, chase=2, bg=1, guards=1)
l.song = 8
l.box(EARTH, 0, 30, 36, 39).box(STONE, 34, 30, 36, 39).box(MOAT, 37, 36, 54, 39).box(EARTH, 55, 30, 127, 39).box(STONE, 55, 30, 57, 39)
l.box(WOOD, 37, 30, 54, 30).ramp(EARTH, 76, 30, 84, 26, 30).ramp(EARTH, 85, 26, 93, 30, 30)
l.rivals = (10, 160, 260); l.kit = ["torch", "none", "torch", "shield"]; l.spots = [("torch", 420, 240)]
l.sol = [("bow", 480, 226, 60), ("bow", 470, 226, 60), ("guard", 520, 226, 200), ("guard", 500, 226, 300), ("guard", 890, 226, 2700), ("guard", 870, 226, 2700), ("claim", 0, 0, 2900)]

l = level("THE SERVANTS' STAIRS", "THREE FLOORS, NO STAIRS, AND A DRAUGHT.", "UP IS TWO HOOKS. DOWN IS THE SAME TWO HOOKS.",
          14, 10, 13, time=420, rope=2, shield=2, dig=1, chase=2, fight=1, bg=1, guards=2)
l.song = 3; l.style = ("front", "door"); l.view = (420, 100)
l.keep = (940, 80, -1)
l.box(EARTH, 0, 30, 127, 39).box(STONE, 40, 2, 124, 29)
l.room(40, 21, 62, 29).room(57, 20, 62, 20).room(57, 11, 88, 19).room(83, 10, 88, 10).room(83, 4, 120, 9)
l.box(EARTH, 48, 21, 53, 29).teeth(41, 124, 1)
l.archer(86, 20, -1).archer(108, 10, -1)
l.shift = 5; l.kroof = (940, 16, 40)
l.sol = [("dig", 380, 226, 60), ("rope", 500, 200, 700), ("shield", 680, 146, 1100), ("rope", 708, 120, 1700), ("shield", 856, 66, 2000), ("guard", 896, 66, 3600), ("guard", 880, 66, 3600), ("attack", 940, 50, 3650), ("claim", 0, 0, 3900)]

l = level("LEFT HAND, RIGHT HAND", "THE LEVER IS DOWNSTAIRS. THE GATE IS UPSTAIRS.", "SO ARE THEY. IN BOTH PLACES.",
          15, 8, 11, bow=2, shield=1, wall=1, stones=4, chase=2, bg=0, guards=2)
l.song = 8; l.view = (420, 90)
l.home = (64, 128, 1); l.home2 = (64, 248, 1); l.keep = (960, 128, -1); l.sally = (960, 248, -1); l.sally2 = (900, 128, -1, 3)
l.box(STONE, 0, 16, 127, 18).box(EARTH, 30, 16, 46, 18).box(EARTH, 0, 31, 127, 39).box(STONE, 60, 4, 60, 15)
l.lever(92, 31, 60, 10, 6).archer(104, 31)
l.rivals = (10, 200, 200); l.kit = ["none", "none", "none", "balloons", "shield"]
l.sol = [("bow", 300, 234, 60), ("guard", 500, 234, 60), ("guard", 480, 234, 60), ("shield", 824, 234, 2400), ("guard", 440, 114, 200), ("guard", 460, 114, 200), ("guard", 880, 114, 3700), ("guard", 860, 114, 3700), ("guard", 900, 114, 3750), ("attack", 960, 98, 3750), ("claim", 0, 0, 4000)]

l = level("KEG PARTY", "SOMEBODY LEFT TWO KEGS ABOUT. HOW FESTIVE.", "ONE MAN, ONE TORCH, ONE BANG. STAND WELL BACK.",
          15, 11, 14, torch=2, bow=1, ladder=1, wall=1, stones=4, chase=2, bg=2, guards=2)
l.song = 5; l.view = (430, 120)
l.home = (64, 160, 1); l.sally = (960, 248, -1); l.keep = (960, 160, -1); l.home2 = (64, 248, 1)
l.box(EARTH, 0, 20, 127, 23).box(STONE, 0, 20, 64, 23).box(STONE, 88, 20, 127, 23).box(EARTH, 0, 31, 127, 39)
l.box(EARTH, 50, 10, 53, 19).keg(48, 20).box(EARTH, 76, 9, 79, 19).keg(74, 20)
l.rivals = (10, 180, 60); l.kit = ["none", "none", "balloons"]
l.sol = [("torch", 388, 146, 60), ("bow", 340, 234, 80), ("guard", 370, 234, 100), ("guard", 390, 234, 300), ("torch", 596, 146, 900), ("ladder", 600, 162, 1700), ("guard", 880, 146, 2600), ("guard", 860, 146, 2600), ("attack", 960, 130, 2550), ("claim", 0, 0, 2800)]

l = level("SIEGE WEATHER", "CLOUDY, WITH ROCKS BY THE AFTERNOON.", "TWO CATAPULTS, ONE SLINGER, TWO SHIELDS. YOUR MOVE.",
          15, 11, 14, time=420, shield=2, dig=1, bow=2, wall=1, chase=2, fight=1, bg=1, guards=2)
l.song = 7; l.view = (400, 120)
l.box(EARTH, 0, 30, 127, 39).box(STONE, 36, 30, 72, 32).box(EARTH, 50, 14, 55, 29).box(EARTH, 51, 12, 54, 13)
l.box(STONE, 72, 30, 116, 32)
l.lobber(88, 30, -1, -64, -126, 104).archer(94, 30, -1, True).lobber(110, 30, -1, -48, -110, 150)
l.rivals = (6, 260, 700); l.kit = ["balloons", "none"]
l.sol = [("shield", 364, 226, 60), ("dig", 390, 226, 600), ("guard", 410, 226, 1500), ("guard", 426, 226, 1500), ("shield", 690, 226, 3300), ("attack", 880, 226, 4300), ("guard", 890, 226, 5600), ("guard", 870, 226, 5600), ("attack", 960, 210, 5650), ("claim", 0, 0, 5900)]

l = level("THE WHOLE ORCHESTRA", "ROCKS, ROPES, SHIELDS, BALLOONS. AND A ONE, AND A TWO.", "FIRST MAKE THE FLAG SAFE. THEN GO AND BE RUDE.",
          18, 13, 16, time=480, bow=2, shield=2, torch=1, ladder=1, wall=1, stones=8, chase=2, bg=2, guards=3)
l.song = 9; l.view = (400, 110)
l.home = (64, 128, 1); l.home2 = (64, 240, 1); l.keep = (960, 128, -1); l.sally = (960, 240, -1); l.sally2 = (900, 128, -1, 6)
l.box(STONE, 0, 16, 46, 18).box(STONE, 58, 16, 127, 18).box(EARTH, 0, 30, 127, 39).box(WOOD, 70, 5, 71, 15).box(STONE, 60, 30, 100, 32)
l.archer(94, 16).lobber(106, 16, -1, -48, -110, 170)
l.rivals = (12, 160, 160); l.kit = ["none", "shield", "balloons", "none", "both"]
l.sol = [("bow", 230, 226, 60), ("bow", 210, 226, 60), ("guard", 260, 226, 80), ("wall", 290, 226, 200), ("ladder", 416, 130, 300), ("torch", 564, 90, 800), ("shield", 740, 114, 1400), ("guard", 270, 226, 900), ("shield", 836, 114, 2700), ("guard", 890, 114, 4100), ("guard", 870, 114, 4100), ("attack", 960, 98, 4150), ("claim", 0, 0, 4400)]

l = level("LAST ONE HOME", "OUR BACK DOOR IS DOWNSTAIRS. THEIRS IS UP THE HILL.", "AND SOMEBODY LEFT THE KETTLE ON.",
          20, 14, 17, time=540, bow=3, shield=2, torch=1, ladder=1, rope=1, dig=1, wall=1, chase=3, bg=0, guards=3)
l.song = 9; l.view = (420, 110)
l.home = (64, 152, 1); l.home2 = (64, 240, 1); l.keep = (930, 104, -1); l.sally = (960, 240, -1); l.sally2 = (860, 104, -1, 5)
l.box(STONE, 0, 19, 44, 21).box(EARTH, 0, 30, 127, 39).box(STONE, 56, 30, 58, 39).box(STONE, 45, 30, 46, 39).box(AIR, 47, 30, 55, 39).box(MOAT, 47, 36, 55, 39).box(WOOD, 47, 30, 55, 30)
l.box(STONE, 57, 19, 82, 21).box(EARTH, 70, 10, 74, 18).box(STONE, 83, 13, 127, 15).box(STONE, 83, 13, 85, 21)
l.archer(100, 13).archer(110, 13, -1, True)
l.rivals = (14, 150, 160); l.kit = ["none", "torch", "shield", "balloons"]; l.spots = [("torch", 400, 240)]
l.sol = [("bow", 240, 226, 60), ("bow", 220, 226, 60), ("guard", 300, 226, 80), ("ladder", 404, 154, 200), ("dig", 554, 138, 700), ("guard", 280, 226, 600), ("wall", 330, 226, 1300), ("rope", 656, 130, 1500), ("shield", 790, 90, 2800), ("shield", 870, 90, 3000), ("guard", 890, 90, 4300), ("guard", 870, 90, 4300), ("attack", 930, 74, 4350), ("claim", 0, 0, 4600)]

# ================================================================== the long way round: more floors, more doors, no hurry
# steps by cell instead of by pixel: column, floor row, when
def G(c, r, t=-1, *m): return ("guard", c * 8 + 4, r * 8 - 14, t) + m
def K(c, r, t=-1, *m): return ("attack", c * 8 + 4, r * 8 - 14, t) + m
def B(c, r, t=-1, *m): return ("bow", c * 8 + 4, r * 8 - 14, t) + m
def S(c, r, t=-1, *m): return ("shield", c * 8 + 4, r * 8 - 14, t) + m
def A(c, r, t=-1, *m): return ("auger", c * 8 + 4, r * 8 - 14, t) + m
def D(c, r, t=-1, *m): return ("dig", c * 8 + 4, r * 8 - 14, t) + m
def M(c, r, t=-1, *m): return ("wall", c * 8 + 4, r * 8 - 14, t) + m
def X(c, r, t=-1, *m): return ("rope", c * 8 + 4, r * 8 + 4, t) + m          # c: the column it hangs in, r: about half way down
def Y(c, r, t=-1, *m): return ("ladder", c * 8 + 4, r * 8, t) + m            # the middle of the gap, or the foot of the wall
def T(c, r, t=-1, *m): return ("torch", c * 8 + 4, r * 8 + 4, t) + m
def C(t=-1, *m): return ("claim", 0, 0, t) + m
def V(c, r, t=-1): return ("recall", c * 8 + 4, r * 8 - 14, t)
def slab(l, r, h=2, k=STONE, c0=0, c1=127): return l.box(k, c0, r, c1, r + h - 1)

l = level("BACK FOR SECONDS", "SET ONE OF THEM FREE, AND HE COMES BACK FOR MORE.", "NOBODY IS COUNTING THE MINUTES. MIND YOUR STAKE.",
          12, 8, 11, time=0, bow=2, dig=1, chase=2, bg=0, guards=1)
l.song = 12; l.again = 1; l.most = 3
l.box(EARTH, 0, 30, 127, 39).box(EARTH, 54, 15, 66, 29).box(EARTH, 57, 13, 63, 14)
l.rivals = (6, 300, 60); l.kit = ["none", "balloons", "none"]
l.sol = [B(38, 30, 60), B(36, 30, 60), G(42, 30, 100), D(53, 30, 200), G(44, 30, -300), G(108, 30, -2300), G(110, 30, -1), C(-300)]

l = level("THE DUNGEON", "SIX OF US ARE DOWNSTAIRS, STUDYING ROPE.", "TWO ARE LEFT. ONE HAS AN AUGER. IT IS A START.",
          8, 5, 8, time=0, auger=1, rope=2, torch=1, dig=1, fight=1, chase=2, bg=1, guards=2)
l.song = 11; l.bats = 5; l.view = (330, 130); l.held = 6; l.jail = (780, 256, 1)
l.home = (64, 120, 1); l.keep = (960, 120, -1)
l.box(EARTH, 0, 15, 127, 39).box(STONE, 0, 15, 26, 19).box(STONE, 56, 15, 127, 20).box(EARTH, 62, 5, 70, 14)
l.room(30, 21, 60, 24).room(50, 24, 104, 31).box(STONE, 30, 25, 49, 31).box(STONE, 50, 32, 104, 33)
l.box(WOOD, 76, 24, 77, 31).box(STONE, 50, 21, 104, 23).room(46, 21, 53, 24).ramp(STONE, 50, 25, 57, 32, 33)
l.sol = [A(38, 15, 60), X(37, 20, -60), X(39, 20, -1), T(76, 28, -60), G(97, 32, -500), D(61, 15, -500), K(120, 11, -200), G(104, 15, -1), G(106, 15, -1), C(-300)]

l = level("THREE FLOORS DOWN", "UP HERE IT IS QUITE PLEASANT. SO THEY LIVE DOWN THERE.", "EVERY HOLE YOU FALL DOWN HAS TO BE CLIMBED AGAIN.",
          11, 7, 10, time=0, auger=2, rope=2, shield=1, chase=2, bg=0, guards=1)
l.song = 6; l.style = ("front", "door"); l.view = (420, 110)
l.home = (64, 120, 1); l.keep = (960, 280, -1)
slab(l, 15); slab(l, 25); slab(l, 35, 5)
l.box(EARTH, 90, 15, 99, 16).box(EARTH, 28, 25, 37, 26).box(STONE, 116, 10, 127, 14); l.kroof = (976, 80, 40)
l.archer(44, 25, 1).box(STONE, 0, 17, 6, 34)
l.sol = [A(95, 15, 60), S(46, 25, -60), A(33, 25, -60), X(94, 20, -60), X(34, 30, -1), G(108, 35, -100), G(110, 35, -1), C(-400)]

l = level("THE TOLL ROAD", "THREE MOATS, ONE BRIDGE, NO CHANGE GIVEN.", "THEY WOULD RATHER BURN THE BRIDGE THAN PAY.",
          14, 9, 12, time=0, ladder=1, bow=2, chase=2, bg=2, guards=1)
l.song = 12; l.again = 1; l.most = 4
l.box(EARTH, 0, 30, 127, 39).box(AIR, 30, 30, 41, 39).box(MOAT, 30, 36, 41, 39).box(WOOD, 30, 30, 41, 30)
for a, b in ((56, 67), (86, 96)): l.box(AIR, a, 30, b, 39).box(MOAT, a, 36, b, 39)
for a in (28, 42, 54, 68, 84, 97): l.box(STONE, a, 30, a + 1, 39)
l.catapult(84, 30, 1, 1).catapult(99, 30, -1, 1)
l.rivals = (7, 260, 200); l.kit = ["none", "torch", "none", "balloons"]; l.spots = [("torch", 290, 240)]
l.sol = [B(46, 30, 60), B(44, 30, 60), G(50, 30, 80), G(52, 30, 80), Y(61, 30, -200), G(76, 30, -2300), G(107, 30, -100), G(109, 30, -1), C(-400)]

l = level("NIGHT SHIFT", "TWO FLOORS, TWO DOORS, AND NOBODY SLEEPS.", "WHOEVER THEY GET BACK WORKS TOMORROW NIGHT TOO.",
          16, 11, 14, time=0, bow=3, shield=1, rope=2, wall=1, stones=4, chase=2, bg=1, guards=2)
l.song = 10; l.view = (420, 100); l.again = 1; l.most = 5
l.home = (64, 128, 1); l.home2 = (64, 256, 1); l.keep = (960, 128, -1); l.sally = (960, 256, -1); l.sally2 = (870, 128, -1, 3)
slab(l, 16, 3); l.box(EARTH, 0, 32, 127, 39).box(STONE, 58, 4, 63, 15)
l.archer(92, 16)
l.rivals = (10, 220, 100); l.kit = ["none", "balloons", "none", "shield"]
l.sol = [B(34, 32, 60), B(32, 32, 60), G(38, 32, 80), G(40, 32, 80), M(46, 32, 120), X(57, 10, 400), X(64, 10, -60), S(93, 16, -60), G(100, 16, -60), G(102, 16, -1), K(120, 12, -1400), C(-200)]

l = level("ROPE WALKERS", "THREE TOWERS. NOT ONE OF THEM HAS A LIFT.", "WHAT HANGS THERE STAYS THERE. PLAN THE WAY BACK.",
          11, 8, 10, time=0, rope=6, shield=1, chase=2, bg=0, guards=1)
l.song = 5; l.view = (430, 110)
l.box(EARTH, 0, 30, 127, 39).box(STONE, 32, 15, 40, 29).box(STONE, 58, 13, 68, 29).box(STONE, 86, 16, 94, 29)
l.archer(66, 13, -1).teeth(33, 39, 14)
l.sol = [X(31, 22, 60), X(41, 22, -30), X(57, 22, -30), S(65, 13, -30), X(69, 22, -200), X(85, 22, -30), X(95, 22, -30), G(106, 30, -30), G(108, 30, -1), C(-400)]

l = level("THE QUARRY", "WE ARE OUT OF WALLS. THERE IS A HILL FULL OF THEM.", "DIG FIRST. THEY WILL NOT WAIT FOR EVER.",
          14, 9, 12, time=0, dig=2, wall=1, bow=2, chase=2, bg=2, guards=2)
l.song = 7; l.view = (330, 130); l.again = 1; l.most = 5
l.box(EARTH, 0, 30, 127, 39).box(EARTH, 26, 14, 38, 29).box(EARTH, 29, 12, 35, 13)
l.ramp(EARTH, 74, 30, 82, 26, 30).ramp(EARTH, 83, 26, 91, 30, 30)
l.rivals = (9, 170, 1500); l.kit = ["none", "shield", "balloons", "none"]
l.sol = [B(20, 30, 60), B(18, 30, 60), G(22, 30, 100), D(25, 30, 200), M(44, 30, -30), G(24, 30, -30), G(108, 30, -3600), G(110, 30, -1), K(120, 26, -1), C(-300)]

l = level("PRISONER EXCHANGE", "THEY HAVE FIVE OF OURS. WE HAVE SIX OF THEIRS.", "WHOEVER REACHES THE OTHER STAKE FIRST HAS MORE FRIENDS.",
          13, 8, 11, time=0, bow=2, shield=1, chase=2, bg=0, guards=2)
l.song = 8; l.view = (430, 120); l.again = 1; l.most = 4; l.held = 5; l.rheld = 6
l.box(EARTH, 0, 30, 127, 39).ramp(EARTH, 48, 30, 58, 24, 30).box(EARTH, 59, 24, 68, 30).ramp(EARTH, 69, 24, 79, 30, 30).box(STONE, 61, 24, 66, 28)
l.rivals = (5, 260, 60); l.kit = ["balloons", "none"]
l.sol = [B(34, 30, 60), B(32, 30, 60), G(40, 30, 60), G(38, 30, 200), G(97, 30, -2000), G(100, 30, -1), G(102, 30, -300), K(120, 26, -300), C(-300)]

l = level("CHIMNEY SWEEPS", "THE FLOORS ARE WOOD. SO IS THE WAY IN.", "BURN IT DOWN ONE STOREY AT A TIME.",
          12, 8, 11, time=0, torch=2, dig=1, chase=2, bg=1, guards=2)
l.song = 3; l.style = ("front", "door"); l.view = (420, 120)
l.home = (64, 120, 1); l.keep = (836, 280, -1); l.back = (64, 280)
l.box(EARTH, 0, 15, 27, 26).box(STONE, 26, 15, 112, 39).box(STONE, 0, 35, 127, 39).room(29, 17, 109, 24).room(0, 27, 109, 34)
l.room(31, 15, 34, 16).box(WOOD, 31, 15, 34, 15).box(WOOD, 29, 25, 67, 25).box(STONE, 68, 17, 71, 26).box(EARTH, 68, 27, 71, 34).box(STONE, 72, 25, 109, 26).room(29, 26, 67, 26).box(STONE, 29, 25, 35, 25)
l.box(STONE, 113, 10, 127, 39); l.kroof = (960, 80, 40); l.box(STONE, 110, 15, 113, 15)
l.sol = [T(33, 15, 60), T(38, 25, -500), D(67, 35, -600), G(88, 35, -100), G(90, 35, -1), K(104, 31, -200), C(-300)]

l = level("THE GREAT WALL", "IT CAN BE SEEN FROM SPACE, OR AT LEAST FROM HERE.", "EVERY GATE HAS A LEVER. EVERY LEVER HAS A VIEW.",
          14, 9, 12, time=0, ladder=1, rope=1, bow=2, chase=2, bg=0, guards=2)
l.song = 7; l.view = (440, 120); l.again = 1; l.most = 4
l.box(EARTH, 0, 30, 127, 39).box(STONE, 60, 3, 66, 25).box(STONE, 48, 18, 59, 20).box(STONE, 88, 3, 93, 25).box(STONE, 67, 15, 79, 17).room(60, 26, 66, 29).room(88, 26, 93, 29).box(STONE, 60, 30, 66, 32).box(STONE, 88, 30, 93, 32)
l.lever(52, 18, 63, 26, 4).lever(75, 15, 90, 26, 4)
l.rivals = (8, 240, 60); l.kit = ["none", "balloons", "shield"]
l.sol = [Y(47, 24, 60), G(52, 18, -30), B(44, 30, -1), B(42, 30, -1), G(47, 30, -1), X(80, 22, -200), G(75, 15, -30), G(48, 30, -1), G(107, 30, -3400), G(109, 30, -1), K(120, 26, -200), C(-300)]

l = level("CHANGE HERE", "THREE CATAPULTS OUT, THREE CATAPULTS HOME.", "WHAT CARRIES YOU CARRIES THEM. AIM THE LAST ONE LAST.",
          14, 9, 12, time=0, bow=2, chase=2, bg=2, guards=1)
l.song = 12; l.view = (420, 130); l.again = 1; l.most = 4
l.box(MOAT, 0, 36, 127, 39).box(STONE, 0, 30, 24, 39).box(EARTH, 2, 30, 22, 34).box(STONE, 36, 30, 49, 39).box(EARTH, 38, 30, 47, 34).box(STONE, 62, 30, 75, 39).box(EARTH, 64, 30, 73, 34).box(STONE, 90, 30, 127, 39).box(EARTH, 92, 30, 125, 34)
l.catapult(21, 30, 1, 1).catapult(47, 30, 1, 1).catapult(73, 30, 1, 1).catapult(92, 30, -1, 1).catapult(65, 30, -1, 1).catapult(39, 30, -1, 1)
l.rivals = (8, 230, 60); l.kit = ["none", "balloons", "none"]
l.sol = [("aim", 1, 2, 60), ("aim", 6, 2, 70), B(42, 30, 100), B(40, 30, 100), G(44, 30, 200), ("aim", 2, 2, -30), ("aim", 5, 2, -30), ("aim", 4, 2, -30), ("aim", 3, 2, -30), G(107, 30, -3000), G(109, 30, -1), C(-400)]

l = level("SHORT FUSES", "FOUR KEGS. FOUR PLUGS. YOU MAY NOT WANT ALL FOUR.", "A HOLE LETS YOU OUT. IT ALSO LETS THEM IN.",
          15, 10, 13, time=0, torch=3, bow=2, wall=1, stones=8, chase=2, bg=2, guards=2)
l.song = 6; l.view = (420, 120); l.again = 1; l.most = 4
l.home = (64, 120, 1); l.home2 = (64, 256, 1); l.keep = (960, 120, -1); l.sally = (960, 256, -1); l.sally2 = (880, 120, -1, 2)
slab(l, 15, 3).box(EARTH, 0, 32, 127, 39)
l.box(EARTH, 46, 4, 49, 14).keg(44, 15).box(EARTH, 80, 4, 83, 14).keg(78, 15).box(EARTH, 56, 18, 59, 31).keg(61, 32).box(EARTH, 86, 18, 89, 31).keg(91, 32)
l.rivals = (10, 230, 300); l.kit = ["torch", "torch", "none", "balloons", "none"]; l.spots = [("torch", 732, 242), ("torch", 492, 242)]
l.sol = [B(34, 32, 60), B(32, 32, 60), G(38, 32, 80), G(40, 32, 80), T(44, 15, 2600), T(78, 15, -300), G(60, 15, -200), G(104, 15, -3000), G(106, 15, -1), K(120, 11, -200), C(-300)]

l = level("THE AQUEDUCT", "A FINE VIEW, A STIFF BREEZE, AND ROCKS.", "MEND IT AS YOU GO. LOOK UP AS YOU MEND.",
          14, 9, 12, time=0, ladder=2, shield=2, fight=1, chase=2, bg=0, guards=1)
l.song = 7; l.view = (430, 100)
l.home = (64, 120, 1); l.keep = (960, 120, -1)
l.box(STONE, 0, 15, 127, 18).box(MOAT, 0, 36, 127, 39)
for c in (2, 16, 32, 52, 66, 85, 102, 118): l.box(STONE, c, 19, c + 4, 39)
l.box(AIR, 40, 15, 49, 18).box(AIR, 74, 15, 82, 18)
l.lobber(106, 15, -1, -64, -126, 150).lobber(62, 15, -1, -48, -110, 170)
l.sol = [Y(45, 15, 60), S(60, 15, -60), Y(78, 15, -300), S(104, 15, -60), G(110, 15, -100), G(108, 15, -1), C(-400)]

l = level("THE BACK STAIRS", "THEY LIVE UPSTAIRS AND DROP IN WHEN THEY LIKE.", "COMING DOWN IS EASY. ASK ANY OF THEM.",
          16, 11, 14, time=0, rope=2, bow=3, shield=1, wall=1, stones=4, chase=2, bg=1, guards=2)
l.song = 3; l.style = ("door", "front"); l.view = (430, 120); l.again = 1; l.most = 5
l.home = (64, 280, 1); l.keep = (960, 120, -1)
slab(l, 15).box(STONE, 0, 25, 127, 26).box(STONE, 0, 35, 127, 39).room(0, 17, 127, 24).room(0, 27, 127, 34)
l.room(30, 15, 34, 16).room(92, 25, 96, 26)
l.roof = (64, 120, 40); l.archer(58, 15, -1)
l.rivals = (9, 260, 60); l.kit = ["none", "balloons", "none"]
l.sol = [B(40, 35, 60), B(38, 35, 60), G(46, 35, 80), G(48, 35, 80), B(42, 35, 100), X(92, 30, -5200), X(34, 20, -60), S(57, 15, -60), G(104, 15, -60), G(106, 15, -1), K(120, 11, -200), C(-300)]

l = level("THE ISLAND", "WATER ON BOTH SIDES AND COMPANY FROM BOTH SIDES.", "ONE TORCH, ONE LADDER. BURN ONE BRIDGE, KEEP THE OTHER.",
          16, 11, 14, time=0, torch=1, ladder=1, bow=3, chase=2, bg=2, guards=2)
l.song = 4; l.view = (330, 130); l.again = 1; l.most = 6
l.home = (510, 240, 1); l.sally2 = (40, 240, 1, 2)
l.box(EARTH, 0, 30, 127, 39).box(AIR, 32, 30, 43, 39).box(MOAT, 32, 36, 43, 39).box(AIR, 84, 30, 95, 39).box(MOAT, 84, 36, 95, 39).box(WOOD, 32, 30, 43, 30).box(WOOD, 84, 30, 95, 30)
for c in (30, 44, 82, 96): l.box(STONE, c, 30, c + 1, 39)
l.rivals = (12, 170, 60); l.kit = ["none", "none", "balloons", "none"]
l.sol = [T(38, 30, 60), B(74, 30, 60), B(76, 30, 60), G(79, 30, 80), G(81, 30, 80), B(50, 30, 100), G(106, 30, -3200), G(108, 30, -1), K(120, 26, -200), C(-300)]

l = level("HALF TIME", "SOME OF US ARE IN THE CELLAR. THE KEY IS ON THE ROOF.", "WHO SAID THIS WAS A SHORT RAID?",
          16, 11, 14, time=0, rope=4, auger=1, bow=2, shield=1, dig=1, chase=3, bg=0, guards=3)
l.song = 9; l.view = (400, 110); l.held = 8; l.jail = (612, 272, 1)
l.home = (64, 160, 1); l.keep = (960, 160, -1); l.jail = (692, 272, 1)
l.box(EARTH, 0, 20, 127, 39).box(STONE, 0, 20, 24, 23).box(STONE, 66, 20, 127, 24).box(STONE, 40, 6, 50, 19).box(EARTH, 90, 9, 96, 19)
l.room(52, 26, 98, 33).box(STONE, 52, 31, 61, 34).ramp(STONE, 62, 31, 66, 34, 35).box(STONE, 67, 34, 98, 35).box(STONE, 66, 24, 98, 25)
l.lever(45, 6, 74, 26, 8).archer(80, 20, -1)
l.sol = [X(39, 13, 60), G(45, 6, -30), X(51, 13, -60), S(79, 20, -60), A(58, 20, -60), X(57, 26, -60), X(59, 26, -1), G(86, 34, -60), D(89, 20, -400), G(106, 20, -60), G(108, 20, -1), K(120, 16, -200), C(-300)]

l = level("SNAKES AND LADDERS", "NO SNAKES TODAY. THEY ARE ON THE OTHER TEAM.", "FOUR LADDERS, SIX PLACES FOR ONE. COUNT TWICE.",
          13, 9, 12, time=0, ladder=4, bow=1, shield=1, chase=2, bg=1, guards=2)
l.song = 5; l.view = (420, 120)
l.home = (64, 264, 1); l.keep = (960, 112, -1)
l.box(EARTH, 0, 33, 127, 39).box(EARTH, 34, 24, 60, 26).box(STONE, 34, 24, 36, 26).box(STONE, 58, 24, 60, 26)
l.box(STONE, 70, 24, 127, 26).box(STONE, 20, 14, 44, 16).box(STONE, 54, 14, 84, 16).box(STONE, 95, 14, 127, 16)
l.archer(82, 14, -1)
l.sol = [Y(33, 28, 60), Y(45, 19, -30), Y(49, 14, -30), S(81, 14, -60), Y(89, 14, -60), G(107, 14, -60), G(109, 14, -1), K(120, 10, -200), C(-300)]

l = level("THE LONG FUSE", "THE KEG IS OVER THERE. YOUR MATCHES ARE OVER HERE.", "FIRE WALKS ALONG A BEAM. RAIDERS WALK ALONG BEHIND IT.",
          12, 8, 11, time=0, torch=1, ladder=1, bow=1, chase=2, bg=2, guards=1)
l.song = 2; l.view = (400, 120)
l.box(EARTH, 0, 30, 127, 39).box(AIR, 40, 30, 52, 39).box(MOAT, 40, 36, 52, 39).box(STONE, 38, 30, 39, 39).box(STONE, 53, 30, 54, 39)
l.box(WOOD, 34, 25, 70, 25).box(WOOD, 34, 26, 34, 29).box(WOOD, 70, 26, 70, 29).box(EARTH, 74, 14, 77, 29).box(EARTH, 75, 12, 77, 13).box(STONE, 66, 30, 84, 32).keg(72, 30)
l.sol = [T(34, 28, 60), Y(46, 30, -900), G(107, 30, -200), G(109, 30, -1), C(-300)]

l = level("ROOFTOPS", "THE STREETS ARE FULL OF WATER. THE ROOFS ARE LOVELY.", "JUMP DOWN. CLIMB UP. DO NOT WAKE THE CAT.",
          13, 9, 12, time=0, rope=3, ladder=2, shield=1, bow=1, chase=2, bg=1, guards=2)
l.song = 10; l.view = (420, 120)
l.home = (64, 144, 1); l.keep = (960, 160, -1)
l.box(MOAT, 0, 36, 127, 39)
for a, r, b in ((0, 18, 24), (33, 18, 46), (47, 26, 58), (59, 13, 70), (71, 22, 80), (90, 22, 94), (95, 21, 98), (99, 20, 127)): l.box(STONE, a, r, b, 39)
l.archer(69, 13, -1).box(STONE, 36, 17, 36, 17).box(STONE, 43, 17, 43, 17)
l.sol = [Y(29, 18, 60), X(58, 20, -30), X(47, 22, -1), S(68, 13, -60), X(71, 18, -60), Y(85, 22, -60), G(107, 20, -60), G(109, 20, -1), K(120, 16, -200), C(-300)]

l = level("THE LOCKSMITH", "THREE GATES. THE LEVERS HAVE BEEN PUT AWAY TIDILY.", "THE FIRST OPENS THE SECOND FLOOR. THE SECOND OPENS THE THIRD.",
          14, 9, 12, time=0, rope=3, auger=1, bow=2, chase=2, bg=0, guards=2)
l.song = 3; l.style = ("front", "door"); l.view = (420, 110); l.again = 1; l.most = 3
l.home = (64, 120, 1); l.keep = (960, 280, -1)
slab(l, 15).box(STONE, 0, 25, 127, 26).box(STONE, 0, 35, 127, 39).room(8, 17, 121, 24).room(8, 27, 121, 34).box(STONE, 0, 15, 7, 39).box(STONE, 122, 9, 127, 39)
l.box(EARTH, 44, 15, 52, 16).box(STONE, 70, 17, 72, 24).box(AIR, 71, 21, 71, 24).box(STONE, 70, 21, 72, 24).box(AIR, 70, 21, 72, 24).room(70, 21, 72, 24)
l.box(STONE, 60, 27, 62, 34).room(60, 31, 62, 34).room(96, 25, 99, 26).box(STONE, 100, 27, 102, 34).room(100, 31, 102, 34)
l.lever(30, 25, 71, 21, 4).lever(88, 25, 61, 31, 4).lever(20, 35, 101, 31, 4); l.kroof = (992, 72, 24)
l.sol = [A(48, 15, 60), G(24, 25, -60), X(47, 20, -1), G(86, 25, -60), X(96, 30, -60), G(18, 35, -1), V(18, 35, -30), G(105, 35, -60), G(107, 35, -1), K(120, 31, -200), C(-300)]

l = level("ROLLING STONES", "THREE CATAPULTS, NO SATISFACTION.", "UNDER IT, BEHIND IT OR BENEATH A SHIELD.",
          15, 10, 13, time=0, shield=2, dig=1, auger=1, rope=1, fight=1, chase=2, bg=2, guards=2)
l.song = 7; l.view = (430, 120)
l.box(EARTH, 0, 30, 127, 39).box(STONE, 26, 30, 127, 32).box(EARTH, 62, 14, 70, 29).box(EARTH, 64, 12, 68, 13)
l.lobber(84, 30, -1, -64, -126, 110).lobber(90, 30, -1, -64, -126, 140).lobber(106, 30, -1, -48, -110, 120)
l.sol = [D(61, 30, 60), S(82, 30, -60), S(88, 30, -60), K(106, 30, -300), G(110, 30, -100), G(108, 30, -1), K(120, 26, -200), C(-300)]

l = level("THE CHANNEL", "SOMEBODY HAS ORDERED A VERY LONG TUNNEL.", "THEY ARE WAITING AT THE OTHER END WITH FLAGS OUT.",
          16, 11, 14, time=0, dig=2, bow=2, wall=1, shield=1, chase=2, bg=0, guards=2)
l.song = 6; l.view = (430, 120); l.again = 1; l.most = 4
l.box(EARTH, 0, 30, 127, 39).box(EARTH, 34, 16, 56, 29).box(EARTH, 38, 13, 52, 15).box(EARTH, 66, 15, 90, 29).box(EARTH, 70, 11, 86, 14)
l.box(STONE, 34, 26, 36, 26)
l.rivals = (9, 200, 60); l.kit = ["none", "balloons", "none"]
l.sol = [D(33, 30, 60), B(59, 30, -30), B(61, 30, -1), G(63, 30, -1), G(64, 30, -1), G(62, 30, -1), D(65, 30, -30), G(61, 30, -30), G(59, 30, -1), G(110, 30, -3200), G(108, 30, -1), K(120, 26, -300), C(-300)]

l = level("THREE BRIDGES", "THREE WAYS ACROSS. THEY BROUGHT THREE TORCHES.", "ONE WILL DO. DECIDE WHICH, AND SIT ON IT.",
          15, 10, 13, time=0, bow=3, ladder=1, rope=1, chase=2, bg=2, guards=2)
l.song = 8; l.view = (430, 120); l.again = 1; l.most = 5
l.home = (64, 168, 1); l.keep = (960, 168, -1)
l.box(EARTH, 0, 21, 44, 39).box(EARTH, 78, 21, 127, 39).box(MOAT, 45, 36, 77, 39).box(STONE, 42, 21, 44, 39).box(STONE, 78, 21, 80, 39).box(WOOD, 45, 21, 77, 21)
l.box(STONE, 45, 30, 52, 39).box(STONE, 70, 30, 77, 39).box(WOOD, 53, 30, 69, 30)
l.rivals = (9, 220, 200); l.kit = ["torch", "none", "torch", "balloons"]; l.spots = [("torch", 612, 172), ("torch", 550, 244)]
l.sol = [B(40, 21, 60), B(38, 21, 60), B(82, 21, 60), G(84, 21, 60), G(86, 21, 60), G(108, 21, -3200), G(110, 21, -1), K(120, 17, -300), C(-300)]

l = level("THE BELFRY", "THE BELL IS OUT. THE BATS ARE IN.", "FOUR STOREYS UP FOR A FLAG, FOUR STOREYS DOWN IN A HURRY.",
          14, 9, 12, time=0, rope=4, ladder=1, shield=2, dig=1, chase=2, bg=1, guards=2)
l.song = 11; l.bats = 12; l.style = ("front", "door"); l.view = (430, 120)
l.keep = (620, 72, -1); l.kroof = (660, 24, 50); l.shift = 5
l.box(EARTH, 0, 30, 127, 39).box(STONE, 56, 3, 100, 29)
l.room(58, 5, 98, 8).room(58, 11, 98, 15).room(58, 18, 98, 22).room(56, 25, 98, 29)
l.room(95, 23, 98, 24).room(58, 16, 61, 17).room(95, 9, 98, 10).box(EARTH, 74, 11, 79, 15)
l.archer(64, 23, 1)
l.sol = [X(95, 27, 60), S(65, 23, -60), X(61, 20, -60), D(73, 16, -60), X(95, 13, -60), G(90, 9, -60), G(92, 9, -1), K(77, 5, -200), C(-300)]

l = level("MUSICAL CHAIRS", "SEVEN OF OURS SIT THERE. SEVEN OF THEIRS SIT HERE.", "WHEN THE MUSIC STOPS, SOMEBODY RUNS.",
          16, 11, 14, time=0, rope=2, bow=3, shield=1, wall=1, stones=4, chase=2, bg=0, guards=2)
l.song = 8; l.view = (430, 110); l.again = 1; l.most = 6; l.held = 7; l.rheld = 7
l.home = (64, 128, 1); l.home2 = (64, 256, 1); l.keep = (960, 128, -1); l.sally = (960, 256, -1); l.sally2 = (870, 128, -1, 3); l.jail = (716, 256, 1)
slab(l, 16, 3); l.box(EARTH, 0, 32, 127, 39).box(STONE, 60, 5, 66, 15)
l.rivals = (7, 210, 60); l.kit = ["none", "balloons", "none"]
l.sol = [B(34, 32, 60), B(32, 32, 60), G(38, 32, 80), G(40, 32, 80), G(89, 32, -2600), X(59, 10, -100), X(67, 10, -30), G(100, 16, -60), G(102, 16, -1), G(104, 16, -1), K(120, 12, -300), C(-300)]

l = level("UNDER THE MOAT", "OVER IT IS WET. ROUND IT IS THURSDAY. UNDER IT, THEN.", "SOMEBODY LEFT A CELLAR HERE. HOW THOUGHTFUL.",
          14, 9, 12, time=0, auger=1, rope=2, dig=1, shield=1, chase=2, bg=2, guards=2)
l.song = 6; l.view = (420, 120)
l.home = (64, 176, 1); l.keep = (960, 176, -1)
l.box(EARTH, 0, 22, 127, 39).box(STONE, 36, 22, 92, 31).box(AIR, 38, 22, 90, 25).box(MOAT, 38, 26, 90, 29)
l.room(24, 30, 102, 37).box(STONE, 24, 32, 29, 37).ramp(STONE, 30, 33, 35, 38, 38).box(STONE, 24, 38, 102, 39).box(STONE, 36, 30, 98, 32)
l.box(EARTH, 58, 33, 66, 37).room(99, 22, 102, 37)
l.archer(110, 22, -1)
l.sol = [A(28, 22, 60), X(27, 27, -60), D(57, 38, -60), X(102, 30, -60), S(109, 22, -60), G(106, 22, -100), G(105, 22, -1), K(120, 18, -200), C(-300)]

l = level("ONE OF US", "THIRTEEN TIED UP. ONE LEFT, AND HE WAS AT LUNCH.", "ONE MAN, ONE SHIELD, ONE HOOK. NO PRESSURE.",
          14, 9, 12, time=0, shield=1, rope=1, bow=2, chase=2, bg=1, guards=2)
l.song = 10; l.view = (420, 120); l.again = 1; l.most = 4; l.held = 13
l.box(EARTH, 0, 30, 127, 39).box(STONE, 58, 20, 61, 29).ramp(STONE, 62, 20, 74, 30, 30)
l.archer(44, 30, -1).archer(80, 30, -1)
l.rivals = (6, 260, 4200); l.kit = ["none", "balloons", "none"]
l.sol = [S(43, 30, 60, 0), V(43, 30, -60), X(57, 25, -10, 0), S(79, 30, -60, 0), V(79, 30, -60), G(102, 30, -10, 0), B(40, 30, -100), B(38, 30, -1), G(46, 30, -1), G(48, 30, -1), G(106, 30, -3000), G(108, 30, -1), K(120, 26, -300), C(-300)]

l = level("THE HANDLE IS INSIDE", "THEIR DOOR IS ON THIS SIDE. THE HANDLE IS ON THE OTHER.", "WE HAVE SENT FOR A LADDER. AND A HOOK. AND TEA.",
          15, 10, 13, time=0, ladder=1, rope=1, bow=2, shield=1, wall=1, stones=4, chase=2, bg=0, guards=3)
l.song = 7; l.style = ("front", "door"); l.view = (420, 120); l.again = 1; l.most = 4
l.keep = (560, 240, -1); l.sally = (960, 240, -1); l.kroof = (592, 104, 56)
l.box(EARTH, 0, 30, 127, 39).box(STONE, 48, 18, 88, 29).box(STONE, 89, 20, 98, 29).room(52, 21, 94, 29).box(STONE, 89, 20, 98, 22).box(STONE, 60, 13, 88, 17).room(48, 26, 98, 29)
l.lever(103, 30, 50, 26, 4)
l.rivals = (8, 240, 60); l.kit = ["none", "balloons", "none"]
l.sol = [B(30, 30, 60), B(28, 30, 60), G(34, 30, 100), Y(47, 24, 200), X(59, 16, -60), G(108, 30, -60), G(36, 30, -1), G(58, 30, -3600), G(56, 30, -1), G(54, 30, -1), K(70, 26, -300), C(-300)]

l = level("HOLD THE LINE", "THEY HAVE SHIELDS AND BALLOONS NOW. AND A TIMETABLE.", "THE HILL IS MADE OF WALLS. YOU ONLY HAVE TO ASK IT.",
          18, 12, 15, time=0, bow=3, shield=1, wall=1, dig=1, stones=8, chase=3, bg=2, guards=3)
l.song = 4; l.view = (430, 120); l.again = 1; l.most = 6
l.box(EARTH, 0, 30, 127, 39).box(EARTH, 6, 30, 30, 34).ramp(EARTH, 50, 30, 58, 26, 30).box(EARTH, 59, 26, 70, 30).ramp(EARTH, 71, 26, 79, 30, 30).box(EARTH, 84, 16, 92, 29)
l.box(STONE, 84, 16, 92, 25)
l.rivals = (14, 160, 60); l.kit = ["none", "shield", "balloons", "none", "both"]
l.sol = [B(34, 30, 60), B(32, 30, 60), B(30, 30, 60), G(40, 30, 80), G(42, 30, 80), G(44, 30, 200), D(83, 30, 400), G(46, 30, 500), G(107, 30, -4500), G(109, 30, -1), G(105, 30, -1), K(120, 26, -300), C(-300)]

l = level("FULL HOUSE", "SIX ROOMS. EVERY ONE OF THEM IS OCCUPIED.", "WIPE YOUR FEET. THEN KICK THE DOOR IN.",
          16, 11, 14, time=0, torch=2, dig=1, rope=2, shield=3, bow=1, chase=2, fight=1, bg=1, guards=3)
l.song = 3; l.style = ("front", "door"); l.view = (430, 110)
l.home = (64, 120, 1); l.keep = (964, 280, -1); l.shift = 3
l.box(EARTH, 0, 15, 30, 39).box(STONE, 28, 3, 60, 10).box(STONE, 28, 9, 127, 39).room(28, 11, 124, 14).room(31, 18, 124, 24).room(31, 28, 124, 34)
l.box(WOOD, 60, 11, 61, 14).box(EARTH, 78, 18, 82, 24).box(WOOD, 70, 28, 71, 34).room(110, 15, 114, 17).room(40, 25, 44, 27); l.kroof = (352, 24, 80)
l.archer(96, 15, -1).archer(48, 25, 1).archer(100, 35, -1)
l.sol = [T(60, 13, 60), S(95, 15, -400), X(110, 20, -60), D(83, 25, -60), S(49, 25, -60), X(44, 30, -60), T(71, 31, -60), S(99, 35, -400), G(106, 35, -60), G(104, 35, -1), K(120, 31, -200), C(-300)]

l = level("THE LAST LADDER", "WE HAVE ONE LADDER. WE ALWAYS HAVE ONE LADDER.", "WHAT THEY BRING CAN BE CLIMBED BY ANYBODY.",
          16, 11, 14, time=0, ladder=1, rope=1, bow=3, dig=1, chase=2, bg=2, guards=2)
l.song = 12; l.view = (420, 120); l.again = 1; l.most = 5
l.home = (64, 168, 1); l.keep = (960, 240, -1)
l.box(EARTH, 0, 21, 40, 39).box(STONE, 38, 21, 40, 39).box(EARTH, 41, 30, 127, 39).box(AIR, 78, 30, 88, 39).box(MOAT, 78, 36, 88, 39).box(STONE, 76, 30, 77, 39).box(STONE, 89, 30, 90, 39)
l.box(EARTH, 58, 16, 66, 29)
l.rivals = (10, 230, 60); l.kit = ["ladder", "none", "balloons", "none"]; l.spots = [("ladder", 332, 208)]
l.sol = [B(34, 21, 60), B(32, 21, 60), G(37, 21, 80), X(41, 25, 200), D(57, 30, -60), B(70, 30, -30), G(73, 30, -1), G(74, 30, -1), Y(83, 30, -60), G(107, 30, -3600), G(109, 30, -1), K(120, 26, -300), C(-300)]

l = level("HOME BEFORE DARK", "THREE FLOORS, TWENTY-TWO RAIDERS, NO SUPPER YET.", "EVERYTHING WE KNOW, ALL AT ONCE. SLOWLY.",
          22, 15, 19, time=0, bow=3, shield=2, rope=4, ladder=1, auger=1, torch=1, dig=1, wall=1, stones=8, chase=3, bg=1, guards=3)
l.song = 9; l.view = (420, 110); l.again = 1; l.most = 6; l.held = 6; l.jail = (716, 280, 1)
l.home = (64, 120, 1); l.home2 = (64, 280, 1); l.keep = (960, 120, -1); l.sally = (960, 280, -1); l.sally2 = (960, 200, -1, 3)
slab(l, 15).box(STONE, 0, 25, 127, 26).box(EARTH, 0, 35, 127, 39)
l.box(EARTH, 28, 15, 36, 16).box(STONE, 0, 17, 5, 24).box(EARTH, 58, 17, 66, 24).box(AIR, 100, 15, 103, 16).box(AIR, 14, 25, 18, 26).box(STONE, 80, 4, 82, 14).box(WOOD, 50, 6, 51, 14)
l.archer(74, 25, -1).archer(92, 15, -1)
l.rivals = (12, 200, 60); l.kit = ["none", "balloons", "none", "shield"]
l.sol = [B(36, 35, 60), B(34, 35, 60), B(38, 35, 60), G(42, 35, 80), G(44, 35, 80), G(41, 35, 700), G(40, 35, 1300), G(43, 35, 2000), T(50, 10, 100), G(89, 35, -3400), X(79, 10, -100), X(83, 10, -30), S(91, 15, -60), Y(102, 15, -60), G(107, 15, -60), G(109, 15, -1), G(105, 15, -1), K(120, 11, -300), C(-300)]

# ================================================================== the raid without an end: see src/endless.lua.  Their solutions bring home one flag.
# Where there is no way across at first the kit begins with something to make one
def place(name, h1, h2, n, bg, song, view=(460, 130), **jobs):
    l = level(name, h1, h2, n, n, n, time=0, bg=bg, chase=1, guards=1, **jobs)
    l.endless = 1; l.again = 1; l.song = song; l.view = view; l.most = 9
    l.kit = ["none", "none", "balloons", "none", "shield", "balloons", "both"]; l.rivals = (4, 420, 900)
    return l
everything = dict(ladder=1, bow=2, shield=1, rope=1, auger=1, torch=1, wall=1, dig=1, stones=8)

l = place("THE MEADOW", "TWO HILLS AND PLENTY OF ROOM. A GOOD PLACE TO START.", "GRASS STAINS DO NOT COME OUT.", 11, 0, 12, **everything)
l.box(EARTH, 0, 30, 127, 39).ramp(EARTH, 36, 30, 44, 26, 30).box(EARTH, 45, 26, 50, 30).ramp(EARTH, 51, 26, 59, 30, 30).ramp(EARTH, 68, 30, 76, 26, 30).box(EARTH, 77, 26, 82, 30).ramp(EARTH, 83, 26, 91, 30, 30)
l.sol = [B(34, 30, 60), B(32, 30, 60), G(42, 30, 60), G(104, 30, -2600), G(106, 30, -1), C(-300)]

l = place("THE FORD", "TWO BRIDGES THAT BURN, AND A HUMP IN THE MIDDLE.", "BRING A SPARE PAIR OF SOCKS.", 12, 2, 8, **everything)
l.box(EARTH, 0, 30, 127, 39)
for a, b in ((32, 43), (84, 95)): l.box(AIR, a, 30, b, 39).box(MOAT, a, 36, b, 39).box(WOOD, a, 30, b, 30).box(STONE, a - 2, 30, a - 1, 39).box(STONE, b + 1, 30, b + 2, 39)
l.box(STONE, 58, 22, 69, 23).ramp(STONE, 50, 30, 57, 23, 30).ramp(STONE, 70, 23, 77, 30, 30).box(STONE, 58, 22, 69, 30)
l.sol = [B(28, 30, 60), B(26, 30, 60), G(47, 30, 60), G(104, 30, -2600), G(106, 30, -1), C(-300)]

l = place("TWO STOREYS", "THEY COME UPSTAIRS AND DOWNSTAIRS.", "THE NEIGHBOURS HAVE COMPLAINED TWICE.", 13, 1, 10, (420, 110), **everything)
l.home = (64, 128, 1); l.home2 = (64, 256, 1); l.keep = (960, 128, -1); l.sally = (960, 256, -1); l.sally2 = (870, 128, -1, 2)
slab(l, 16, 3); l.box(EARTH, 0, 32, 127, 39).box(EARTH, 52, 16, 60, 18).ramp(EARTH, 54, 32, 60, 29, 32).box(EARTH, 61, 29, 66, 32).ramp(EARTH, 67, 29, 73, 32, 32).archer(98, 16, -1)
l.sol = [B(34, 32, 60), B(32, 32, 60), G(40, 32, 60), G(38, 16, 60), G(36, 16, 100), S(97, 16, -2600), G(104, 16, -60), G(106, 16, -1), C(-300)]

l = place("TOWN SQUARE", "ROCKS ON THE HOUR, SLINGERS ON THE HALF.", "THE FOUNTAIN IS OUT OF ORDER. SO IS EVERYTHING.", 13, 0, 7, (440, 120), **everything)
l.box(EARTH, 0, 30, 127, 39).ramp(STONE, 46, 30, 54, 26, 30).box(STONE, 55, 26, 72, 32).ramp(STONE, 73, 26, 81, 30, 30)
l.lobber(98, 30, -1, -64, -126, 260).archer(70, 26, -1)
l.sol = [B(34, 30, 60), B(32, 30, 60), G(40, 30, 60), S(69, 26, -2600), V(69, 26, -60), S(96, 30, -300), G(106, 30, -60), G(66, 26, -1), G(62, 26, -1), C(-300)]

def Z(c, r, t=-1, *m): return ("harpoon", c * 8 + 4, r * 8 + 4, t) + m           # the cell it is to bite into
def spots(l, **k):                     # where theirs are put to use, by column and row: harpoon=[(c, r)], ...
    for kit, at in k.items():
        for c, r in at: l.spots.append((kit, c * 8 + 4, r * 8 + (4 if kit in ("harpoon", "rope", "ladder", "torch") else -14)))
def gulf(l, a, b, r=30, water=36):     # nothing between the columns a and b, and water at the bottom of it
    return l.box(AIR, a, r, b, 39).box(MOAT, a, water, b, 39)
lots = dict(ladder=1, bow=2, shield=1, rope=2, auger=1, torch=1, wall=1, dig=1, harpoon=2, stones=8)

l = place("THE CHASM", "IT IS FURTHER THAN IT LOOKS. A LADDER WILL NOT DO.", "A ROPE WORKS FOR EVERYBODY WHO FINDS IT.", 12, 0, 8, **lots)
l.box(EARTH, 0, 30, 127, 39); gulf(l, 48, 78)
spots(l, harpoon=[(47, 30)], bow=[(88, 30)]); l.kit = ["harpoon", "none", "balloons", "bow", "shield", "balloons", "both"]
l.sol = [B(38, 30, 60), B(36, 30, 60), Z(79, 30, 60), G(42, 30, 80), G(104, 30, -2600), G(106, 30, -1), C(-300)]

l = place("THE BAT CAVE", "THEY SLEEP UPSIDE DOWN AND WAKE UP CROSS.", "HOLD ON WITH ONE HAND. WAVE WITH THE OTHER.", 12, 1, 11, **lots)
l.box(EARTH, 0, 32, 127, 39).box(STONE, 30, 6, 97, 13).room(32, 14, 95, 31).box(EARTH, 30, 14, 31, 20).box(EARTH, 96, 14, 97, 20); gulf(l, 50, 76, 32, 37)
l.home = (64, 256, 1); l.keep = (960, 256, -1); l.bats = 12
spots(l, harpoon=[(49, 32)], guard=[(84, 32)]); l.kit = ["harpoon", "none", "balloons", "guard", "shield", "none", "both"]
l.sol = [B(40, 32, 60), B(38, 32, 60), Z(77, 32, 60), G(44, 32, 80), G(104, 32, -2600), G(106, 32, -1), C(-300)]

l = place("STEPPING STONES", "ONE ROCK, ONE RIVER, NO TOWELS.", "THE SECOND ROPE IS THE ONE EVERYBODY FORGETS.", 13, 2, 5, **dict(lots, harpoon=3))
l.box(EARTH, 0, 30, 127, 39); gulf(l, 38, 90); l.box(STONE, 58, 28, 70, 39).box(EARTH, 58, 28, 59, 30).box(EARTH, 69, 28, 70, 30)
spots(l, harpoon=[(70, 28), (37, 30)], bow=[(64, 28)]); l.kit = ["harpoon", "harpoon", "none", "balloons", "bow", "shield", "both"]
l.sol = [B(30, 30, 60), B(28, 30, 60), Z(58, 28, 60), G(34, 30, 80), Z(91, 30, -200), G(104, 30, -2600), G(106, 30, -1), C(-300)]

l = place("THE OLD BRIDGE", "IT HAS HELD FOR A HUNDRED YEARS. ASK IT NICELY.", "SOMEBODY OVER THERE COLLECTS TORCHES.", 12, 0, 1, **lots)
l.box(EARTH, 0, 30, 127, 39); gulf(l, 48, 78).box(WOOD, 48, 30, 78, 30).box(WOOD, 62, 31, 64, 35)
spots(l, torch=[(76, 30)], harpoon=[(47, 30)]); l.kit = ["none", "balloons", "none", "torch", "harpoon", "shield", "both"]
l.sol = [B(38, 30, 60), B(36, 30, 60), G(42, 30, 60), G(104, 30, -2600), G(106, 30, -1), C(-300)]

l = place("THE TWO TOWERS", "NEITHER SIDE WILL COME DOWN. IT IS A MATTER OF PRINCIPLE.", "THE VALLEY IS LOVELY. GETTING OUT OF IT IS NOT.", 13, 2, 9, (460, 110), **lots)
l.home = (64, 136, 1); l.keep = (960, 136, -1)
l.box(EARTH, 0, 17, 44, 39).box(EARTH, 83, 17, 127, 39).box(EARTH, 45, 33, 82, 39).ramp(EARTH, 56, 33, 63, 29, 33).ramp(EARTH, 64, 29, 71, 33, 33)
spots(l, harpoon=[(44, 17)], rope=[(82, 24), (45, 24)], bow=[(88, 17)]); l.kit = ["harpoon", "none", "rope", "balloons", "bow", "shield", "both"]
l.sol = [B(34, 17, 60), B(32, 17, 60), Z(83, 17, 60), G(40, 17, 80), G(104, 17, -2600), G(106, 17, -1), C(-300)]

l = place("THE ORCHARD", "SOMEBODY HAS BEEN KEEPING KEGS UNDER THE TREES.", "THE TREES ARE GONE. DRAW YOUR OWN CONCLUSIONS.", 12, 0, 1, **lots)
l.box(EARTH, 0, 31, 127, 39)
for a in (30, 54, 78): l.ramp(EARTH, a, 31, a + 6, 28, 31).box(EARTH, a + 7, 28, a + 11, 31).ramp(EARTH, a + 12, 28, a + 18, 31, 31)
l.home = (64, 248, 1); l.keep = (960, 248, -1); l.keg(51, 31).keg(75, 31)
spots(l, torch=[(75, 30), (51, 30)], bow=[(86, 28)], wall=[(76, 31)]); l.kit = ["none", "balloons", "torch", "none", "bow", "wall", "both"]
l.sol = [B(28, 31, 60), B(26, 31, 60), G(38, 28, 60), G(104, 31, -2600), G(106, 31, -1), C(-300)]

l = place("THE LONG HALL", "TWO WOODEN DOORS AND NOBODY HAS THE KEY.", "MIND THE CEILING. IT IS LOOKING AT YOU.", 13, 1, 3, **dict(lots, torch=2))
l.box(EARTH, 0, 30, 127, 39).box(STONE, 28, 12, 99, 17).room(30, 18, 97, 29).box(STONE, 28, 18, 29, 23).box(STONE, 98, 18, 99, 23).box(WOOD, 52, 18, 53, 29).box(WOOD, 74, 18, 75, 29); l.bats = 9
spots(l, torch=[(76, 26), (54, 26)], guard=[(88, 30)]); l.kit = ["torch", "torch", "none", "balloons", "guard", "shield", "both"]
l.sol = [B(36, 30, 60), B(34, 30, 60), G(40, 30, 60), T(52, 26, 900), T(74, 26, -200), G(104, 30, -2000), G(106, 30, -1), C(-300)]

l = place("THE TERRACES", "DOWN THREE STEPS, UP THREE STEPS, REPEAT UNTIL TIRED.", "THE WINE IS DREADFUL. THE VIEW IS FREE.", 13, 2, 12, (460, 120), **lots)
l.home = (64, 176, 1); l.keep = (960, 176, -1); l.box(EARTH, 0, 22, 127, 39).box(AIR, 34, 22, 93, 25).box(AIR, 43, 26, 84, 29).box(AIR, 51, 30, 76, 33)
l.ramp(EARTH, 34, 22, 41, 26).ramp(EARTH, 43, 26, 49, 30).ramp(EARTH, 51, 30, 57, 34).ramp(EARTH, 70, 34, 76, 30).ramp(EARTH, 78, 30, 84, 26).ramp(EARTH, 86, 26, 93, 22)
spots(l, bow=[(96, 22)], guard=[(63, 34)], wall=[(90, 24)]); l.kit = ["none", "balloons", "bow", "none", "guard", "shield", "both"]
l.sol = [B(30, 22, 60), B(28, 22, 60), G(33, 22, 60), G(104, 22, -2600), G(106, 22, -1), C(-300)]

l = place("THE CELLARS", "THREE FLOORS. SOMEBODY IS WALKING ON YOUR CEILING.", "EVERY FLOOR IS SOMEBODY ELSE'S ROOF.", 14, 1, 11, (420, 110), **dict(lots, auger=2))
l.home = (64, 120, 1); l.home2 = (64, 288, 1); l.keep = (960, 120, -1); l.sally = (960, 288, -1); l.sally2 = (870, 120, -1, 2)
slab(l, 15, 2); l.box(EARTH, 30, 15, 46, 16).box(EARTH, 78, 15, 94, 16).box(STONE, 20, 25, 107, 26).box(EARTH, 36, 25, 44, 26).box(EARTH, 84, 25, 92, 26).box(EARTH, 0, 36, 127, 39)
spots(l, auger=[(86, 15), (88, 25)], bow=[(96, 36)], guard=[(80, 15)]); l.kit = ["none", "balloons", "auger", "bow", "none", "guard", "both"]
l.sol = [B(36, 36, 60), B(34, 36, 60), G(40, 36, 60), G(38, 15, 60), G(36, 15, 100), G(104, 15, -2600), G(106, 15, -1), C(-300)]

l = place("THE CAUSEWAY", "ONE STONE ROAD, ONE ROCK THROWER.", "WALK IN THE MIDDLE. DUCK AT THE ENDS.", 13, 2, 7, **dict(lots, shield=2))
l.box(EARTH, 0, 30, 127, 39); gulf(l, 40, 86, 31).box(STONE, 40, 30, 86, 32).box(AIR, 60, 30, 65, 32).box(WOOD, 60, 30, 65, 30)
l.lobber(100, 30, -1, -48, -110, 300)
spots(l, torch=[(66, 30)], ladder=[(63, 30)], bow=[(90, 30)]); l.kit = ["none", "none", "balloons", "bow", "torch", "ladder", "both"]
l.sol = [B(34, 30, 60), B(32, 30, 60), G(38, 30, 60), S(97, 30, -2600), G(106, 30, -60), G(92, 30, -1), C(-300)]

l = place("THE SCAFFOLD", "TEMPORARY SINCE THE DAY IT WENT UP.", "NAILS, PLANKS, OPTIMISM. ALL OF IT BURNS.", 12, 0, 5, (460, 120), **lots)
l.box(EARTH, 0, 31, 127, 39).box(WOOD, 40, 22, 86, 22); l.home = (64, 248, 1); l.keep = (960, 248, -1)
for c in (40, 55, 71, 86): l.box(WOOD, c, 23, c, 25)
l.box(EARTH, 55, 29, 71, 31).ramp(EARTH, 50, 31, 54, 29, 31).ramp(EARTH, 72, 29, 76, 31, 31).archer(80, 22, -1, True)
spots(l, rope=[(87, 26)], bow=[(74, 22)], torch=[(55, 24)]); l.kit = ["none", "balloons", "rope", "none", "bow", "torch", "both"]
l.sol = [B(34, 31, 60), B(32, 31, 60), G(38, 31, 60), S(74, 29, -2600), G(104, 31, -300), G(106, 31, -1), C(-300)]

l = place("THE ARCH", "OVER IT, OR THROUGH IT WITH A PICK.", "IT WAS HERE BEFORE THE CASTLES. IT WILL BE HERE AFTER.", 13, 2, 9, **lots)
l.box(EARTH, 0, 30, 127, 39).ramp(EARTH, 34, 30, 48, 16, 30).box(EARTH, 49, 16, 78, 19).ramp(EARTH, 79, 16, 93, 30, 30).box(AIR, 46, 20, 81, 29).box(EARTH, 44, 20, 47, 29).box(EARTH, 80, 20, 83, 29)
spots(l, dig=[(84, 30)], bow=[(76, 16)], guard=[(64, 16)]); l.kit = ["none", "balloons", "dig", "none", "bow", "guard", "both"]
l.sol = [B(30, 30, 60), B(28, 30, 60), G(33, 30, 60), G(104, 30, -2800), G(106, 30, -1), C(-300)]

l = place("THE LANDING", "FOUR CATAPULTS AND A PUBLIC FOOTPATH.", "NOBODY REMEMBERS WHICH WAY THEY WERE POINTING.", 12, 0, 12, **dict(lots, ladder=2))
l.box(EARTH, 0, 30, 127, 39); gulf(l, 46, 56); gulf(l, 71, 81); l.box(STONE, 57, 30, 70, 39)
l.catapult(41, 30, 1, 1).catapult(86, 30, -1, 1).catapult(68, 30, 1, 1).catapult(59, 30, -1, 1)
spots(l, ladder=[(76, 30), (51, 30)], guard=[(64, 30)]); l.kit = ["none", "none", "balloons", "ladder", "guard", "shield", "both"]
l.sol = [B(34, 30, 60), B(32, 30, 60), Y(51, 30, 60), Y(76, 30, -60), G(38, 30, 60), G(104, 30, -2300), G(106, 30, -1), C(-300)]

l = place("THE GRANARY", "FLOUR, DUST, KEGS AND A NO SMOKING SIGN.", "THE SIGN IS IN A LANGUAGE NOBODY READS.", 13, 1, 11, **lots)
l.box(EARTH, 0, 31, 127, 39).box(STONE, 36, 10, 91, 13).room(38, 14, 89, 30).box(STONE, 36, 14, 37, 24).box(STONE, 90, 14, 91, 24).box(WOOD, 50, 22, 77, 22)
l.home = (64, 248, 1); l.keep = (960, 248, -1); l.bats = 6
l.box(EARTH, 62, 27, 65, 30).ramp(EARTH, 54, 31, 61, 27, 31).ramp(EARTH, 66, 27, 73, 31, 31).keg(50, 31).keg(77, 31)
spots(l, torch=[(77, 30), (50, 30)], rope=[(78, 26)], bow=[(86, 31)]); l.kit = ["none", "balloons", "none", "torch", "bow", "rope", "both"]
l.sol = [B(32, 31, 60), B(30, 31, 60), G(35, 31, 60), G(104, 31, -2600), G(106, 31, -1), C(-300)]

l = place("THE HIGH ROAD", "THEIR FRONT DOOR IS UP THERE. SO IS THE WEATHER.", "GOING UP IS THE HARD PART. COMING DOWN IS QUICKER.", 13, 0, 8, (560, 120), **lots)
l.home = (64, 256, 1); l.keep = (960, 128, -1); l.box(EARTH, 0, 32, 127, 39).ramp(EARTH, 40, 32, 56, 24).box(EARTH, 57, 24, 67, 39).ramp(EARTH, 68, 24, 78, 16).box(EARTH, 79, 16, 127, 39)
spots(l, bow=[(82, 16)], guard=[(62, 24)], wall=[(66, 24)]); l.kit = ["none", "balloons", "bow", "none", "wall", "guard", "both"]
l.sol = [B(34, 32, 60), B(32, 32, 60), G(39, 32, 60), G(104, 16, -2600), G(106, 16, -1), C(-300)]

l = place("THE SINKHOLE", "THE GROUND FLOOR USED TO BE THE FIRST FLOOR.", "HOLES ARE EASY. IT IS THE BOTTOMS THAT HURT.", 13, 2, 6, (460, 120), **dict(lots, auger=2))
l.home = (64, 160, 1); l.keep = (960, 160, -1); l.box(EARTH, 0, 20, 127, 22).box(STONE, 0, 20, 24, 39).box(STONE, 103, 20, 127, 39).box(EARTH, 0, 32, 127, 39).box(AIR, 58, 20, 69, 22).box(WOOD, 58, 20, 69, 20)
l.box(STONE, 25, 23, 26, 31).box(STONE, 101, 23, 102, 31).box(EARTH, 60, 29, 67, 31)
spots(l, torch=[(66, 20)], auger=[(80, 20)], ladder=[(64, 20)], harpoon=[(57, 20)]); l.kit = ["none", "balloons", "none", "torch", "harpoon", "ladder", "both"]
l.sol = [B(36, 20, 60), B(34, 20, 60), G(42, 20, 60), G(104, 20, -2600), G(106, 20, -1), C(-300)]

l = place("MOLEHILL MOUNTAIN", "OVER THE TOP TAKES AN HOUR. THROUGH IT TAKES THREE MEN.", "THE MOLE HAS BEEN ASKED TO COMMENT.", 13, 0, 6, (460, 110), **dict(lots, dig=1))
l.box(EARTH, 0, 31, 127, 39).ramp(EARTH, 38, 31, 56, 13, 31).box(EARTH, 57, 13, 70, 31).ramp(EARTH, 71, 13, 89, 31, 31).box(STONE, 60, 20, 67, 23)
l.home = (64, 248, 1); l.keep = (960, 248, -1)
spots(l, dig=[(86, 31)], bow=[(68, 13)], guard=[(60, 13)]); l.kit = ["none", "dig", "balloons", "bow", "none", "guard", "both"]
l.sol = [B(34, 31, 60), B(32, 31, 60), G(37, 31, 60), G(104, 31, -3000), G(106, 31, -1), C(-300)]

l = place("THE RAMPARTS", "SOMEBODY BUILT A WALL. SOMEBODY ELSE BUILT ANOTHER.", "GOOD FENCES MAKE GOOD TARGETS.", 13, 2, 7, **dict(lots, rope=4))
l.box(EARTH, 0, 30, 127, 39).box(EARTH, 44, 22, 49, 29).box(EARTH, 78, 22, 83, 29).ramp(EARTH, 36, 30, 43, 26, 30).ramp(EARTH, 84, 26, 91, 30, 30).box(STONE, 58, 26, 69, 30)
l.ramp(STONE, 54, 30, 57, 27, 30).ramp(STONE, 70, 27, 73, 30, 30)
spots(l, rope=[(84, 24), (50, 26), (43, 24), (77, 26)], harpoon=[(49, 22)], bow=[(81, 22)]); l.kit = ["rope", "rope", "rope", "none", "balloons", "bow", "both"]
l.sol = [B(30, 30, 60), B(28, 30, 60), X(43, 24, 60), X(50, 26, -100), X(77, 26, -100), X(84, 24, -100), G(34, 30, 100), G(104, 30, -2000), G(106, 30, -1), C(-300)]

l = place("THE AVIARY", "BUILT FOR PARROTS. THE PARROTS LEFT.", "THE NEW TENANTS DO NOT SING.", 13, 1, 10, (460, 110), **dict(lots, harpoon=3))
l.home = (64, 168, 1); l.keep = (960, 168, -1)
l.box(EARTH, 0, 21, 127, 39).box(STONE, 34, 3, 93, 5).room(36, 6, 91, 33).box(EARTH, 34, 6, 35, 12).box(EARTH, 92, 6, 93, 12).box(EARTH, 36, 21, 43, 33).box(EARTH, 84, 21, 91, 33).box(EARTH, 58, 25, 69, 33); l.bats = 14
spots(l, harpoon=[(69, 25), (43, 21)], rope=[(83, 26), (44, 26)], bow=[(64, 25)]); l.kit = ["harpoon", "harpoon", "none", "rope", "balloons", "bow", "both"]
l.sol = [B(30, 21, 60), B(28, 21, 60), Z(58, 25, 60), G(33, 21, 80), Z(84, 21, -200), G(104, 21, -2600), G(106, 21, -1), C(-300)]

l = place("THE FERRY", "THE FERRYMAN IS ON HOLIDAY. HE TOOK THE BOAT.", "A SHORT GAP, A LONG GAP, AND A SHORT TEMPER.", 13, 0, 8, **lots)
l.box(EARTH, 0, 30, 127, 39); gulf(l, 38, 50); gulf(l, 62, 90)
spots(l, harpoon=[(61, 30), (37, 30)], ladder=[(44, 30)], bow=[(94, 30)]); l.kit = ["harpoon", "ladder", "none", "balloons", "bow", "shield", "both"]
l.sol = [B(30, 30, 60), B(28, 30, 60), Y(44, 30, 60), Z(91, 30, -100), G(34, 30, 100), G(104, 30, -2400), G(106, 30, -1), C(-300)]

l = place("THE CROSSROADS", "TWO ROADS, ONE CROSSING, NO RIGHT OF WAY.", "UPSTAIRS GOES DOWN. DOWNSTAIRS GOES UP.", 14, 2, 8, (460, 110), **lots)
l.home = (64, 128, 1); l.home2 = (64, 272, 1); l.keep = (960, 128, -1); l.sally = (960, 272, -1); l.sally2 = (870, 128, -1, 2)
l.box(EARTH, 0, 34, 127, 39).box(STONE, 0, 16, 40, 17).box(STONE, 87, 16, 127, 17).ramp(STONE, 41, 16, 57, 32, 39).ramp(STONE, 70, 32, 86, 16, 39).box(EARTH, 58, 32, 69, 39)
for k in range(14): l.box(AIR, 41 + k, 19 + k, 41 + k, 33).box(AIR, 86 - k, 19 + k, 86 - k, 33)
spots(l, bow=[(96, 34)], guard=[(64, 32)], wall=[(74, 28)]); l.kit = ["none", "balloons", "none", "bow", "guard", "shield", "both"]
l.sol = [B(34, 16, 60), B(32, 16, 60), G(38, 16, 60), G(36, 34, 60), G(104, 16, -2600), G(106, 16, -1), C(-300)]

l = place("THE ATTIC", "SOME OF THE FLOORBOARDS ARE FOR VENTILATION.", "DO NOT LOOK DOWN. DO NOT LOOK UP EITHER.", 13, 1, 3, (460, 110), **dict(lots, ladder=2))
l.home = (64, 152, 1); l.keep = (960, 152, -1)
l.box(STONE, 0, 19, 127, 21).box(STONE, 24, 3, 103, 6).room(26, 7, 101, 18).box(STONE, 24, 7, 25, 12).box(STONE, 102, 7, 103, 12).box(EARTH, 0, 32, 127, 39); l.bats = 10
for a, b in ((44, 52), (75, 83)): l.room(a, 19, b, 21).box(WOOD, a, 19, b, 19)
l.box(EARTH, 58, 19, 69, 21).box(STONE, 20, 22, 22, 31).box(STONE, 105, 22, 107, 31)
spots(l, torch=[(76, 19), (51, 19)], ladder=[(79, 19), (48, 19)], bow=[(88, 19)]); l.kit = ["none", "balloons", "none", "torch", "ladder", "bow", "both"]
l.sol = [B(36, 19, 60), B(34, 19, 60), G(40, 19, 60), G(104, 19, -2600), G(106, 19, -1), C(-300)]

l = place("THE WELL", "MAKE A WISH. MAKE IT A QUICK ONE.", "ELEVEN CELLS IS A DROP. TWELVE IS A STORY.", 13, 0, 11, (460, 120), **dict(lots, rope=3))
l.home = (64, 152, 1); l.keep = (960, 152, -1); l.box(EARTH, 0, 19, 127, 39).box(AIR, 50, 19, 77, 29).box(STONE, 50, 30, 77, 32).box(STONE, 46, 19, 47, 39).box(STONE, 60, 29, 67, 30)
spots(l, harpoon=[(49, 19)], rope=[(77, 24), (50, 24)], guard=[(70, 30)]); l.kit = ["rope", "none", "harpoon", "balloons", "guard", "shield", "both"]
l.sol = [B(34, 19, 60), B(32, 19, 60), X(50, 24, 60), X(77, 24, -100), G(40, 19, 80), G(104, 19, -2600), G(106, 19, -1), C(-300)]

l = place("THE BALCONIES", "ROMANTIC, IF IT WERE NOT FOR THE BALLOONS.", "SING IF YOU LIKE. BRING A HARPOON.", 13, 1, 2, (460, 110), **dict(lots, harpoon=3))
l.home = (64, 144, 1); l.home2 = (64, 272, 1); l.keep = (960, 144, -1); l.sally = (960, 272, -1); l.sally2 = (870, 144, -1, 2)
l.box(EARTH, 0, 18, 46, 20).box(EARTH, 81, 18, 127, 20).box(EARTH, 0, 34, 127, 39); gulf(l, 58, 69, 34, 37).box(WOOD, 58, 34, 69, 34)
spots(l, harpoon=[(46, 18)], torch=[(68, 34)], bow=[(86, 18)], ladder=[(63, 34)]); l.kit = ["none", "harpoon", "balloons", "none", "bow", "torch", "both"]
l.sol = [B(36, 34, 60), B(34, 34, 60), G(40, 34, 60), Z(81, 18, 300), G(42, 18, 80), G(104, 18, -2600), G(106, 18, -1), C(-300)]

l = place("THE KEYHOLE", "THE DOOR IS ONE MAN HIGH. THE QUEUE IS LONGER.", "AFTER YOU. NO, AFTER YOU.", 13, 2, 7, **dict(lots, shield=2))
l.box(EARTH, 0, 30, 127, 39).box(STONE, 48, 10, 79, 24)
l.box(EARTH, 48, 10, 50, 13).box(EARTH, 77, 10, 79, 13)
spots(l, wall=[(80, 30)], guard=[(64, 30)], bow=[(86, 30)]); l.kit = ["none", "balloons", "none", "guard", "bow", "wall", "both"]
l.sol = [B(34, 30, 60), B(32, 30, 60), G(40, 30, 60), S(60, 30, -2600), G(104, 30, -300), G(106, 30, -1), C(-300)]

l = place("THE OVERHANG", "THEIR CASTLE STICKS OUT. IT ALWAYS HAS.", "A HOOK GOES UP. A HARPOON GOES ACROSS. ONE OF THEM IS RIGHT.", 13, 0, 9, (560, 110), **lots)
l.home = (64, 200, 1); l.keep = (960, 120, -1); l.box(EARTH, 0, 25, 40, 39); l.box(EARTH, 74, 15, 127, 17).box(EARTH, 96, 18, 127, 39).box(EARTH, 41, 34, 95, 39)
spots(l, harpoon=[(40, 25)], rope=[(73, 24), (41, 29)], bow=[(80, 15)]); l.kit = ["rope", "none", "harpoon", "balloons", "bow", "shield", "both"]
l.sol = [B(32, 25, 60), B(30, 25, 60), Z(74, 15, 60), G(37, 25, 80), G(104, 15, -2600), G(106, 15, -1), C(-300)]

l = place("THE HARBOUR", "CRANES, CRATES AND A SMELL OF FISH.", "THE TIDE IS OUT. THE RIVALS ARE IN.", 13, 2, 5, **dict(lots, harpoon=3))
l.box(EARTH, 0, 30, 127, 39); gulf(l, 40, 87); l.box(STONE, 52, 33, 75, 39).box(EARTH, 60, 22, 67, 32).box(WOOD, 52, 33, 59, 33).box(WOOD, 68, 33, 75, 33)
spots(l, harpoon=[(67, 22), (39, 30)], bow=[(64, 22)], rope=[(68, 26), (59, 26)], torch=[(74, 33)]); l.kit = ["harpoon", "harpoon", "none", "balloons", "bow", "torch", "both"]
l.sol = [B(32, 30, 60), B(30, 30, 60), Z(60, 22, 60), G(36, 30, 80), Z(88, 30, -200), G(104, 30, -2600), G(106, 30, -1), C(-300)]

l = place("THE EDGE OF THE MAP", "BEYOND HERE THE MAP SAYS ONLY: HERE BE RAIDERS.", "EVERYTHING WE KNOW, FOR AS LONG AS WE LAST.", 15, 1, 9, (460, 110), **dict(lots, harpoon=3, bow=3, shield=2))
l.home = (64, 128, 1); l.home2 = (64, 272, 1); l.keep = (960, 128, -1); l.sally = (960, 272, -1); l.sally2 = (870, 128, -1, 2)
l.box(EARTH, 0, 16, 44, 18).box(EARTH, 83, 16, 127, 18).box(EARTH, 0, 34, 127, 39).box(EARTH, 58, 14, 69, 18).ramp(EARTH, 52, 34, 58, 30, 34).box(EARTH, 59, 30, 68, 34).ramp(EARTH, 69, 30, 75, 34, 34)
l.archer(98, 16, -1)
spots(l, harpoon=[(69, 14), (44, 16)], bow=[(96, 34), (88, 16)], guard=[(64, 30)], auger=[(90, 16)]); l.kit = ["none", "harpoon", "harpoon", "balloons", "bow", "guard", "both"]
l.sol = [B(36, 34, 60), B(34, 34, 60), G(41, 34, 60), G(43, 34, 60), Z(58, 14, 300), G(40, 16, 80), Z(83, 16, -200), S(97, 16, -1500), G(104, 16, -60), G(106, 16, -1), C(-300)]

for l in L[-28:]: l.sol += [G(105, l.keep[1] // 8, -60), G(107, l.keep[1] // 8, -1), C(-120)] * 2       # if the first two do not make it

# ---- wide ones: castles of several floors.  Everything is given for a castle on the left; the one on the right is its mirror image
class Side:
    """draws on the left of a wide level, or mirrored on the right"""
    def __init__(s, l, right): s.l, s.right = l, right
    def c(s, c): return s.l.W - 1 - c if s.right else c
    def x(s, x): return s.l.W * 8 - x if s.right else x
    def d(s, d=1): return -d if s.right else d
    def box(s, k, a, r0, b, r1): a, b = sorted((s.c(a), s.c(b))); s.l.box(k, a, r0, b, r1); return s
    def room(s, a, r0, b, r1): a, b = sorted((s.c(a), s.c(b))); s.l.room(a, r0, b, r1); return s
    def ramp(s, k, a, r0, b, r1, bottom=H - 1):
        if s.right: s.l.ramp(k, s.c(b), r1, s.c(a), r0, bottom)
        else: s.l.ramp(k, a, r0, b, r1, bottom)
        return s
    def rungs(s, a, r0, r1):
        """a ladder that belongs to the house, from the floor r0 up through the floor r1.  People walk past it on both floors"""
        if s.l.inside[r0 - 1][s.c(a) - 1] or s.l.inside[r1 - 1][s.c(a)]: s.room(a, r1, a, r0 - 1)
        s.box(LADDER, a, r1, a, r0 - 1); s.l.rungs.append((s.c(a), r1, r0 - r1)); return s

def castle(l, right, a, b, floors, top, gate=True, windows=None):
    """columns a (the back wall) to b (the front, with a gate and a window on every floor), floors from the
    ground up, the roof's row top.  A ladder up at one end, then at the other.  The door is on the top floor"""
    s = Side(l, right); s.box(STONE, a, top, b, floors[0] - 1)
    for n, f in enumerate(floors):
        over_ = (floors + [top])[n + 1]
        s.room(a + 2, over_ + 1, b - 2, f - 1)
        if n == 0: gate and s.room(b - 1, f - 4, b, f - 1)
        elif windows is None or n in windows: s.room(b - 1, f - 3, b, f - 1)
    for n in range(len(floors) - 1):
        f, g = floors[n], floors[n + 1]
        s.rungs(a + 5 if n % 2 == 0 else b - 6, f, g)                 # at the back, then near the front
    m = (a + b) // 2
    s.box(STONE, m - 7, top - 3, m + 7, top - 1)                         # the bell tower
    for q in range(a, b, 4):
        if not m - 9 < q < m + 8: s.box(STONE, q, top - 1, q + 1, top - 1)
    roof = (s.x(m * 8 + 4), (top - 3) * 8, 50)
    if right: l.kroof = roof
    else: l.roof = roof
    l.style = tuple("door" if q == int(right) else l.style[q] for q in (0, 1))
    return s

def wide(name, h1, h2, n, bg, song, view=(900, 130), **jobs):
    l = level(name, h1, h2, n, n, n, time=0, bg=bg, chase=1, guards=1, wide=1, **jobs)
    l.endless = 1; l.again = 1; l.song = song; l.view = view; l.most = 9; l.keep = (1984, 240, -1)
    l.kit = ["none", "none", "balloons", "none", "shield", "balloons", "both"]; l.rivals = (5, 420, 900)
    return l

def doors(l, a, floors, down=0):       # behind the back wall a: the top floor's door, and for us another on the floor `down`
    l.home = ((a + 8) * 8 + 4, floors[-1] * 8, 1); l.home2 = ((a + 9) * 8 + 4, floors[down] * 8, 1)
    l.keep = ((l.W - 9 - a) * 8 + 4, floors[-1] * 8, -1)

def ditch(s, a, b, r, bridge=WOOD):    # a shallow moat between the columns a and b, with a bridge
    s.box(AIR, a, r, b, r + 2).box(MOAT, a, r + 3, b, r + 4).box(STONE, a, r + 5, b, r + 5)
    if bridge: s.box(bridge, a, r, b, r)

def stretch(l, at, by=128):            # a level that was 128 wide: so many columns more, each like the column `at`
    mv = lambda p: p and (p[0] + 8 * by * (p[0] >= at * 8),) + tuple(p[1:])
    l.W += by
    for g in (l.g, l.inside):
        for r in range(H): g[r][at:at] = [g[r][at]] * by
    for k in ("home", "keep", "back", "home2", "sally", "sally2", "post", "roof", "kroof", "jail"): setattr(l, k, mv(getattr(l, k)))
    l.spots = [(k,) + mv((x, y)) for k, x, y in l.spots]
    l.obj = [(o[0],) + mv(o[1:]) for o in l.obj]
    l.sol = [(e[0],) + mv(e[1:]) for e in l.sol]
    l.rivals = (5, 420, 900); l.view = (900, l.view[1])
    return l
def twice(l, a, b):                    # wide, with what stands between the columns a and b once more, 128 further on
    old, objs, at = list(l.spots), list(l.obj), lambda p: a * 8 <= p[1] < b * 8 + 8
    stretch(l, b + 1)
    for g in (l.g, l.inside):
        for r in range(H): g[r][a + 128:b + 129] = g[r][a:b + 1]
    more = [(k, x + 1024, y) for k, x, y in old if at((k, x, y))]
    l.spots = more + l.spots                 # theirs begin at their end
    l.obj += [(o[0], o[1] + 1024) + tuple(o[2:]) for o in objs if at(o)]
    return l

def house(l, a, b, floors, top, ladders=True):          # nobody's: open on both sides on every floor
    l.box(STONE, a, top, b, floors[0] - 1)
    for n, f in enumerate(floors): l.room(a + 2, (floors + [top])[n + 1] + 1, b - 2, f - 1).room(a, f - 3, b, f - 1)
    if ladders:
        for n in range(len(floors) - 1): Side(l, 0).rungs(b - 6 if n % 2 else a + 6, floors[n], floors[n + 1])
    return l
def find(name): return next(l for l in L if l.name == name)

def plan(l, *first, near=(30, 28, 38), rush=1):  # the usual way to one flag: a slinger at home, then everybody to their door before they are all awake
    r, c, d = l.keep[1] // 8, l.keep[0] >> 3, l.keep[2]
    h = (l.home2 or l.home)[1] // 8
    at = lambda q: min((k for k in range(3, H) if stands(l.g, q, k)), key=lambda k: abs(k - h))
    b1, b2, g = near
    door = lambda t: [K(c + d * 14, r, t), G(c + d * 15, r, -1), G(c + d * 13, r, -1)]
    if rush == 2: l.sol = [K(c + d * 14, r, 60), K(c + d * 13, r, 62), G(c + d * 15, r, 64), G(c + d * 13, r, 66), C(200), C(230)] + [q for n in range(3) for q in door(-200) + [C(-200)]]
    elif rush: l.sol = list(first) + door(-60 if first else 60) + [K(c + d * 13, r, -1), C(-200), C(-60)] + [q for n in range(3) for q in door(-200) + [C(-200)]]
    else: l.sol = [B(b1, at(b1), 60), B(b2, at(b2), 60), G(g, at(g), 60)] + list(first) + [q for n in range(3) for q in (G(c + d * 15, r, -400 if n else -900), G(c + d * 13, r, -1), C(-300))]

# ---- four floors each
l = wide("THE TWO BELFRIES", "FOUR FLOORS EACH, AND THE BELLS DO NOT AGREE.", "THE LADDERS ARE FOR GUESTS. THE CELLAR IS FOR DIGGERS.", 16, 1, 11, **dict(lots, rope=3, bow=3, shield=2, stones=12))
F = [30, 25, 20, 15]; doors(l, 4, F); l.box(EARTH, 0, 30, 255, 39); l.bats = 10
l.ramp(EARTH, 98, 30, 114, 22, 30).box(EARTH, 115, 22, 140, 30).ramp(EARTH, 141, 22, 157, 30, 30)
for right in (0, 1):
    s = castle(l, right, 4, 46, F, 10); s.box(STONE, 4, 30, 46, 39).room(8, 34, 44, 38).box(EARTH, 47, 36, 68, 38).room(62, 36, 71, 38).room(45, 36, 50, 38).room(70, 31, 70, 38)
    ditch(s, 48, 58, 30); s.box(EARTH, 51, 36, 61, 38).box(AIR, 70, 30, 70, 38).rungs(70, 39, 30).rungs(14, 39, 30).box(STONE, 12, 34, 12, 38)
l.archer(219, 25, -1)
spots(l, guard=[(236, 15), (214, 20), (236, 30)], bow=[(210, 30)], dig=[(193, 39)], rope=[(47, 22)]); l.kit = ["guard", "none", "balloons", "dig", "none", "bow", "both"]
plan(l, rush=2)

# ---- a lake, and somebody's summer house in it
l = wide("THE LAKE HOUSE", "THREE FLOORS OF NEUTRAL GROUND, SURROUNDED BY WATER.", "SOMEBODY LEFT THE BRIDGES OUT. THEY BURN.", 15, 0, 8, **dict(lots, harpoon=4, rope=3, torch=2, bow=3))
F = [30, 24, 18]; doors(l, 4, F); l.box(EARTH, 0, 30, 255, 39)
for right in (0, 1): castle(l, right, 4, 40, F, 12)
gulf(l, 70, 105).box(WOOD, 70, 30, 105, 30); gulf(l, 150, 185).box(WOOD, 150, 30, 185, 30)
l.box(STONE, 108, 12, 147, 29)
for r, r1 in ((13, 17), (19, 23), (25, 29)): l.room(108, r, 147, r1)
l.box(STONE, 108, 13, 109, 14).box(STONE, 146, 13, 147, 14).box(STONE, 108, 19, 109, 20).box(STONE, 146, 19, 147, 20)
mid = Side(l, 0); mid.rungs(118, 30, 24).rungs(137, 24, 18); l.bats = 9
spots(l, guard=[(234, 18), (128, 30)], bow=[(140, 24)], torch=[(148, 30), (108, 30)], harpoon=[(105, 30), (69, 30)]); l.kit = ["guard", "none", "balloons", "none", "bow", "torch", "harpoon", "both"]
plan(l, near=(58, 56, 64))

# ---- the same house three times
l = wide("THREE LITTLE CASTLES", "ONE IS OURS. ONE IS THEIRS. ONE IS TO LET.", "THE MIDDLE ONE HAS A LOVELY ATTIC, IF YOU CAN GET IN.", 15, 2, 9, **dict(lots, rope=4, ladder=2, bow=3, torch=3))
F = [31, 26, 21]; doors(l, 4, F); l.box(EARTH, 0, 31, 255, 39)
for right in (0, 1):
    s = castle(l, right, 4, 38, F, 16); s.ramp(EARTH, 52, 31, 60, 27, 31).box(EARTH, 61, 27, 68, 31).ramp(EARTH, 69, 27, 77, 31, 31)
l.box(STONE, 100, 11, 155, 30).box(STONE, 121, 8, 134, 10)
for n, f in enumerate((31, 26, 21, 16)): l.room(102, f - 4, 153, f - 1).room(100, f - 4 if n == 0 else f - 3, 101, f - 1).room(154, f - 4 if n == 0 else f - 3, 155, f - 1)
for a, r in ((112, 31), (143, 26), (112, 21)): Side(l, 0).rungs(a, r, r - 5)
l.box(EARTH, 126, 12, 129, 15).box(EARTH, 126, 22, 129, 25); l.bats = 12; l.hall(103, 27, 152, 30, 128, 31, 1)
l.archer(150, 26, -1); spots(l, guard=[(234, 21), (150, 31), (150, 21)], bow=[(147, 31)], dig=[(130, 26)], rope=[(156, 24)]); l.kit = ["guard", "none", "balloons", "none", "bow", "dig", "both"]
plan(l, T(128, 30, 60), near=(64, 62, 80))

# ---- up on the rocks
l = wide("THE EAGLE'S NESTS", "TWO CASTLES ON TWO ROCKS, AND A LOT OF AIR.", "THE LADDER DOWN IS LONG. THE HARPOON IS SHORT WORK.", 15, 0, 9, **dict(lots, harpoon=4, rope=4, bow=3))
F = [22, 17, 12]; doors(l, 4, F); l.box(EARTH, 0, 34, 255, 39)
for right in (0, 1):
    s = Side(l, right); s.box(EARTH, 0, 22, 60, 39).box(STONE, 58, 22, 60, 39); castle(l, right, 4, 40, F, 7).rungs(61, 34, 22)
    s.box(EARTH, 84, 24, 92, 39).box(EARTH, 93, 29, 98, 39)
    s.rungs(83, 34, 24)
l.box(WOOD, 93, 24, 162, 24); 
spots(l, guard=[(234, 12), (200, 22)], bow=[(198, 22)], harpoon=[(163, 24), (61, 22)], torch=[(150, 24)]); l.kit = ["none", "guard", "balloons", "harpoon", "bow", "torch", "both"]
l.shift = 4
plan(l, near=(50, 48, 56))

# ---- everything under the grass
l = wide("THE LONG CELLAR", "WHOEVER DUG THIS WANTED TO GET AWAY FROM SOMEBODY.", "UP THERE IT RAINS ROCKS. DOWN HERE IT IS ONLY DARK.", 15, 1, 6, **dict(lots, auger=3, bow=3, shield=2, dig=1, torch=3))
F = [22, 17, 12]; doors(l, 4, F); l.box(EARTH, 0, 22, 255, 39)
for right in (0, 1): castle(l, right, 4, 36, F, 7).box(STONE, 4, 22, 36, 39).room(6, 25, 34, 31).rungs(30, 32, 22).room(35, 27, 36, 31)
l.room(37, 27, 218, 31).room(70, 24, 90, 31).room(165, 24, 185, 31).room(112, 25, 143, 35)
l.ramp(EARTH, 112, 32, 118, 35).box(EARTH, 119, 35, 136, 39).ramp(EARTH, 137, 35, 143, 32)
for a in (44, 100, 155, 211): l.box(WOOD, a, 27, a, 28)
l.hall(37, 24, 111, 31, 76, 32, 1).hall(144, 24, 218, 31, 180, 32, 1)
l.box(STONE, 157, 22, 173, 23).lobber(204, 22, -1, -60, -120, 330); l.bats = 14          # what the rocks land on
spots(l, guard=[(234, 12), (170, 32), (225, 22)], bow=[(160, 32)], auger=[(150, 22), (80, 22)], wall=[(100, 32)]); l.kit = ["none", "guard", "balloons", "none", "auger", "bow", "wall", "both"]
l.shift = 3
plan(l, near=(52, 50, 60))

# ---- barrels on every floor
l = wide("THE BREWERY", "THEY SAY THE BARRELS ARE EMPTY. THEY SAY IT QUIETLY.", "WOODEN FLOORS AND NAKED FLAMES. WHAT COULD HAPPEN.", 15, 2, 5, **dict(lots, torch=3, rope=3, ladder=3, bow=3))
F = [31, 26, 21, 16]; doors(l, 4, F); l.box(EARTH, 0, 31, 255, 39)
for right in (0, 1):
    s = castle(l, right, 4, 44, F, 11)
    for f in F[1:]: s.box(WOOD, 19, f, 32, f)
    for f, c in ((31, 25), (21, 26)): l.keg(s.c(c), f)
    s.ramp(EARTH, 60, 31, 66, 28, 31).box(EARTH, 67, 28, 74, 31).ramp(EARTH, 75, 28, 81, 31, 31)
l.box(WOOD, 106, 24, 149, 24)
for c in (106, 120, 135, 149): l.box(WOOD, c, 25, c, 27)
l.box(EARTH, 124, 29, 131, 31).box(EARTH, 123, 30, 132, 31); l.keg(114, 31).keg(141, 31)
spots(l, torch=[(141, 30), (114, 30)], guard=[(236, 16), (213, 26)], bow=[(140, 24), (186, 28)], rope=[(150, 27)]); l.kit = ["guard", "none", "torch", "balloons", "none", "bow", "rope", "both"]
plan(l, near=(70, 68, 84))

# ---- five floors, and thin
l = wide("THE TOWER BLOCKS", "FIVE FLOORS UP AND THE LIFT IS A LADDER.", "THE NEIGHBOURS THROW THINGS.", 16, 1, 10, **dict(lots, rope=5, harpoon=4, bow=3, shield=2))
F = [34, 29, 24, 19, 14]; doors(l, 4, F); l.box(EARTH, 0, 34, 255, 39); l.bats = 10
for right in (0, 1):
    s = castle(l, right, 4, 34, F, 9); s.box(STONE, 56, 19, 72, 33)
    for f in (34, 29, 24): s.room(56, f - 4, 72, f - 1)
    s.box(STONE, 56, 19, 57, 21).box(STONE, 71, 19, 72, 21).rungs(62, 34, 29).rungs(67, 29, 24)
l.ramp(STONE, 100, 34, 110, 29, 34).box(STONE, 111, 29, 144, 34).ramp(STONE, 145, 29, 155, 34, 34)
l.archer(192, 24, -1); spots(l, guard=[(237, 14), (190, 34)], bow=[(196, 29), (226, 24)], harpoon=[(183, 24)], rope=[(73, 26), (35, 26)]); l.kit = ["guard", "none", "balloons", "bow", "none", "rope", "both"]
l.shift = 3
plan(l, near=(80, 78, 92))

# ---- one roof over all of it
l = wide("THE GRAND GALLERY", "TWO HUNDRED STEPS OF CARPET, ON TWO FLOORS.", "PLEASE DO NOT TOUCH THE PAINTINGS. OR THE RIVALS.", 15, 1, 3, **dict(lots, torch=3, bow=3, wall=1, auger=2))
F = [31, 20]; l.box(EARTH, 0, 31, 255, 39).box(STONE, 0, 9, 255, 30).room(3, 10, 252, 19).room(3, 21, 252, 30); l.bats = 16
l.home = (68, 160, 1); l.home2 = (76, 248, 1); l.keep = (1980, 160, -1); l.sally2 = (1972, 248, -1, 2)
l.style = ("door", "door"); l.roof = (136, 72, 50); l.kroof = (1912, 72, 50)
for a in (40, 98, 157, 215): Side(l, 0).rungs(a, 31, 20)
for a, b in ((60, 72), (183, 195)): l.room(a, 20, b, 20).box(WOOD, a, 20, b, 20)
for a in (80, 175): l.box(WOOD, a, 21, a + 1, 30)
l.box(EARTH, 124, 10, 131, 19).box(STONE, 120, 28, 135, 30).ramp(STONE, 114, 31, 119, 28, 30).ramp(STONE, 136, 28, 141, 31, 30)
spots(l, torch=[(177, 26), (82, 26), (184, 20)], guard=[(236, 20), (200, 31)], bow=[(170, 20)], dig=[(132, 20)], wall=[(150, 31)]); l.kit = ["torch", "torch", "none", "balloons", "dig", "guard", "bow", "both"]
plan(l, G(43, 20, 100), T(80, 27, 200), T(175, 27, -200), near=(52, 50, 58))

# ---- they have the castle this time
l = wide("THE SIEGE ENGINE YARD", "FOUR FLOORS OF THEM, ONE TENT OF US, AND CATAPULTS.", "A MAN CAN FLY. NOT LONG, BUT HE CAN.", 17, 2, 7, **dict(lots, rope=5, ladder=3, shield=2, bow=3, stones=16))
F = [30, 25, 20, 15]; l.box(EARTH, 0, 30, 255, 39); s = castle(l, 1, 4, 48, F, 10); l.keep = (1948, 120, -1); l.home = (64, 240, 1)
ditch(s, 50, 62, 30); l.ramp(EARTH, 60, 30, 72, 24, 30).box(EARTH, 73, 24, 84, 30).ramp(EARTH, 85, 24, 97, 30, 30).ramp(EARTH, 130, 30, 138, 26, 30).box(EARTH, 139, 26, 150, 30).ramp(EARTH, 151, 26, 159, 30, 30)
l.catapult(80, 24, 1, 2).catapult(147, 26, 1, 2).catapult(178, 30, 1, 2); l.box(STONE, 169, 30, 185, 32).lobber(216, 30, -1, -56, -130, 330).archer(213, 25, -1)
spots(l, guard=[(236, 15), (228, 20), (236, 30)], bow=[(143, 26)], wall=[(160, 30)]); l.kit = ["guard", "none", "balloons", "none", "bow", "wall", "both"]
plan(l, near=(40, 38, 50))

# ---- and this time we have
l = wide("OUR HOUSE", "FOUR FLOORS, A MOAT AND ROOM FOR EVERYBODY.", "THEY HAVE COME TO SEE IT. ALL OF THEM.", 14, 0, 12, **dict(lots, bow=4, shield=2, wall=1, torch=2, stones=16))
F = [30, 25, 20, 15]; l.box(EARTH, 0, 30, 255, 39); doors(l, 4, F); s = castle(l, 0, 4, 48, F, 10); l.keep = (1984, 240, -1)
ditch(s, 50, 62, 30)
for a in (80, 112, 144, 176): l.ramp(EARTH, a, 30, a + 8, 26, 30).box(EARTH, a + 9, 26, a + 14, 30).ramp(EARTH, a + 15, 26, a + 23, 30, 30)
l.rivals = (8, 300, 700); l.most = 11
spots(l, rope=[(49, 22)], bow=[(68, 30)], torch=[(63, 30)], ladder=[(56, 30)], harpoon=[(63, 30)]); l.kit = ["none", "balloons", "rope", "none", "shield", "bow", "both"]
plan(l, near=(68, 66, 74))

def down(l, n):                        # the whole level, n rows
    mv = lambda p: p and (p[0], p[1] + 8 * n) + tuple(p[2:])
    l.g = [[AIR] * l.W for _ in range(n)] + l.g[:H - n]; l.inside = [[0] * l.W for _ in range(n)] + l.inside[:H - n]
    for k in ("home", "keep", "back", "home2", "sally", "sally2", "post", "roof", "kroof", "jail"): setattr(l, k, mv(getattr(l, k)))
    l.rungs = [(c, r + n, h) for c, r, h in l.rungs]
    l.dark = [(a, b + n, c, d + n) for a, b, c, d in l.dark]
    l.spots = [(k, x, y + 8 * n) for k, x, y in l.spots]
    l.obj = [o[:2] + (o[2] + 8 * n,) + o[3:5] + (o[5] + n * (o[0] == 5),) + o[6:] for o in l.obj]
    l.sol = [e if e[0] == "aim" else (e[0], e[1], e[2] + 8 * n * (e[2] > 0)) + tuple(e[3:]) for e in l.sol]

# ---- and some of the others, with twice the room
l = twice(find("THE CHASM"), 44, 82); l.given.update(harpoon=3)
house(l, 108, 143, [30, 25, 20], 15); l.archer(136, 25, -1); l.spots += [("guard", 128 * 8 + 4, 30 * 8 - 14)]; l.kit.insert(4, "guard")
plan(l, Z(79, 30, 100), Z(207, 30, -400), near=(38, 36, 42))

l = twice(find("THE BAT CAVE"), 28, 99); l.given.update(harpoon=3)
l.ramp(EARTH, 108, 32, 118, 25, 32).box(EARTH, 119, 25, 136, 32).ramp(EARTH, 137, 25, 147, 32, 32); l.bats = 16
plan(l, Z(77, 32, 100), Z(205, 32, -400), near=(26, 24, 40))

l = twice(find("THE TWO TOWERS"), 45, 82); l.given.update(harpoon=3, rope=4)
l.box(EARTH, 83, 17, 172, 39); house(l, 110, 145, [17, 12], 7); l.kit.insert(5, "guard"); l.spots += [("guard", 128 * 8 + 4, 17 * 8 - 14)]
plan(l, Z(83, 17, 100), Z(211, 17, -400), near=(34, 32, 40))

l = twice(find("THE HARBOUR"), 40, 87); l.given.update(harpoon=5)
l.box(WOOD, 104, 23, 151, 23)
for c in (104, 119, 136, 151): l.box(WOOD, c, 24, c, 26)
l.box(EARTH, 121, 28, 134, 30).box(EARTH, 120, 29, 135, 30); l.keg(112, 30).keg(143, 30)
plan(l, B(32, 30, 60), B(30, 30, 60), G(36, 30, 60), Z(60, 22, 100), Z(88, 30, -300), Z(188, 22, -300))              # the last one is theirs

l = stretch(find("THE FERRY"), 56); l.given.update(harpoon=3, ladder=2)
house(l, 72, 96, [30, 25], 20); house(l, 112, 143, [30, 25, 20], 15); house(l, 156, 180, [30, 25], 20); l.archer(138, 20, -1)
spots(l, guard=[(168, 30), (128, 30)]); l.kit.insert(3, "guard")
plan(l, Y(44, 30, 100), Z(219, 30, -500), near=(30, 28, 34))

l = stretch(find("THE CROSSROADS"), 64)
house(l, 105, 150, [32, 26, 20], 14); l.ramp(EARTH, 78, 32, 84, 28, 32).box(EARTH, 85, 28, 90, 32).ramp(EARTH, 91, 28, 97, 32, 32).ramp(EARTH, 158, 32, 164, 28, 32).box(EARTH, 165, 28, 170, 32).ramp(EARTH, 171, 28, 177, 32, 32)
l.archer(144, 26, -1); plan(l, near=(38, 36, 42)); l.sol[:3] = [B(34, 16, 60), B(32, 16, 60), G(38, 16, 60), G(36, 34, 60)]

l = stretch(find("THE TERRACES"), 63)
house(l, 100, 155, [34, 28, 22], 16); l.box(EARTH, 126, 23, 129, 27).archer(148, 28, -1); gulf(l, 74, 84, 34, 36).box(WOOD, 74, 34, 84, 34); gulf(l, 171, 181, 34, 36).box(WOOD, 171, 34, 181, 34)
spots(l, torch=[(170, 34)]); l.kit.insert(5, "torch"); plan(l, near=(30, 28, 33))

l = twice(find("THE SINKHOLE"), 27, 100)
house(l, 112, 143, [20, 15], 10); plan(l, near=(36, 34, 42))

l = twice(find("MOLEHILL MOUNTAIN"), 36, 91)
gulf(l, 112, 143, 31, 36).box(WOOD, 112, 31, 143, 31).box(STONE, 126, 32, 129, 39); spots(l, torch=[(140, 31)], harpoon=[(111, 31)]); l.kit.insert(5, "torch"); l.kit.insert(6, "harpoon")
plan(l, near=(34, 32, 37))

l = stretch(find("THE CELLARS"), 64); l.box(EARTH, 110, 15, 117, 16).box(EARTH, 138, 15, 145, 16)
for a, r, r1 in ((66, 25, 15), (188, 25, 15), (104, 36, 25), (151, 36, 25)): Side(l, 0).rungs(a, r, r1)
l.box(STONE, 124, 17, 131, 24); plan(l, near=(36, 34, 40)); l.sol[3:3] = [G(38, 15, 60), G(36, 15, 100)]

l = stretch(find("THE CAUSEWAY"), 56)
house(l, 112, 143, [30, 25, 20], 15); l.box(STONE, 112, 30, 143, 39).archer(136, 25, -1); spots(l, guard=[(128, 30)]); l.kit.insert(3, "guard"); plan(l, S(200, 30, -500), near=(34, 32, 38))

l = stretch(find("THE EDGE OF THE MAP"), 64)
house(l, 100, 155, [34, 29, 24, 19], 14); l.box(EARTH, 122, 15, 133, 18).archer(150, 24, -1); l.bats = 10
spots(l, guard=[(150, 19), (110, 29)]); l.kit.insert(3, "guard"); Side(l, 0).rungs(42, 34, 16).rungs(213, 34, 16); plan(l)

# The places, in their order.  The rest are good ground too, and wait for a level of their own
PLACES = ["THE MEADOW", "THE FORD", "TWO STOREYS", "TOWN SQUARE",
          "THE TWO BELFRIES", "THE CHASM", "THE LAKE HOUSE", "THE LONG HALL", "OUR HOUSE", "THE CROSSROADS", "THREE LITTLE CASTLES", "THE BAT CAVE",
          "THE SIEGE ENGINE YARD", "STEPPING STONES", "THE FERRY", "THE BREWERY", "THE TERRACES", "THE ORCHARD", "THE EAGLE'S NESTS", "THE CAUSEWAY",
          "THE GRAND GALLERY", "THE AVIARY", "MOLEHILL MOUNTAIN", "THE LONG CELLAR", "THE TWO TOWERS", "THE GRANARY", "THE SINKHOLE", "THE TOWER BLOCKS",
          "THE HARBOUR", "THE ATTIC", "THE CELLARS", "THE EDGE OF THE MAP"]
SPARE = [l for l in L[64:] if l.name not in PLACES]
L[64:] = [find(n) for n in PLACES]; assert len(PLACES) == 32

for l in L[64:]:
    if l.W > W:                            # room for a mob; and theirs learn that too
        l.given.setdefault("mob", 1)
        if l.name in ("OUR HOUSE", "THREE LITTLE CASTLES", "THE SIEGE ENGINE YARD", "THE LAKE HOUSE", "THE TOWER BLOCKS", "THE CAUSEWAY", "THE GRAND GALLERY", "THE EDGE OF THE MAP"): l.kit.insert(4, "mob")

# ================================================================== the third page: dark halls, and mobs
def M(c, r, t=-1, *m): return ("mob", c * 8 + 4, r * 8 - 14, t) + m
n_before = len(L)

l = level("LIGHTS OUT", "NOBODY GOES IN THERE. NOBODY CAN FIND THE DOOR.", "A TORCH LIGHTS THE LAMP. THE LAMP LIGHTS THE REST.", 9, 7, 9, torch=1, bg=1)
l.song = 2; l.box(EARTH, 0, 30, 127, 39).box(STONE, 40, 15, 87, 29).room(40, 22, 87, 29).teeth(40, 87, 14).hall(42, 22, 85, 29, 64, 30); l.bats = 6
l.sol = [T(64, 29, 60), C(400)]

l = level("THEY LIKE IT DARK", "WE LIGHT IT. THEY COME BY. IT IS DARK AGAIN.", "SOMEBODY COULD STAND NEXT TO THE LAMP. WITH BALLOONS.", 13, 8, 10, torch=3, bow=1, chase=1, guards=1, bg=1)
l.song = 11; l.box(EARTH, 0, 30, 127, 39).box(STONE, 32, 15, 95, 29).room(32, 22, 95, 29).teeth(32, 95, 14).box(STONE, 62, 22, 65, 24)
l.hall(34, 22, 61, 29, 48, 30, 1).hall(66, 22, 93, 29, 80, 30, 1); l.bats = 8
l.rivals = (8, 240, 500); l.kit = ["none", "balloons", "none"]
l.sol = [T(48, 29, 60), G(52, 30, 260), T(80, 29, 300), G(84, 30, 500), G(86, 30, 500), G(56, 30, 500), T(80, 29, 3100), C(3800)]

l = level("FOUR FLOORS, THREE TORCHES", "EVERY FLOOR HAS A LAMP. COUNT YOUR TORCHES.", "ONE OF THE FLOORS IS NOT WORTH SEEING.", 11, 8, 11, torch=3, rope=1, fight=1, guards=1, bg=0, time=420)
l.song = 3; l.box(EARTH, 0, 31, 127, 39); F = [31, 26, 21, 16]; s = castle(l, 1, 4, 50, F, 11, windows=[1]); l.home = (64, 248, 1); l.keep = (924, 128, -1); l.view = (430, 110)
for f, c in zip(F, (28, 24, 30, 22)): l.hall(s.c(47), f - 4, s.c(6), f - 1, s.c(c), f)
l.sol = [X(76, 28, 60), T(s.c(24), 25, 300), T(s.c(30), 20, 900), T(s.c(22), 15, 1500), K(115, 16, 2300), C(2500)]

l = level("A QUIET WORD", "THEY HAVE SENT EVERYBODY WHO CAN HOLD A BALLOON.", "FOUR FRIENDS, TWO TORCHES, TWO FORKS. NOBODY ARGUES.", 11, 8, 11, mob=1, guards=1, bg=2, chase=1)
l.song = 5; l.box(EARTH, 0, 30, 127, 39).ramp(EARTH, 56, 30, 64, 26, 30).box(EARTH, 65, 26, 78, 30).ramp(EARTH, 79, 26, 87, 30, 30).archer(84, 28, -1)
l.rivals = (5, 60, 30); l.kit = ["guard"]; spots(l, guard=[(66, 26), (69, 26), (72, 26), (75, 26), (78, 26)])
l.sol = [M(104, 30, 700), G(98, 30, -1), C(-1)]

l = level("NEIGHBOURS WITH OPINIONS", "THIS TIME THE FORKS ARE POINTING AT US.", "THEY FEAR NOTHING. EXCEPT GETTING WET, ONE BY ONE.", 14, 10, 13, bow=3, shield=1, wall=1, stones=8, chase=2, guards=1, bg=0)
l.song = 4; l.box(EARTH, 0, 30, 127, 39).ramp(EARTH, 30, 30, 38, 26, 30).box(EARTH, 39, 26, 44, 30).ramp(EARTH, 45, 26, 53, 30, 30)
l.rivals = (12, 520, 400); l.kit = ["mob", "mob", "none", "balloons"]
l.sol = [B(40, 26, 60), B(37, 26, 60), B(34, 28, 60), S(58, 30, 100), G(26, 30, 1900), K(100, 30, 6100), G(104, 30, 6200), C(6300)]

l = level("KNOCK FIRST", "THE GATES ARE WOOD, THE HALL IS DARK, THE GUARDS ARE MANY.", "NOBODY HAS A TORCH. NOT BY HIMSELF, ANYWAY.", 13, 9, 12, mob=2, guards=1, chase=1, bg=2, time=420)
l.song = 7; l.box(EARTH, 0, 30, 127, 39).box(STONE, 44, 13, 99, 29).room(44, 20, 99, 29).teeth(44, 99, 12).box(STONE, 44, 20, 46, 24).box(WOOD, 44, 25, 45, 29).box(STONE, 97, 20, 99, 24)
l.hall(50, 20, 94, 29, 72, 30); l.bats = 8
l.rivals = (3, 60, 30); l.kit = ["guard"]; spots(l, guard=[(80, 30), (88, 30), (92, 30)])
l.sol = [M(40, 30, 200), M(104, 30, -60), G(108, 30, -1), C(-1)]

l = level("THE NIGHT WATCH", "FOUR FLOORS, FOUR LAMPS, AND SOMEBODY WHO PUTS THEM OUT.", "THEY KNOW THEIR WAY IN THE DARK. WE BROUGHT FRIENDS.", 18, 5, 8, time=0, torch=6, bow=2, shield=1, rope=2, mob=1, wall=1, stones=8, chase=2, guards=2, bg=1, wide=1)
l.song = 10; l.box(EARTH, 0, 31, 255, 39); F = [31, 26, 21, 16]; s = castle(l, 1, 4, 50, F, 11, windows=[1]); l.home = (64, 248, 1); l.keep = (1948, 128, -1); l.view = (900, 130); l.bats = 10; l.again = 1
for n, (f, c) in enumerate(zip(F, (28, 24, 30, 24))): l.hall(s.c(47), f - 4, s.c(6), f - 1, s.c(c), f, int(n == 1))
house(l, 96, 135, [31, 26], 20); l.hall(98, 27, 133, 30, 116, 31)
l.rivals = (8, 420, 700); l.most = 6; l.kit = ["guard", "none", "guard", "balloons", "none", "bow"]; spots(l, guard=[(s.c(20), 16), (s.c(32), 26)], bow=[(196, 31)])
l.sol = [M(s.c(26), 16, 60), G(32, 31, 60), G(34, 31, 60), G(s.c(26), 26, 1000), G(s.c(28), 26, 1000), K(243, 16, 1100), C(1200), G(s.c(16), 16, -1), C(-100)]

l = level("TORCHES AND PITCHFORKS", "THEY ARE COMING. WE ARE GOING. IT IS A NARROW ROAD.", "WHOEVER PUTS HIS TORCH DOWN LAST WINS.", 20, 13, 18, time=0, torch=5, bow=4, shield=2, rope=2, ladder=1, mob=3, wall=2, stones=12, chase=2, guards=2, bg=1, wide=1)
l.song = 9; l.box(EARTH, 0, 31, 255, 39); F = [31, 26, 21]; doors(l, 4, F); l.view = (900, 130); l.bats = 8; l.again = 1
for right in (0, 1):
    s = castle(l, right, 4, 46, F, 14); s.ramp(EARTH, 66, 31, 74, 27, 31).box(EARTH, 75, 27, 80, 31).ramp(EARTH, 81, 27, 89, 31, 31)
    if right:
        for n, (f, c) in enumerate(zip(F, (28, 24, 30))): l.hall(s.c(43), f - 4, s.c(6), f - 1, s.c(c), f, n % 2)
l.box(STONE, 100, 13, 155, 30).room(100, 22, 155, 30).teeth(100, 155, 12).hall(102, 22, 153, 30, 128, 31, 1)
l.rivals = (13, 420, 700); l.most = 9; l.kit = ["mob", "none", "balloons", "guard", "bow"]; spots(l, guard=[(s.c(20), 21), (s.c(32), 26)], bow=[(180, 27)])
l.sol = [B(78, 27, 60), B(75, 27, 60), B(72, 28, 60), B(56, 31, 60), G(52, 31, 200), G(50, 31, 200), T(128, 30, 8000), K(180, 27, -60), G(186, 31, -100), M(s.c(15), 21, -1), G(s.c(16), 21, -1), G(s.c(18), 21, -1), K(243, 21, -1), C(-1), M(s.c(15), 21, -100), C(-1), C(-100)]

L[64:64] = [L.pop() for _ in range(len(L) - n_before)][::-1]

# ================================================================== more of everything: harpoons, long roads, and some of the spare places
def Q(c, r, t=-1, *m): return ("wall", c * 8 + 4, r * 8 - 14, t) + m             # (M is a mob by now)
n_before = len(L)

l = level("THE FAR SIDE", "TOO FAR FOR A LADDER. TOO WET FOR A WALK.", "FIRE THE HARPOON AT THE EARTH OVER THERE. HOLD ON TIGHT.", 8, 6, 8, harpoon=1, bg=2)
l.song = 5; l.box(EARTH, 0, 30, 127, 39); gulf(l, 52, 75); l.view = (512, 130)
l.sol = [Z(76, 30, 60), C(400)]

l = level("HANG IN THERE", "THE BATS ARE NOT DANGEROUS. THEY ARE RUDE.", "A ROPE CAN GO UPHILL. SO CAN YOU, ONE HAND AT A TIME.", 9, 7, 9, harpoon=1, bg=1)
l.song = 11; l.box(EARTH, 0, 32, 127, 39).box(STONE, 30, 4, 97, 11).room(32, 12, 95, 31).box(STONE, 30, 12, 31, 24); gulf(l, 48, 74, 32, 37)
l.box(EARTH, 75, 23, 127, 39).box(STONE, 96, 12, 97, 17).box(AIR, 96, 18, 97, 22); l.home = (64, 256, 1); l.keep = (960, 184, -1); l.bats = 9; l.view = (500, 130)
l.sol = [Z(75, 23, 60), C(400)]

l = level("THE SCENIC ROUTE", "THIS ONE IS TWICE AS LONG. PACK A SANDWICH.", "HOLD Y AND LOOK ROUND. HOLD X WHEN YOU HAVE SEEN ENOUGH.", 10, 7, 10, dig=1, ladder=1, torch=1, bg=0, time=480, wide=1)
l.song = 1; l.box(EARTH, 0, 30, 255, 39).ramp(EARTH, 30, 30, 38, 26, 30).ramp(EARTH, 39, 26, 47, 30, 30).box(EARTH, 64, 16, 76, 29).box(EARTH, 67, 14, 73, 15); gulf(l, 118, 129)
l.ramp(EARTH, 146, 30, 156, 25, 30).box(EARTH, 157, 25, 162, 30).ramp(EARTH, 163, 25, 173, 30, 30).box(WOOD, 196, 18, 197, 29); l.keep = (1984, 240, -1); l.view = (900, 130)
l.sol = [D(62, 30, 60), Y(123, 30, -60), T(195, 28, -60), C(-300)]

l = level("WINDOW SHOPPING", "THEY HAVE FLOORS, LADDERS AND NO FRONT DOOR.", "A HOOK GOES IN AT THE WINDOW. THEIR LADDERS DO THE REST.", 9, 7, 9, rope=1, bg=2)
l.song = 3; l.box(EARTH, 0, 31, 127, 39); s = castle(l, 1, 4, 46, [31, 26, 21], 15, gate=False, windows=[1]); l.home = (64, 248, 1); l.keep = (924, 168, -1); l.view = (520, 120)
l.sol = [X(80, 28, 60), C(400)]

l = level("BRICK BY BRICK", "THAT HILL IS FULL OF WALLS. SOMEBODY SHOULD GET THEM OUT.", "DIGGERS BRING STONES HOME. BUILDERS TAKE THEM OUT AGAIN.", 13, 8, 11, dig=1, wall=1, bow=1, bg=0, chase=1, guards=1, time=420)
l.song = 6; l.box(EARTH, 0, 30, 127, 39).ramp(EARTH, 36, 30, 40, 26, 30).box(EARTH, 41, 18, 52, 29).ramp(EARTH, 53, 26, 57, 30, 30)
l.rivals = (6, 200, 1500); l.kit = ["none", "none", "balloons"]
l.sol = [D(39, 27, 60), Q(62, 30, -30), B(34, 30, -1), G(58, 30, -1), G(57, 30, -1), K(100, 30, -1500), G(104, 30, -1), C(-200)]

# ---- medium
l = level("THE LONG WEEKEND", "TWO GULFS, ONE HARPOON, ONE LADDER.", "THE ORDER MATTERS. SO DOES WHO FOLLOWS YOU HOME.", 14, 9, 12, harpoon=1, ladder=1, bow=2, shield=1, bg=0, chase=1, guards=1, time=600, wide=1)
l.song = 12; l.box(EARTH, 0, 30, 255, 39); gulf(l, 70, 81); gulf(l, 164, 190); l.ramp(EARTH, 112, 30, 122, 25, 30).box(EARTH, 123, 25, 134, 30).ramp(EARTH, 135, 25, 145, 30, 30)
l.keep = (1984, 240, -1); l.view = (900, 130); l.rivals = (7, 380, 1200); l.kit = ["none", "balloons", "none", "shield"]; l.archer(198, 30, -1)
l.sol = [Y(76, 30, 60), B(125, 25, -200), B(128, 25, -1), Z(191, 30, -200), S(194, 30, -100), G(131, 25, -1), G(150, 30, -1), K(232, 30, -1500), G(234, 30, -1), C(-200)]

l = level("HOUSE CALLS", "THREE FLOORS OF THEM. THREE FLOORS OF US.", "THEIR LADDERS WORK FOR ANYBODY. SO DO OURS.", 16, 10, 14, bow=3, shield=1, torch=1, rope=1, wall=1, stones=8, bg=2, chase=2, guards=2, time=600, wide=1)
l.song = 4; F = [30, 25, 20]; doors(l, 4, F); l.box(EARTH, 0, 30, 255, 39); l.view = (900, 130); l.bats = 8
for right in (0, 1): castle(l, right, 4, 42, F, 13, windows=[1] if right else None)
l.ramp(EARTH, 104, 30, 114, 25, 30).box(EARTH, 115, 25, 140, 30).ramp(EARTH, 141, 25, 151, 30, 30)
l.rivals = (8, 420, 300); l.kit = ["none", "guard", "balloons", "none", "shield"]; spots(l, guard=[(236, 20), (220, 25)])
l.sol = [B(120, 25, 60), B(116, 25, 60), G(130, 25, 60), G(128, 25, 60), K(229, 20, -2600), G(228, 20, -1), G(230, 20, -1), K(243, 20, -1), C(-1), C(-100)]

l = level("HALFWAY HOUSE", "NOBODY LIVES THERE. SOMEBODY KEEPS PUTTING THE LIGHT OUT.", "TWO LAMPS, TWO ROOMS, NO WAY ROUND.", 15, 10, 13, torch=4, bow=2, shield=1, bg=1, chase=1, guards=1, time=600, wide=1)
l.song = 10; l.box(EARTH, 0, 30, 255, 39).box(STONE, 92, 14, 163, 29).room(92, 21, 163, 29).teeth(92, 163, 13).box(STONE, 126, 21, 129, 24)
l.hall(94, 21, 125, 29, 110, 30, 1).hall(130, 21, 161, 29, 146, 30, 1); l.bats = 10; l.keep = (1984, 240, -1); l.view = (900, 120)
l.rivals = (8, 380, 900); l.kit = ["none", "balloons", "none", "shield"]
l.sol = [T(110, 29, 60), B(112, 30, 200), B(108, 30, 200), G(116, 30, 200), G(118, 30, 200), G(120, 30, 3600), G(121, 30, 3700), T(146, 29, 5400), G(150, 30, -1), G(148, 30, -1), K(232, 30, -300), G(234, 30, -1), C(-60), C(-60), C(-60)]

l = level("SPECIAL OCCASIONS", "THREE KEGS IN THREE WALLS. IT IS SOMEBODY'S BIRTHDAY.", "ONE TORCH EACH. COUNT TO TEN. COUNT EVERYBODY.", 14, 9, 13, torch=3, bow=2, wall=1, stones=8, bg=2, chase=1, guards=1, time=600, wide=1)
l.song = 7; l.box(EARTH, 0, 30, 255, 39); l.keep = (1984, 240, -1); l.view = (900, 130)
for a in (70, 124, 178): l.box(EARTH, a, 14, a + 7, 29).box(STONE, a - 5, 30, a + 12, 32).box(AIR, a, 26, a + 2, 29).keg(a + 1, 30)
l.rivals = (8, 260, 1600); l.kit = ["none", "none", "balloons"]
l.sol = [T(71, 29, 60), T(125, 29, -300), T(179, 29, -300), B(150, 30, -60), B(147, 30, -1), G(156, 30, -1), G(158, 30, -1), K(232, 30, -2000), G(234, 30, -1), C(-200)]

l = level("MOB RULE", "TWO GATES, TWO HALLS AND A LOT OF OPINIONS.", "FOUR AT A TIME. THE OTHERS CAN WATCH, AND CARRY.", 16, 10, 14, mob=3, bow=2, shield=1, bg=1, chase=1, guards=1, time=600, wide=1)
l.song = 8; l.box(EARTH, 0, 30, 255, 39); l.keep = (1984, 240, -1); l.view = (900, 130); l.bats = 10
for a in (74, 148):
    l.box(STONE, a, 13, a + 43, 29).room(a, 20, a + 43, 29).teeth(a, a + 43, 12).box(STONE, a, 20, a + 2, 24).box(WOOD, a, 25, a + 1, 29).box(STONE, a + 41, 20, a + 43, 24).hall(a + 6, 20, a + 38, 29, a + 22, 30)
l.rivals = (8, 90, 30); l.most = 6; l.kit = ["guard", "guard", "guard", "guard", "none", "balloons"]; spots(l, guard=[(104, 30), (110, 30), (176, 30), (184, 30)])
l.sol = [B(60, 30, 60), B(57, 30, 60), M(70, 30, 300), M(144, 30, -60), M(228, 30, -60), G(232, 30, -1), C(-1)]

# ---- hard
l = level("THE SIEGE", "NO GATE. ONE WINDOW. TWELVE OF THEM, AND THEY CAN SEE US.", "FOUR FLOORS DOWN IS A LONG WAY TO FALL WITH A FLAG.", 18, 9, 12, rope=2, bow=4, shield=2, torch=2, wall=1, stones=8, mob=1, bg=0, chase=2, guards=2, time=720, wide=1)
l.song = 7; l.box(EARTH, 0, 31, 255, 39); F = [31, 26, 21, 16]; s = castle(l, 1, 4, 50, F, 11, gate=False, windows=[1]); l.home = (64, 248, 1); l.keep = (1948, 128, -1); l.view = (1500, 130); l.bats = 8
l.sally = (1948, 128, -1); l.ramp(EARTH, 120, 31, 130, 26, 31).box(EARTH, 131, 26, 144, 31).ramp(EARTH, 145, 26, 155, 31, 31); l.archer(210, 26, -1)
l.hall(s.c(47), 22 - 5, s.c(6), 20, s.c(30), 21)
l.rivals = (12, 380, 500); l.most = 8; l.kit = ["rope", "none", "balloons", "guard", "shield", "bow"]; spots(l, rope=[(204, 28)], guard=[(232, 16), (222, 26)], bow=[(178, 31)])
l.sol = [B(134, 26, 60), B(137, 26, 60), B(131, 26, 60), G(142, 26, 60), G(140, 26, 60), K(178, 31, -3800), S(200, 31, -60), K(210, 26, -60), K(222, 26, -1), T(s.c(30), 20, -60), K(232, 16, -1), G(234, 16, -1), K(243, 16, -1), C(-60), C(-60), C(-60)]

l = level("THE LAMPLIGHTERS", "TWO HOUSES, FOUR LAMPS, AND THEY WALK PAST ALL OF THEM.", "LEAVE SOMEBODY WITH EVERY LAMP. LEAVE SOMEBODY AT HOME.", 19, 11, 16, torch=6, bow=3, shield=2, mob=1, wall=1, stones=8, bg=1, chase=2, guards=1, time=720, wide=1)
l.song = 10; l.box(EARTH, 0, 30, 255, 39); l.keep = (1984, 240, -1); l.view = (900, 120); l.bats = 12
for a in (66, 150):
    l.box(STONE, a, 14, a + 39, 29).room(a, 21, a + 39, 29).teeth(a, a + 39, 13).box(STONE, a + 18, 21, a + 21, 24).hall(a + 2, 21, a + 17, 29, a + 10, 30, 1).hall(a + 22, 21, a + 37, 29, a + 30, 30, 1)
l.rivals = (11, 340, 700); l.most = 7; l.kit = ["none", "balloons", "shield", "none", "both"]
l.sol = [T(76, 29, 60), G(79, 30, -60), T(96, 29, -1), S(103, 30, -60), G(99, 30, -1), G(101, 30, -1), B(94, 30, -1), B(91, 30, -1), G(102, 30, 3500), G(100, 30, 3600), T(160, 29, 6900), G(163, 30, -60), T(180, 29, -1), G(183, 30, -60), K(232, 30, -1), G(234, 30, -1), C(-60), C(-60), C(-60)]

l = level("THE HIGH WIRE", "THREE ROPES, NO NET, SOME BATS.", "WHATEVER YOU SHOOT ACROSS, THEY WILL USE TOO.", 17, 10, 14, harpoon=3, bow=3, shield=1, wall=1, stones=8, bg=2, chase=1, guards=1, time=720, wide=1)
l.song = 6; l.box(EARTH, 0, 24, 58, 39).box(EARTH, 86, 20, 112, 39).box(EARTH, 142, 20, 168, 39).box(EARTH, 197, 24, 255, 39)
for a, b in ((59, 85), (113, 141), (169, 196)): l.box(MOAT, a, 37, b, 39)
l.home = (64, 192, 1); l.keep = (1984, 192, -1); l.view = (900, 110); l.archer(158, 20, -1); l.bats = 6
l.rivals = (9, 340, 1500); l.most = 6; l.kit = ["none", "balloons", "none", "guard", "none"]; spots(l, guard=[(160, 20)])
l.sol = [Z(86, 20, 60), Z(142, 20, -200), S(150, 20, -100), K(158, 20, -60), Z(197, 24, -200), B(100, 20, -1), B(97, 20, -1), G(106, 20, -1), G(108, 20, -1), K(158, 20, -2600), K(232, 24, -60), G(234, 24, -1), G(230, 24, -1), C(-60), C(-60), C(-60)]

l = level("EVERYBODY AT ONCE", "TWO CASTLES, ONE HILL, AND NOBODY WILL SAY SORRY FIRST.", "THIS IS THE LAST ONE THAT ENDS.", 22, 12, 17, bow=4, shield=2, rope=2, torch=4, ladder=1, harpoon=1, mob=2, wall=2, stones=12, bg=0, chase=2, guards=2, time=0, wide=1)
l.song = 9; F = [30, 25, 20, 15]; doors(l, 4, F); l.box(EARTH, 0, 30, 255, 39); l.view = (900, 130); l.bats = 10; l.again = 1
for right in (0, 1): s = castle(l, right, 4, 46, F, 9, windows=[1, 2] if right else None)
for n in (1, 2): l.hall(s.c(43), F[n] - 4, s.c(6), F[n] - 1, s.c(26), F[n], n % 2)
l.ramp(EARTH, 96, 30, 108, 24, 30).box(EARTH, 109, 24, 146, 30).ramp(EARTH, 147, 24, 159, 30, 30); gulf(l, 122, 133, 24, 28).box(WOOD, 122, 24, 133, 24); l.archer(214, 25, -1)
l.rivals = (14, 400, 600); l.most = 9; l.kit = ["none", "mob", "balloons", "guard", "torch", "shield", "bow"]; spots(l, guard=[(s.c(20), 15), (s.c(30), 25)], torch=[(133, 24)], bow=[(180, 30)])
l.sol = [S(121, 24, 60), B(114, 24, 60), B(111, 24, 60), B(108, 24, 60), G(118, 24, 60), G(116, 24, 60), S(122, 24, 4200), G(119, 24, 4990), K(180, 30, 5600), M(s.c(16), 15, 7900), G(s.c(18), 15, -1), G(s.c(20), 15, -1), K(243, 15, -1), C(-1), M(s.c(16), 15, -100), C(-100), C(-100)]

# ---- spare places, with an end to them
def ends(name, n, quota, gold, rivals, kit, sol, time=480, **jobs):
    l = next(q for q in SPARE if q.name == name); SPARE.remove(l); L.append(l)
    l.n, l.quota, l.gold, l.rivals, l.kit, l.sol, l.time, l.endless, l.again, l.most, l.stones = n, quota, gold, rivals, kit, sol, time, 0, 0, 0, jobs.pop("stones", 0)
    l.given = jobs; l.spots = [q for q in l.spots if q[0] in kit and (q[0] != "bow" or name not in ("THE BALCONIES", "THE OVERHANG"))];      # nobody is to sit right over the only rope
    l.home2 = None if name != "THE BALCONIES" else l.home2
ends("THE OLD BRIDGE", 13, 8, 11, (8, 240, 300), ["none", "balloons", "none", "torch"], [B(38, 30, 60), B(36, 30, 60), G(44, 30, 60), G(46, 30, 60), K(100, 30, 900), G(80, 30, 900), G(104, 30, -1), G(106, 30, -1), C(-60), C(-60), C(-60)], bow=2, shield=1, harpoon=1)
ends("THE LANDING", 13, 8, 11, (7, 260, 600), ["none", "none", "balloons"], [B(34, 30, 60), Y(51, 30, 60), Y(76, 30, -60), G(64, 30, -60), G(66, 30, -1), K(100, 30, -1600), G(104, 30, -1), C(-200)], ladder=2, bow=1, shield=1)
ends("THE HIGH ROAD", 14, 9, 12, (9, 220, 200), ["none", "balloons", "bow", "none"], [B(60, 24, 60), B(58, 24, 60), G(64, 24, 60), G(66, 24, 60), S(76, 18, 2600), K(100, 16, -300), G(104, 16, -1), C(-200)], bow=2, shield=1, wall=1, stones=4)
ends("THE WELL", 13, 8, 11, (7, 260, 900), ["none", "none", "balloons"], [X(50, 24, 60), X(77, 24, -100), B(70, 30, -1), G(74, 30, -1), G(73, 30, -1), K(100, 19, -1800), G(104, 19, -1), C(-200)], rope=2, bow=1, shield=1)
ends("THE SCAFFOLD", 13, 8, 11, (8, 240, 300), ["none", "balloons", "none", "bow"], [B(34, 31, 60), B(32, 31, 60), G(38, 31, 60), G(40, 31, 60), S(74, 29, -2600), K(100, 31, -200), G(104, 31, -1), C(-200)], bow=2, shield=2, torch=1)
ends("THE KEYHOLE", 14, 9, 12, (9, 200, 200), ["none", "balloons", "none", "guard", "shield"], [B(44, 30, 60), B(41, 30, 60), G(52, 30, 60), G(54, 30, 60), S(60, 30, 2600), K(100, 30, -300), G(104, 30, -1), C(-200)], bow=2, shield=2, wall=1, stones=4)
ends("THE ARCH", 15, 9, 13, (11, 180, 150), ["none", "balloons", "dig", "none", "bow", "guard", "both"], [B(52, 16, 60), B(50, 16, 60), G(56, 16, 60), G(58, 16, 60), G(33, 30, 60), K(100, 30, -3200), G(104, 30, -1), C(-200)], bow=3, shield=1, dig=1, wall=1, stones=4)
ends("THE RAMPARTS", 16, 10, 14, (11, 190, 200), ["rope", "none", "balloons", "rope", "shield", "bow"], [B(36, 30, 60), B(34, 30, 60), G(39, 28, 60), G(40, 28, 60), X(43, 24, 2900), X(50, 26, -60), X(77, 26, -60), K(100, 30, -1500), G(104, 30, -1), G(106, 30, -1), C(-60), C(-60), C(-60)], rope=4, bow=3, shield=1)
ends("THE BALCONIES", 16, 10, 14, (11, 190, 200), ["none", "balloons", "none", "harpoon", "bow", "torch", "both"], [B(38, 34, 60), B(36, 34, 60), G(42, 34, 60), G(44, 34, 60), G(42, 18, 80), G(46, 34, 3500), G(47, 34, 3600), Z(81, 18, -200), G(100, 18, -200), K(103, 18, -1), G(106, 18, -1), C(-60), C(-60), C(-60)], bow=3, shield=1, harpoon=2, wall=1, stones=4)
ends("THE OVERHANG", 16, 10, 14, (10, 200, 200), ["none", "balloons", "rope", "none", "bow", "shield"], [B(36, 25, 60), B(34, 25, 60), G(38, 25, 60), G(39, 25, 60), Z(74, 15, 2600), S(84, 15, 5500), G(90, 15, -1), K(100, 15, -100), G(104, 15, -1), G(106, 15, -1), C(-60), C(-60), C(-60)], harpoon=1, rope=2, bow=3, shield=1)
assert not SPARE and len(L) - n_before == 24, len(L) - n_before
FRESH = [L.pop() for _ in range(24)][::-1]
OLD = L[:72]

# ================================================================== who comes when.  One page to learn on, one with more to it, one for the hard ones, and then the places
TRAINING = ["KNOCK KNOCK", "MIND THE GAP", "TORCHES, PLEASE", "THE LONG WAY DOWN", "RETURN TO SENDER", "THE FAR SIDE", "BRING A TOWEL", "UNINVITED GUESTS",
            "OVER THE TOP", "HARD HATS", "WINDOW SHOPPING", "THE SCENIC ROUTE", "LIGHTS OUT", "THE HIGH GROUND", "HOME INVASION", "A QUIET WORD",
            "BRICK BY BRICK", "HANG IN THERE", "SPECIAL DELIVERY", "BURNING BRIDGES", "CROSSFIRE", "BACK FOR SECONDS", "DOWN THE TOWER", "SURROUNDED",
            "CHIMNEY SWEEPS", "TWO AT A TIME", "THEY LIKE IT DARK", "TWO HOUSES", "MIND THE LADDER", "KNOCK FIRST", "TUG OF WAR", "RAIDERS!"]
MEDIUM = ["THREE FLOORS DOWN", "KEEP OFF THE BRIDGE", "THE LANDING", "ROPE WALKERS", "THE LONG WEEKEND", "THE MINE", "THE OLD BRIDGE", "AIR MAIL",
          "THE TOLL ROAD", "FOUR FLOORS, THREE TORCHES", "THE HIGH ROAD", "MEANWHILE, DOWNSTAIRS", "THE SERVANTS' STAIRS", "HALFWAY HOUSE", "THE WELL", "KEG PARTY",
          "HOLD THE FORT", "THE DUNGEON", "NEIGHBOURS WITH OPINIONS", "THE SCAFFOLD", "THE LONG FUSE", "SPECIAL OCCASIONS", "PRISONER EXCHANGE", "THE QUARRY",
          "ROLLING STONES", "LEFT HAND, RIGHT HAND", "THE KEYHOLE", "THE AQUEDUCT", "MOB RULE", "THREE BRIDGES", "CHANGE HERE", "HOUSE CALLS"]
HARD = ["SIEGE WEATHER", "THE GREAT WALL", "ROOFTOPS", "THE ARCH", "SHORT FUSES", "THE BACK STAIRS", "THE HIGH WIRE", "UNDER THE MOAT",
        "NIGHT SHIFT", "SNAKES AND LADDERS", "THE ISLAND", "THE BALCONIES", "THE BELFRY", "THE WHOLE ORCHESTRA", "THE LOCKSMITH", "THE NIGHT WATCH",
        "THE CHANNEL", "THE RAMPARTS", "MUSICAL CHAIRS", "HALF TIME", "THE SIEGE", "ONE OF US", "THE HANDLE IS INSIDE", "THE OVERHANG",
        "LAST ONE HOME", "FULL HOUSE", "THE LAMPLIGHTERS", "HOLD THE LINE", "THE LAST LADDER", "HOME BEFORE DARK", "TORCHES AND PITCHFORKS", "EVERYBODY AT ONCE"]
for song, names in {13: ("THE FAR SIDE", "HANG IN THERE", "THE HIGH WIRE", "ROPE WALKERS", "ROOFTOPS", "THE BELFRY", "THE CHASM", "THE EAGLE'S NESTS"),
                    14: ("A QUIET WORD", "KNOCK FIRST", "NEIGHBOURS WITH OPINIONS", "MOB RULE", "TORCHES AND PITCHFORKS", "THE CROSSROADS", "THE GRAND GALLERY"),
                    15: ("THE SCENIC ROUTE", "THE LONG WEEKEND", "THE TOLL ROAD", "THE AQUEDUCT", "THE HIGH ROAD", "THE CAUSEWAY", "THE LAKE HOUSE", "THE LANDING"),
                    16: ("BRICK BY BRICK", "SPECIAL OCCASIONS", "THE QUARRY", "THE SCAFFOLD", "SHORT FUSES", "THE CHANNEL", "MOLEHILL MOUNTAIN", "THE BREWERY")}.items():
    for l in L + FRESH:
        if l.name in names: l.song = song
for n, l in enumerate(OLD + FRESH, 1): l.id = n         # where its stars are on the memory card: never change these, only add to them
ORDER = {l.name: l for l in OLD + FRESH}
assert [len(TRAINING), len(MEDIUM), len(HARD)] == [32] * 3 and set(TRAINING + MEDIUM + HARD) == set(ORDER), set(ORDER) ^ set(TRAINING + MEDIUM + HARD)
L[:72] = [ORDER[n] for n in TRAINING + MEDIUM + HARD]
for l in L[:32]: l.time = l.time or 420                 # a clock while learning; after that nobody counts
for l in L[32:96]: l.time = 0

for l in L:
    if l.shift: down(l, l.shift)
    l.phys = int(l.post is not None); l.guards = l.guards or 0
    l.back = l.back or l.home[:2]; l.sally = l.sally or l.keep; l.post = l.post or l.home[:2]
    fight = l.rivals[0] > 0 or l.chase > 0 or l.fight
    l.jobs = [-1 if j == "claim" or (j in ("guard", "attack") and fight) or (j == "dig" and (l.given.get(j) or l.given.get("wall"))) else l.given.get(j, 0) for j in JOBS]


FIELDS = ("bg song n quota gold time stones chase guards phys hx hy hd kx ky kd rn revery rfirst bx by fx fy sx sy sd "
          "again most held rheld jx jy jd endless h2x h2y h2d h2n r2x r2y r2d r2n px py wide top")
LISTS = "jobs roofs kit spots obj sol bats moats rungs dark"

def ceilings(l):                       # (row, column, height) of open wall with a ceiling over it
    for r in range(2, 34):
        for k in range(3, l.W - 4):
            open_ = lambda r, k: l.inside[r][k] and l.g[r][k] == 0
            if not open_(r, k) or open_(r - 1, k): continue
            h = 0
            while r + h < H and open_(r + h, k): h += 1
            yield r, k, h

def roosts(l):                         # where bats hang: x, y of the ceiling
    fit = [(r, k) for r, k, h in ceilings(l) if h >= 5 and l.g[r - 1][k] in (STONE, EARTH) and k % 9 in (0, 8)]
    n = min(len(fit), l.bats if l.bats is not None else 3)
    return [q for i in range(n) for r, k in [fit[(2 * i + 1) * len(fit) // (2 * n)]] for q in (k * 8 + 4, r * 8)]


def main():
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    with open(os.path.join(ROOT, "assets", "levels.csv"), "w") as f:
        top = 0
        for l in L:
            l.top = top; top += H * (l.W // W)
            for half in range(0, l.W, W):              # the right half of a wide one under the left one
                for r in range(H): f.write(",".join(str(l.g[r][c] + 10 * l.inside[r][c] + 20 * stands(l.g, c, r)) for c in range(half, half + W)) + "\n")
    # Everything else about a level: one long row of numbers in ROM, first where each level's begin.
    # FIELDS says what follows what; src/level_data.lua, which reads them, is written from it too
    data = []
    for l in L:
        rf = []                             # roofs: x, y at the ends, y in the middle, half width, a front?
        for p, st, own in zip((l.home, l.keep), l.style, (l.roof, l.kroof)):
            if own: rf += [own[0], own[1], own[1], own[2], 0]
            else: assert st == "front", l.name; top, side, mid = front(p[1]); rf += [p[0], p[1] - side - 7, p[1] - top - 7, 44, 1]
        water = lambda r, c: 0 <= c < l.W and l.g[r][c] == MOAT and l.g[r - 1][c] != MOAT
        moats = [q for r in range(1, H) for c in range(l.W) if water(r, c) and not water(r, c - 1) for q in (r * 8, c * 8, next(k for k in range(c, l.W + 1) if not water(r, k)) - c)]
        s = []
        for e in l.sol:                     # job (99 aim, 98 recall), x, y, tick, men
            if e[0] == "aim": s += [99, e[1], e[2], e[3], 0]
            elif e[0] == "recall": s += [98, e[1], e[2], e[3], 0]
            else: j = JOBS.index(e[0]); s += [j + 1] + list(e[1:4]) + [e[4] if len(e) > 4 else CREW[j]]
        v = dict(zip(FIELDS.split(), (l.bg, l.song, l.n, l.quota, l.gold, l.time, l.stones, l.chase, l.guards, l.phys) + l.home + l.keep + l.rivals + l.back + l.post + l.sally
                     + (l.again, l.most, l.held, l.rheld) + (l.jail or (0, 0, 1)) + (l.endless,)
                     + (l.home2 + (1,) if l.home2 else (0, 0, 1, 0)) + (l.sally2 or (0, 0, 1, 0))
                     + (l.view or (460, 130)) + (l.W * 8, l.top), strict=True))
        lists = (l.jobs, rf, [KITS[k] for k in l.kit], [q for k, x, y in l.spots for q in (KITS[k], x, y)], [q for o in l.obj for q in o], s, roosts(l), moats, [q for e in l.rungs for q in e], [q for e in l.dark for q in e])
        one = [v[k] for k in FIELDS.split()]
        for q in lists: one += [len(q)] + list(q)
        data.append([int(q) for q in one])
    flat, at = [], len(L)
    for one in data: flat.append(at); at += len(one)
    for one in data: flat += one
    flat += [0] * (-len(flat) % 16)
    with open(os.path.join(ROOT, "assets", "level_data.csv"), "w") as f:
        for i in range(0, len(flat), 16): f.write(",".join(map(str, flat[i:i + 16])) + "\n")
    out = ["-- made by tools/levels.py: do not edit", "", "function level_fields(l)                       -- in the order in which they lie in LDATA"]
    out += ["    l.%s = next_number()" % k for k in FIELDS.split()] + ["    l.%s = next_list()" % k for k in LISTS.split()] + ["end", "", "STAR_ID = { " + ", ".join(str(l.id) for l in L if not l.endless) + " }      -- by which number the memory card knows a level"]
    with open(os.path.join(ROOT, "src", "level_data.lua"), "w") as f:
        f.write("\n".join(out) + "\n")
    strings.write(os.path.join(ROOT, "src", "text_data.lua"), [(l.name, l.hint1, l.hint2) for l in L])
    print("levels:", len(L))


if __name__ == "__main__":
    main()
