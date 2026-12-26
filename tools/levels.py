#!/usr/bin/env python3
"""Every level of RAIDERS, as data.

A level is a grid of 128 x 40 cells of 8 px (1024 x 320 px).  Cell kinds:
  +10 inside a castle: its back wall shows where earth or wood is gone
  0 air   1 earth (dig, bash, blast, boulder)   2 stone (nothing hurts it)
  3 wood (burns)   4 a ladder laid flat (burns)   5 moat (splash)

`make levels` writes assets/levels.csv (all grids, one under the other) and
src/level_data.lua.  gen_art.py paints each level from the same grids.

Solutions: every level carries one, played by SHOW ME HOW in the pause menu and
by `make check`, which proves in v32sim that the level can be won.  A step is
  (job, x, y, not_before_tick [, men])
"give this order with the cursor at x, y", as soon as there are `men` in the camp
(the whole crew if left out); one that is refused is tried again a second later. Or
  ("aim", catapult, range, tick)       ("recall", x, y, tick)
"""
import os, sys
import strings
W, H = 128, 40
AIR, EARTH, STONE, WOOD, PLANK, MOAT = range(6)
CREW = [2, 1, 3, 1, 1, 1, 2, 3, 1, 2, 1]                  # as in src/orders.lua
JOBS = ["claim", "guard", "attack", "bow", "shield", "rope", "ladder", "dig", "auger", "wall", "torch"]
KITS = dict(none=0, balloons=1, shield=2, both=3, rope=4, torch=5, ladder=6)      # what rivals bring
def front(y):                          # heights of a castle front whose door is at y: middle tower, side towers, wall between
    top = max(50, min(118, y - 62)); return top, max(46, top - 22), max(46, top - 48)
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


class Level:
    def __init__(s, name, hint1, hint2, n, quota, gold, time=360, bg=0, stones=0, chase=0, fight=None, guards=None, **jobs):
        s.name, s.hint1, s.hint2 = name, hint1, hint2
        s.n, s.quota, s.gold, s.time, s.bg, s.stones, s.chase = n, quota, gold, time, bg, stones, chase
        s.guards = guards              # men on their roof, with a balloon each
        s.shift = 0                    # rows to move the whole level down, for some sky over a roof
        s.roof, s.kroof = None, None   # home, keep: x, y, half width of a roof, if it is not a castle front's
        s.fight, s.given = fight, jobs     # claim, guard and attack need only men; so does digging
        assert set(jobs) <= set(JOBS), jobs
        s.g = [[AIR] * W for _ in range(H)]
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
        s.song = 1                     # 1 march, 2 sneak, 3 castle, 4 battle, 5 fair, 6 mine, 7 siege, 8 fronts, 9 finale
        s.inside = [[0] * W for _ in range(H)]
        s.style = ("front", "front")   # home, keep: a castle front, or a "door" inside one
        s.view = None                  # what the level card shows: x, y

    def box(s, k, c0, r0, c1, r1):     # inclusive
        for r in range(max(r0, 0), min(r1, H - 1) + 1):
            for c in range(max(c0, 0), min(c1, W - 1) + 1):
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
l.sol = [("aim", 1, 3, 60), ("torch", 490, 96, 70), ("guard", 364, 154, 700), ("dig", 570, 234, 1300), ("claim", 0, 0, 2200)]

l = level("BRING A TOWEL", "ONE SLINGER. MANY DRY SHIRTS.", "SEND THE SHIELD TO WHERE THE TROUBLE IS.",
          10, 7, 10, shield=1, auger=1, fight=1, bg=1, guards=1)
l.song = 2
l.home = (64, 144, 1); l.keep = (960, 224, -1)
l.back = (64, 224)
l.box(STONE, 0, 18, 100, 20).box(EARTH, 0, 18, 58, 20).box(EARTH, 71, 18, 84, 20)
l.box(STONE, 99, 4, 101, 20)
l.box(EARTH, 0, 28, 127, 39)
l.archer(95, 18)
l.sol = [("shield", 756, 130, 60), ("auger", 620, 130, 1200), ("claim", 0, 0, 1700)]

l = level("UNINVITED GUESTS", "THEY HAVE A LEVEL TO WIN TOO. YOURS.", "A GUARD WINS THREE ARGUMENTS. ATTACKERS COME IN THREES.",
          12, 8, 11, auger=1, ladder=1, chase=2, guards=1)
l.song = 4
l.box(EARTH, 0, 30, 127, 39).box(AIR, 40, 30, 84, 39).box(MOAT, 40, 37, 84, 39).box(EARTH, 40, 30, 84, 31)
l.box(STONE, 37, 30, 39, 39).box(STONE, 85, 30, 87, 39)
l.rivals = (9, 150, 60)
l.sol = [("guard", 300, 226, 60), ("guard", 260, 226, 200), ("guard", 220, 226, 400), ("recall", 300, 226, 1290), ("recall", 260, 226, 1690), ("guard", 860, 226, 2400), ("guard", 840, 226, 2400), ("claim", 0, 0, 2500)]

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
l.sol = [("shield", 388, 186, 60), ("torch", 460, 270, 1100), ("claim", 0, 0, 1900)]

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
l.sol = [("aim", 2, 1, 40), ("torch", 390, 236, 60), ("aim", 1, 3, 900), ("guard", 640, 226, 1000), ("guard", 660, 226, 1100), ("guard", 880, 226, 2600), ("guard", 860, 226, 2600), ("recall", 876, 226, 3300), ("guard", 880, 226, 3320), ("claim", 0, 0, 4300), ("aim", 2, 3, 4300)]

l = level("TUG OF WAR", "A GATE, A MOAT, A HILL AND A SLINGER.", "ONE THING AT A TIME. PREFERABLY IN THAT ORDER.",
          13, 9, 12, time=420, torch=1, ladder=1, dig=1, shield=1, bg=2, guards=1)
l.song = 4
l.box(EARTH, 0, 30, 45, 39).box(MOAT, 46, 36, 57, 39).box(EARTH, 58, 30, 127, 39)
l.box(WOOD, 32, 19, 33, 29).box(STONE, 43, 30, 45, 39).box(STONE, 58, 30, 60, 39)
l.box(EARTH, 68, 17, 80, 29).box(EARTH, 71, 15, 78, 16)
l.archer(87, 30)
l.rivals = (5, 200, 900)
l.sol = [("torch", 260, 200, 60), ("ladder", 416, 232, 500), ("dig", 534, 226, 900), ("guard", 468, 226, 1700), ("guard", 460, 226, 1700), ("guard", 452, 226, 1700), ("recall", 560, 226, 2090), ("shield", 690, 226, 3700), ("claim", 0, 0, 4300)]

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
l.sol = [("bow", 330, 154, 60), ("bow", 300, 154, 100), ("guard", 270, 154, 300), ("rope", 372, 200, 2300), ("guard", 890, 226, 2700), ("guard", 910, 226, 2700), ("claim", 0, 0, 3000)]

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

def down(l, n):                        # the whole level, n rows
    mv = lambda p: p and (p[0], p[1] + 8 * n) + tuple(p[2:])
    l.g = [[AIR] * W for _ in range(n)] + l.g[:H - n]; l.inside = [[0] * W for _ in range(n)] + l.inside[:H - n]
    for k in ("home", "keep", "back", "home2", "sally", "sally2", "post", "roof", "kroof"): setattr(l, k, mv(getattr(l, k)))
    l.spots = [(k, x, y + 8 * n) for k, x, y in l.spots]
    l.obj = [o[:2] + (o[2] + 8 * n,) + o[3:5] + (o[5] + n * (o[0] == 5),) + o[6:] for o in l.obj]
    l.sol = [e if e[0] == "aim" else (e[0], e[1], e[2] + 8 * n * (e[2] > 0)) + tuple(e[3:]) for e in l.sol]

for l in L:
    if l.shift: down(l, l.shift)
    l.phys = int(l.post is not None); l.guards = l.guards or 0
    l.back = l.back or l.home[:2]; l.sally = l.sally or l.keep; l.post = l.post or l.home[:2]
    fight = l.rivals[0] > 0 or l.chase > 0 or l.fight
    l.jobs = [-1 if j == "claim" or (j in ("guard", "attack") and fight) or (j == "dig" and (l.given.get(j) or l.given.get("wall"))) else l.given.get(j, 0) for j in JOBS]


def main():
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    with open(os.path.join(ROOT, "assets", "levels.csv"), "w") as f:
        for l in L:
            for row, room in zip(l.g, l.inside):
                f.write(",".join(str(k + 10 * i) for k, i in zip(row, room)) + "\n")
    out = ["-- made by tools/levels.py: do not edit", "LEVELS = {}"]
    for i, l in enumerate(L, 1):
        out.append('LEVELS[%d] = { n = %d, quota = %d, gold = %d, time = %d, bg = %d, stones = %d, chase = %d,'
                   % (i, l.n, l.quota, l.gold, l.time, l.bg, l.stones, l.chase))
        out.append("  jobs = { %s }, hx = %d, hy = %d, hd = %d, kx = %d, ky = %d, kd = %d," % ((", ".join(map(str, l.jobs)),) + l.home + l.keep))
        out.append("  rn = %d, revery = %d, rfirst = %d, bx = %d, by = %d," % (l.rivals + l.back))
        out.append("  fx = %d, fy = %d, sx = %d, sy = %d, sd = %d, kit = { %s }," % (l.post + l.sally + (", ".join(str(KITS[k]) for k in l.kit),)))
        rf = []                             # roofs: x, y at the ends, y in the middle, half width, a front?
        for p, st, own in zip((l.home, l.keep), l.style, (l.roof, l.kroof)):
            if own: rf += [own[0], own[1], own[1], own[2], 0]
            else: assert st == "front", l.name; top, side, mid = front(p[1]); rf += [p[0], p[1] - side - 7, p[1] - top - 7, 44, 1]
        out.append("  roofs = { %s }, guards = %d, phys = %d," % (", ".join(map(str, rf)), l.guards, l.phys))
        out.append("  spots = { %s }," % ", ".join("%d, %d, %d" % (KITS[k], x, y) for k, x, y in l.spots))
        out.append("  h2x = %d, h2y = %d, h2d = %d, h2n = %d, r2x = %d, r2y = %d, r2d = %d, r2n = %d," % ((l.home2 + (1,) if l.home2 else (0, 0, 1, 0)) + (l.sally2 or (0, 0, 1, 0))))
        moat = [(r, c) for r in range(H) for c in range(W) if l.g[r][c] == MOAT]
        mr, mc, mw = (moat[0][0] * 8, moat[0][1] * 8, max(c for r, c in moat) - moat[0][1] + 1) if moat else (0, 0, 0)
        v = l.view or (460, 130)
        out.append("  moat = %d, moatx = %d, moatw = %d, song = %d, px = %d, py = %d," % (mr, mc, mw, l.song, v[0], v[1]))
        out.append("  obj = { %s }," % ", ".join(str(v) for o in l.obj for v in o))
        s = []
        for e in l.sol:                     # job (99 aim, 98 recall), x, y, tick, men
            if e[0] == "aim": s += [99, e[1], e[2], e[3], 0]
            elif e[0] == "recall": s += [98, e[1], e[2], e[3], 0]
            else: j = JOBS.index(e[0]); s += [j + 1] + list(e[1:4]) + [e[4] if len(e) > 4 else CREW[j]]
        out.append("  sol = { %s } }" % ", ".join(map(str, s)))
    with open(os.path.join(ROOT, "src", "level_data.lua"), "w") as f:
        f.write("\n".join(out) + "\n")
    strings.write(os.path.join(ROOT, "src", "text_data.lua"), [(l.name, l.hint1, l.hint2) for l in L])
    print("levels:", len(L))


if __name__ == "__main__":
    main()
