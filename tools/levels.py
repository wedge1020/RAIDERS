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
  (job, raider, x, dir [, not_before_tick [, y_min, y_max]])
"when raider N (0: anybody) is past x going dir, give the job", or
  ("aim", catapult, range, tick)
"""
import os, sys
import strings
W, H = 128, 40
AIR, EARTH, STONE, WOOD, PLANK, MOAT = range(6)
JOBS = ["climb", "rappel", "shield", "ladder", "bash", "auger", "torch", "fork", "halt", "bow", "fence"]
KITS = dict(none=0, fork=1, shield=2, climb=3, rope=4, torch=5, ladder=6, scout=7)   # what rivals bring; a scout climbs and ropes
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


class Level:
    def __init__(s, name, hint1, hint2, n, quota, gold, every=70, time=360, bg=0, **jobs):
        s.name, s.hint1, s.hint2 = name, hint1, hint2
        s.n, s.quota, s.gold, s.every, s.time, s.bg = n, quota, gold, every, time, bg
        s.jobs = [jobs.get(j, 0) for j in JOBS]
        assert set(jobs) <= set(JOBS), jobs
        s.g = [[AIR] * W for _ in range(H)]
        s.home = (64, 240, 1)          # door: x, floor y, way out
        s.keep = (960, 240, -1)
        s.back = None                  # where the flag must go, if not to the home door
        s.rivals = (0, 0, 0)           # how many, every, first at
        s.kit = ["none"]              # handed out to rivals in turn, see KITS
        s.sally = None                 # the door rivals come from and run back to, if not the keep
        s.home2 = s.sally2 = None      # a second way out: x, y, way, and every how many-th uses it
        s.post = None                  # where our flag stands, if not at the home door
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

# 1 ---------------------------------------------------------------- bash
l = level("KNOCK KNOCK", "SOMEBODY LEFT A HILL IN THE WAY.", "GIVE A RAIDER THE PICK. HE KNOWS WHAT TO DO.",
          10, 6, 10, bash=2)
l.box(EARTH, 0, 30, 127, 39)
l.box(EARTH, 49, 15, 63, 30).box(EARTH, 52, 13, 60, 15)
l.ramp(EARTH, 76, 30, 84, 26, 30).ramp(EARTH, 85, 26, 93, 30, 30)
l.sol = [("bash", 1, 200, 1)]

# 2 ---------------------------------------------------------------- build
l = level("MIND THE GAP", "THE MOAT IS COLD AND FULL OF OPINIONS.", "A LADDER GOES ACROSS A GAP, OR UP A WALL. BOTH WAYS.",
          12, 8, 12, ladder=3)
l.box(EARTH, 0, 30, 47, 39).box(EARTH, 60, 30, 127, 39).box(MOAT, 48, 36, 59, 39)
l.box(STONE, 45, 30, 47, 39).box(STONE, 60, 30, 62, 39).box(STONE, 82, 20, 90, 29)
l.sol = [("ladder", 1, 120, 1), ("ladder", 2, 120, 1), ("ladder", 3, 120, 1)]

# 3 ---------------------------------------------------------------- torch
l = level("TORCHES, PLEASE", "WOOD BURNS. BRIDGES ARE ALSO WOOD.", "FIRE IS NOT A PICKY EATER.",
          12, 8, 10, torch=2, ladder=1, halt=2, bg=1)
l.song = 2
l.box(EARTH, 0, 30, 59, 39).box(EARTH, 74, 30, 127, 39).box(MOAT, 60, 36, 73, 39)
l.box(WOOD, 36, 20, 37, 29).box(WOOD, 60, 30, 73, 30).box(WOOD, 74, 19, 75, 29)
l.box(STONE, 57, 31, 59, 39).box(STONE, 74, 30, 76, 39)
l.sol = [("torch", 1, 120, 1), ("torch", 2, 400, 1), ("halt", 3, 440, 1), ("halt", 4, 380, 1), ("ladder", 3, 0, 0, 1448), ("halt", 3, 0, 0, 1450), ("halt", 4, 0, 0, 1520)]

# 4 ---------------------------------------------------------------- dig
l = level("THE LONG WAY DOWN", "THEIR KEEP IS DOWNSTAIRS. NOBODY BUILT STAIRS.", "A SHORT DROP IS FINE. A LONG ONE IS A LESSON.",
          12, 8, 11, auger=2, halt=1, bash=1)
l.song = 2
l.home = (64, 96, 1); l.keep = (960, 256, -1)
l.back = (64, 256)
l.box(EARTH, 0, 12, 72, 17).box(STONE, 70, 4, 73, 17).box(STONE, 44, 12, 58, 17)
l.box(EARTH, 38, 22, 92, 26).box(STONE, 90, 16, 92, 26).box(STONE, 62, 22, 68, 26)
l.box(EARTH, 0, 32, 127, 39).box(EARTH, 100, 16, 103, 31)
l.sol = [("auger", 1, 492, 1), ("auger", 2, 600, 1, 0, 150, 190), ("bash", 3, 640, 1, 0, 220, 260)]

# 5 ---------------------------------------------------------------- catapults
l = level("RETURN TO SENDER", "POINT AT A CATAPULT AND PRESS A TO SET ITS RANGE.", "THE RAIDERS DID NOT READ THE WAIVER.",
          12, 8, 12, every=80, bg=2)
l.box(EARTH, 0, 30, 40, 39).box(STONE, 38, 30, 40, 39).box(MOAT, 41, 36, 88, 39)
l.box(STONE, 52, 30, 65, 39).box(EARTH, 55, 30, 62, 34).box(EARTH, 89, 30, 127, 39).box(STONE, 89, 30, 91, 39)
l.catapult(36, 30, 1, 1).catapult(63, 30, 1, 1).catapult(92, 30, -1, 1).catapult(54, 30, -1, 1)
l.sol = [("aim", 1, 2, 60), ("aim", 2, 3, 120), ("aim", 3, 3, 180), ("aim", 4, 2, 240)]

# ------------------------------------------------------------------ inside a keep
l = level("HOME INVASION", "NOBODY ANSWERS THE DOOR. TRY THE ROOF.", "THE HATCH IS WOOD, SO BURN IT. THE LEVER LIFTS THE GATE.",
          12, 7, 10, every=70, torch=1, bash=1, bg=0)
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
l.sol = [("aim", 1, 3, 60), ("torch", 1, 90, 1), ("bash", 2, 700, -1, 0, 230, 260), ("bash", 3, 700, -1, 0, 230, 260)]

# 6 ---------------------------------------------------------------- shield + dig
l = level("POINTY END FIRST", "ONE ARCHER. MANY BOTTOMS.", "GIVE THE FIRST ONE A SHIELD. NOTHING GETS PAST THE FRONT.",
          12, 8, 11, shield=1, auger=1, bg=1)
l.song = 2
l.home = (64, 144, 1); l.keep = (960, 224, -1)
l.back = (64, 224)
l.box(STONE, 0, 18, 100, 20).box(EARTH, 0, 18, 58, 20).box(EARTH, 71, 18, 84, 20)
l.box(STONE, 99, 4, 101, 20)
l.box(EARTH, 0, 28, 127, 39)
l.archer(95, 18)
l.sol = [("shield", 1, 300, 1), ("auger", 2, 590, 1)]

# 7 ---------------------------------------------------------------- rivals
l = level("UNINVITED GUESTS", "THEY HAVE A LEVEL TO WIN TOO. YOURS.", "A PITCHFORK WINS THREE ARGUMENTS, THEN IT BENDS.",
          14, 7, 9, every=60, auger=1, ladder=1, fork=1, halt=1)
l.song = 4
l.box(EARTH, 0, 30, 127, 39).box(AIR, 40, 30, 84, 39).box(MOAT, 40, 37, 84, 39).box(EARTH, 40, 30, 84, 31)
l.box(STONE, 37, 30, 39, 39).box(STONE, 85, 30, 87, 39)
l.rivals = (14, 110, 60)
l.sol = [("auger", 1, 400, 1), ("halt", 2, 320, 1), ("ladder", 2, 0, 0, 2518), ("halt", 2, 0, 0, 2520), ("fork", 3, 0, 0, 1700)]

# 8 ---------------------------------------------------------------- climb, rappel, keg
l = level("OVER THE TOP", "THE KEG IS ON THEIR SIDE. THE FIRE IS ON YOURS.", "ANYBODY CAN CLIMB UP. BRING A ROPE FOR DOWN.",
          12, 8, 11, climb=1, rappel=1, torch=1, halt=1)
l.song = 2
l.box(EARTH, 0, 30, 127, 39).box(STONE, 56, 30, 76, 32)
l.box(EARTH, 62, 15, 65, 29).keg(67, 30)
l.sol = [("climb", 1, 100, 1), ("rappel", 1, 130, 1), ("torch", 1, 160, 1), ("halt", 2, 400, 1), ("halt", 2, 0, 0, 1450)]

# ------------------------------------------------------------------ a tower, from the top
l = level("DOWN THE TOWER", "FOUR FLOORS, NO STAIRS, ONE CRANKY ARCHER.", "TWO HANDS: ONE TORCH, OR ONE PITCHFORK.",
          14, 7, 9, every=60, torch=1, fork=1, halt=1, bg=1)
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
l.sol = [("fork", 3, 200, 1), ("torch", 0, 330, 1, 0, 270, 300)] 

# 9 ---------------------------------------------------------------- lobber
l = level("SPECIAL DELIVERY", "THEY KEEP THROWING ROCKS AT THEIR OWN WALL.", "IT WOULD BE RUDE TO INTERRUPT.",
          14, 10, 12, every=60, halt=1, fork=2, bg=2)
l.box(EARTH, 0, 30, 127, 39).box(STONE, 52, 30, 74, 32)
l.box(EARTH, 61, 14, 63, 29).box(EARTH, 60, 12, 64, 14)
l.lobber(104, 30, -1, -64, -126, 130)
l.sol = [("fork", 1, 200, 1), ("fork", 2, 200, 1), ("halt", 3, 400, 1), ("halt", 3, 0, 0, 1500)]

# 10 --------------------------------------------------------------- rivals, bridge, catapult
l = level("BURNING BRIDGES", "THEY FOUND THE BRIDGE. HOW NICE FOR THEM.", "A CATAPULT WILL THROW A MAN WITH A TORCH.",
          14, 5, 7, every=70, torch=1, fork=3, bg=1)
l.song = 4
l.box(EARTH, 0, 30, 47, 39).box(MOAT, 48, 36, 68, 39).box(EARTH, 69, 30, 127, 39)
l.box(STONE, 45, 30, 47, 39).box(STONE, 69, 30, 71, 39).box(WOOD, 48, 30, 68, 30)
l.catapult(40, 30, 1, 1).catapult(76, 30, -1, 3)
l.rivals = (14, 120, 60)
l.sol = [("torch", 1, 120, 1), ("aim", 1, 3, 500), ("fork", 2, 140, 1), ("fork", 3, 140, 1), ("fork", 4, 140, 1)]

# 11 --------------------------------------------------------------- the lot
l = level("TUG OF WAR", "A GATE, A MOAT, A HILL AND AN ARCHER.", "ONE THING AT A TIME. PREFERABLY IN THAT ORDER.",
          16, 8, 11, every=60, time=420, torch=1, ladder=1, bash=1, fork=2, halt=2, bg=2)
l.song = 4
l.box(EARTH, 0, 30, 45, 39).box(MOAT, 46, 36, 57, 39).box(EARTH, 58, 30, 127, 39)
l.box(WOOD, 32, 19, 33, 29).box(STONE, 43, 30, 45, 39).box(STONE, 58, 30, 60, 39)
l.box(EARTH, 68, 17, 80, 29).box(EARTH, 71, 15, 78, 16)
l.archer(87, 30)
l.rivals = (4, 300, 900)
l.sol = [("torch", 1, 100, 1), ("halt", 3, 330, 1), ("halt", 4, 290, 1), ("fork", 1, 0, 0, 700), ("ladder", 3, 0, 0, 798), ("halt", 3, 0, 0, 800), ("halt", 4, 0, 0, 860), ("bash", 0, 480, 1), ("fork", 0, 500, 1, 1000)]

# ------------------------------------------------------------------ both castles, cut open
l = level("TWO HOUSES", "THEIR GATE IS SHUT. SO ARE THEY, BEHIND IT.", "THE LEVER IS ON THEIR ROOF. SO IS THE BAD IDEA.",
          16, 8, 11, every=60, time=420, fork=2, halt=1, bg=2)
l.song = 4; l.style = ("door", "door"); l.view = (640, 100)
l.home = (76, 208, 1); l.keep = (948, 208, -1)
l.box(MOAT, 40, 36, 85, 39)
l.box(STONE, 0, 14, 39, 39).room(3, 15, 36, 25).room(37, 21, 39, 25).teeth(0, 39, 13)
l.box(STONE, 84, 15, 127, 39).room(87, 16, 124, 25).room(84, 22, 86, 25).box(STONE, 124, 11, 127, 14)
l.box(WOOD, 40, 26, 83, 26).box(STONE, 54, 26, 61, 39).box(STONE, 70, 27, 71, 39).box(STONE, 47, 27, 48, 39).box(STONE, 77, 27, 78, 39)
l.catapult(58, 26, 1, 1).lever(104, 15, 85, 22, 4)
l.rivals = (8, 140, 60)
l.sol = [("aim", 1, 3, 30), ("aim", 1, 1, 690), ("fork", 0, 610, 1, 1000, 150, 210), ("fork", 0, 610, 1, 1090, 150, 210)]

# 12 --------------------------------------------------------------- finale
l = level("RAIDERS!", "EVERYTHING THEY HAVE. EVERYTHING YOU HAVE LEFT.", "MIND THE KEG. MIND THE DROP. MIND THE MANNERS.",
          18, 8, 10, every=60, time=420, torch=2, fork=2, auger=1, halt=1, rappel=1, bg=0)
l.song = 4
l.home = (64, 112, 1)
l.back = (428, 192)
l.box(EARTH, 0, 14, 30, 39).box(STONE, 28, 14, 30, 39).box(MOAT, 31, 36, 45, 39)
l.box(STONE, 46, 14, 67, 39).box(AIR, 65, 18, 67, 23).room(50, 18, 64, 23).box(EARTH, 50, 14, 63, 17)
l.box(STONE, 46, 10, 47, 13).box(STONE, 66, 9, 67, 13).box(WOOD, 65, 18, 66, 23)
l.box(EARTH, 68, 25, 127, 39).ramp(EARTH, 84, 25, 94, 30).box(AIR, 84, 22, 94, 29).ramp(EARTH, 84, 25, 94, 30).box(AIR, 95, 22, 127, 29)
l.box(STONE, 68, 25, 84, 39).ramp(STONE, 84, 25, 94, 30)
l.catapult(24, 14, 1, 1).keg(57, 14).lobber(107, 30, -1, -48, -110, 300)
l.rivals = (8, 240, 600)
l.sol = [("aim", 1, 3, 30), ("torch", 1, 100, 1), ("torch", 0, 420, 1, 700, 180, 200), ("fork", 3, 100, 1), ("fork", 4, 100, 1)]

# ================================================================== the second half: two hands full
# 16 --------------------------------------------------------------- shield held up
l = level("HARD HATS", "WHAT GOES UP COMES DOWN HERE.", "HE HOLDS THE SHIELD OVER HIS HEAD WHEN HE HAS TO.",
          12, 8, 11, every=60, shield=1, halt=1, bg=2)
l.song = 7
l.box(EARTH, 0, 30, 127, 39).ramp(EARTH, 14, 30, 20, 26, 30).ramp(EARTH, 21, 26, 28, 30, 30)
l.box(STONE, 44, 30, 72, 32).box(STONE, 92, 30, 108, 32)
l.lobber(102, 30, -1, -64, -126, 84)
l.sol = [("shield", 1, 100, 1), ("halt", 2, 330, 1), ("halt", 2, 0, 0, 1500)]

# 17 --------------------------------------------------------------- our own archers
l = level("THE HIGH GROUND", "THEY BRING THEIR OWN LADDERS. VERY THOUGHTFUL.", "AN ARCHER SHOOTS FAR, AND OVER THINGS.",
          14, 7, 10, every=70, bow=2, fork=1, halt=2, bg=0)
l.song = 8
l.home = (64, 168, 1)
l.box(EARTH, 0, 30, 127, 39).box(EARTH, 0, 21, 44, 30).box(STONE, 43, 21, 45, 30)
l.ramp(EARTH, 66, 30, 74, 26, 30).ramp(EARTH, 75, 26, 83, 30, 30)
l.rivals = (9, 130, 60); l.kit = ["none", "ladder", "fork"]
l.sol = [("halt", 1, 330, 1), ("fork", 1, 0, 0, 900), ("bow", 2, 290, 1, 1120), ("bow", 3, 270, 1, 1120), ("halt", 4, 230, 1, 1200), ("halt", 4, 0, 0, 2250)]

# 18 --------------------------------------------------------------- two floors, two jobs to do
l = level("MEANWHILE, DOWNSTAIRS", "YOU GO UPSTAIRS. THEY COME DOWNSTAIRS.", "EVERY THIRD RAIDER LEAVES BY THE LOWER DOOR. USE HIM WELL.",
          15, 10, 13, every=70, bash=1, shield=1, bow=2, fence=2, halt=1, bg=1)
l.song = 8
l.home = (64, 128, 1); l.keep = (960, 128, -1); l.home2 = (64, 256, 1, 3); l.sally = (960, 256, -1); l.post = (150, 256)
l.box(STONE, 0, 16, 127, 18).box(EARTH, 20, 16, 50, 18).box(EARTH, 0, 32, 127, 39)
l.box(EARTH, 56, 6, 62, 15).box(EARTH, 58, 4, 61, 6)
l.archer(98, 16)
l.rivals = (10, 130, 100); l.kit = ["none", "shield", "fork"]
l.sol = [("shield", 1, 100, 1), ("bash", 1, 200, 1), ("halt", 2, 300, 1), ("bow", 3, 230, 1), ("bow", 6, 210, 1), ("fence", 9, 270, 1), ("fence", 12, 255, 1)]

# 19 --------------------------------------------------------------- from both sides
l = level("SURROUNDED", "GOOD NEWS: WE CAN ATTACK IN ANY DIRECTION.", "A BARRICADE BUYS TIME. AN ARCHER SPENDS IT.",
          15, 6, 8, every=70, fence=1, bow=3, fork=1, bg=2)
l.song = 4; l.view = (320, 130)
l.home = (516, 192, 1); l.home2 = (516, 192, -1, 3); l.keep = (960, 240, -1); l.sally2 = (40, 240, 1, 2)
l.box(EARTH, 0, 30, 127, 39).ramp(EARTH, 34, 30, 46, 24, 30).box(EARTH, 47, 24, 82, 30).ramp(EARTH, 83, 24, 95, 30, 30)
l.box(STONE, 60, 24, 69, 26)
l.rivals = (12, 110, 60); l.kit = ["none", "none", "fork"]
l.sol = [("bow", 1, 560, 1), ("bow", 3, 440, -1), ("fence", 6, 400, -1), ("bow", 4, 590, 1), ("fork", 5, 0, 0)]

# 20 --------------------------------------------------------------- shoot the man with the ladder
l = level("MIND THE LADDER", "ONE OF THEM HAS A LADDER. DO NOT LET HIM USE IT.", "THE REST WILL DROP IN ON YOU DOWNSTAIRS.",
          15, 9, 12, every=70, auger=1, bow=2, fork=2, halt=1, bg=1)
l.song = 5; l.view = (420, 90)
l.home = (64, 136, 1); l.keep = (960, 224, -1); l.sally = (960, 136, -1); l.back = (64, 224); l.post = (470, 136)
l.box(EARTH, 0, 17, 66, 19).box(STONE, 0, 17, 20, 19).box(STONE, 50, 17, 68, 19).box(STONE, 80, 17, 127, 19).box(EARTH, 0, 28, 127, 39)
l.rivals = (9, 160, 100); l.kit = ["none", "none", "ladder"]
l.sol = [("bow", 1, 530, 1), ("bow", 2, 510, 1), ("auger", 3, 300, 1), ("fork", 4, 0, 0, 0, 200, 230), ("fork", 5, 0, 0, 0, 200, 230)]

# 21 --------------------------------------------------------------- crossfire
l = level("CROSSFIRE", "TWO ARCHERS. ONE SHIELD. DO THE ARITHMETIC.", "HE CANNOT LOOK FORWARD AND UP AT THE SAME TIME.",
          14, 10, 13, every=70, shield=2, bow=2, halt=1, bg=0)
l.song = 6; l.view = (420, 90)
l.box(EARTH, 0, 30, 127, 39).box(STONE, 74, 25, 90, 26).box(STONE, 50, 30, 75, 32)
l.archer(75, 25, -1, True).archer(80, 30, -1)
l.sol = [("shield", 1, 100, 1), ("shield", 2, 100, 1), ("bow", 3, 430, 1), ("bow", 4, 400, 1), ("halt", 5, 350, 1), ("halt", 5, 0, 0, 1300)]

# 22 --------------------------------------------------------------- shields on their side
l = level("TWO AT A TIME", "NOW THEY HAVE SHIELDS. HOW UNFAIR.", "NOBODY CAN HACK AT A BARRICADE AND HIDE.",
          14, 8, 11, every=70, bow=3, fence=1, torch=1, halt=1, bg=2)
l.song = 7
l.box(EARTH, 0, 30, 127, 39).ramp(EARTH, 20, 30, 28, 26, 30).ramp(EARTH, 29, 26, 37, 30, 30)
l.rivals = (8, 200, 60); l.kit = ["shield", "none", "shield", "fork"]
l.sol = [("fence", 1, 330, 1), ("bow", 2, 280, 1), ("bow", 3, 255, 1), ("bow", 4, 225, 1), ("halt", 5, 180, 1), ("torch", 0, 300, 1, 2600), ("halt", 5, 0, 0, 2500)]

# 23 --------------------------------------------------------------- three floors down
l = level("THE MINE", "THE WAY IN IS DOWN. THE WAY DOWN IS UP TO YOU.", "THEIR TORCHES EAT BARRICADES. YOURS EATS A KEG.",
          16, 9, 12, every=70, auger=2, torch=1, bow=2, halt=1, fork=1, bg=1)
l.song = 6; l.style = ("front", "door"); l.view = (400, 100)
l.home = (64, 80, 1); l.keep = (120, 256, 1); l.back = (960, 256); l.sally = (960, 80, -1)
l.box(EARTH, 0, 10, 127, 39).room(4, 16, 123, 20).room(4, 25, 123, 31)
l.box(STONE, 0, 10, 24, 15).box(STONE, 52, 10, 127, 15).box(STONE, 0, 21, 80, 24).box(STONE, 96, 21, 127, 24)
l.box(EARTH, 62, 16, 65, 20).box(STONE, 122, 16, 123, 20).keg(60, 21)
l.rivals = (9, 170, 60); l.kit = ["torch", "none", "fork"]
l.sol = [("bow", 1, 460, 1), ("bow", 2, 440, 1), ("auger", 3, 330, 1), ("torch", 5, 0, 0, 0, 160, 176), ("halt", 6, 326, 1, 0, 160, 176), ("halt", 6, 0, 0, 1500), ("auger", 0, 710, 1, 0, 160, 176)]

# 24 --------------------------------------------------------------- catapult, there and back
l = level("AIR MAIL", "THERE IS NO ROAD UP. THERE IS A CATAPULT.", "FIRST CLASS GOES OVER THE MOAT. TORCHES GO SECOND CLASS.",
          15, 9, 13, every=80, torch=1, shield=1, bg=0)
l.song = 5; l.view = (330, 120)
l.keep = (960, 160, -1); l.sally = (960, 240, -1)
l.box(EARTH, 0, 30, 40, 39).box(STONE, 39, 30, 40, 39).box(MOAT, 41, 36, 62, 39).box(EARTH, 63, 30, 127, 39).box(STONE, 63, 30, 64, 39)
l.box(WOOD, 41, 30, 62, 30).box(STONE, 56, 20, 127, 22).box(EARTH, 82, 20, 90, 22)
l.catapult(35, 30, 1, 2).catapult(66, 20, -1, 1).archer(98, 20)
l.rivals = (10, 120, 60); l.kit = ["none", "fork"]
l.sol = [("torch", 1, 100, 1), ("aim", 1, 1, 60), ("aim", 1, 3, 480), ("shield", 2, 100, 1), ("aim", 2, 2, 100)]

# 25 --------------------------------------------------------------- our castle, from both sides
l = level("HOLD THE FORT", "THE FLAG IS ON THE ROOF. THEY ARE GOOD AT ROOFS.", "EVERY FOURTH RAIDER COMES OUT UP TOP.",
          16, 7, 11, every=70, bow=2, fork=3, shield=1, ladder=2, halt=1, bg=2)
l.song = 7; l.style = ("door", "front"); l.view = (370, 100)
l.home = (560, 240, 1); l.home2 = (590, 112, -1, 4); l.post = (520, 112); l.sally2 = (40, 240, 1, 2)
l.box(EARTH, 0, 30, 127, 39).box(STONE, 54, 14, 82, 30).room(58, 17, 78, 20).room(58, 23, 82, 29).teeth(54, 82, 13)
l.archer(110, 30).box(STONE, 92, 19, 94, 29)
l.rivals = (12, 165, 60); l.kit = ["none", "scout"]
l.sol = [("ladder", 1, 570, 1), ("shield", 1, 600, 1, 400), ("bow", 4, 0, 0, 0, 0, 120), ("bow", 8, 0, 0, 0, 0, 120), ("fork", 2, 0, 0), ("fork", 3, 0, 0), ("halt", 6, 650, 1), ("fork", 5, 0, 0), ("ladder", 3, 950, -1, 900), ("ladder", 5, 950, -1, 900)]

# 26 --------------------------------------------------------------- a bridge worth keeping
l = level("KEEP OFF THE BRIDGE", "WE NEED THAT BRIDGE. THEY BROUGHT TORCHES.", "GET ACROSS FIRST. THEN BE RUDE FROM A DISTANCE.",
          15, 8, 11, every=65, bow=2, shield=1, halt=1, fork=2, bg=1)
l.song = 8
l.box(EARTH, 0, 30, 36, 39).box(STONE, 34, 30, 36, 39).box(MOAT, 37, 36, 54, 39).box(EARTH, 55, 30, 127, 39).box(STONE, 55, 30, 57, 39)
l.box(WOOD, 37, 30, 54, 30).ramp(EARTH, 76, 30, 84, 26, 30).ramp(EARTH, 85, 26, 93, 30, 30)
l.rivals = (10, 140, 260); l.kit = ["torch", "none", "torch", "shield"]
l.sol = [("bow", 1, 480, 1), ("bow", 2, 470, 1), ("halt", 3, 440, 1), ("fork", 3, 0, 0), ("halt", 3, 0, 0, 1700), ("fork", 4, 0, 0)]

# 27 --------------------------------------------------------------- up through their keep
l = level("THE SERVANTS' STAIRS", "THREE FLOORS, NO STAIRS, AND A DRAUGHT.", "UP IS TWO LADDERS. DOWN IS JUST GRAVITY.",
          15, 8, 11, every=70, time=420, ladder=2, shield=2, bash=1, fork=2, bg=1)
l.song = 3; l.style = ("front", "door"); l.view = (420, 100)
l.keep = (940, 80, -1)
l.box(EARTH, 0, 30, 127, 39).box(STONE, 40, 2, 124, 29)
l.room(40, 21, 62, 29).room(57, 20, 62, 20).room(57, 11, 88, 19).room(83, 10, 88, 10).room(83, 4, 120, 9)
l.box(EARTH, 48, 21, 53, 29).teeth(41, 124, 1)
l.archer(86, 20, -1).archer(108, 10, -1)
l.rivals = (5, 400, 500); l.kit = ["none", "rope"]
l.sol = [("bash", 1, 300, 1), ("ladder", 1, 440, 1), ("shield", 3, 100, 1), ("fork", 4, 100, 1), ("ladder", 5, 520, 1), ("shield", 6, 100, 1), ("fork", 7, 100, 1)]

# 28 --------------------------------------------------------------- one party opens the door for the other
l = level("LEFT HAND, RIGHT HAND", "THE LEVER IS DOWNSTAIRS. THE GATE IS UPSTAIRS.", "SO ARE THEY. IN BOTH PLACES.",
          16, 9, 12, every=70, bow=2, fork=3, shield=1, halt=2, bg=0)
l.song = 8; l.view = (420, 90)
l.home = (64, 128, 1); l.home2 = (64, 248, 1, 2); l.keep = (960, 128, -1); l.sally = (960, 248, -1); l.sally2 = (900, 128, -1, 3)
l.box(STONE, 0, 16, 127, 18).box(EARTH, 30, 16, 46, 18).box(EARTH, 0, 31, 127, 39).box(STONE, 60, 4, 60, 15)
l.lever(92, 31, 60, 10, 6).archer(104, 31)
l.post = (150, 128)
l.rivals = (11, 200, 300); l.kit = ["none", "none", "none", "fork", "shield"]
l.sol = [("halt", 1, 380, 1), ("shield", 2, 0, 0), ("bow", 4, 330, 1), ("halt", 6, 440, 1), ("fork", 1, 0, 0), ("fork", 7, 0, 0), ("fork", 3, 0, 0), ("bow", 5, 440, 1), ("halt", 1, 0, 0, 1300)]

# 29 --------------------------------------------------------------- kegs
l = level("KEG PARTY", "SOMEBODY LEFT TWO KEGS ABOUT. HOW FESTIVE.", "ONE MAN, ONE TORCH, ONE BANG. STAND WELL BACK.",
          16, 7, 10, every=70, torch=2, halt=2, bow=2, ladder=1, bg=2)
l.song = 5; l.view = (430, 120)
l.home = (64, 160, 1); l.post = (300, 248); l.sally = (960, 248, -1); l.keep = (960, 160, -1); l.home2 = (64, 248, 1, 4)
l.box(EARTH, 0, 20, 127, 23).box(STONE, 0, 20, 64, 23).box(STONE, 88, 20, 127, 23).box(EARTH, 0, 31, 127, 39)
l.box(EARTH, 50, 10, 53, 19).keg(48, 20).box(EARTH, 76, 9, 79, 19).keg(74, 20)
l.rivals = (10, 170, 60); l.kit = ["none", "none", "fork"]
l.sol = [("torch", 1, 100, 1), ("halt", 2, 240, 1), ("bow", 4, 280, 1), ("bow", 8, 260, 1), ("torch", 2, 0, 0, 740), ("halt", 2, 0, 0, 750), ("halt", 3, 200, 1, 757), ("halt", 5, 200, 1, 757), ("halt", 6, 200, 1, 757), ("halt", 7, 200, 1, 757), ("halt", 9, 200, 1, 757), ("halt", 10, 200, 1, 757), ("halt", 11, 200, 1, 757), ("halt", 13, 200, 1, 757), ("halt", 3, 0, 0, 1460), ("ladder", 3, 0, 0, 1450), ("halt", 5, 0, 0, 1460), ("ladder", 5, 0, 0, 1450), ("halt", 6, 0, 0, 1460), ("ladder", 6, 0, 0, 1450), ("halt", 7, 0, 0, 1460), ("ladder", 7, 0, 0, 1450), ("halt", 9, 0, 0, 1460), ("ladder", 9, 0, 0, 1450), ("halt", 10, 0, 0, 1460), ("ladder", 10, 0, 0, 1450), ("halt", 11, 0, 0, 1460), ("ladder", 11, 0, 0, 1450), ("halt", 13, 0, 0, 1460), ("ladder", 13, 0, 0, 1450)]

# 30 --------------------------------------------------------------- bad weather
l = level("SIEGE WEATHER", "CLOUDY, WITH ROCKS BY THE AFTERNOON.", "TWO CATAPULTS, ONE ARCHER, TWO SHIELDS. YOUR MOVE.",
          16, 8, 11, every=70, time=420, shield=2, fork=3, halt=2, bash=1, bow=2, bg=1)
l.song = 7; l.view = (400, 120)
l.box(EARTH, 0, 30, 127, 39).box(STONE, 36, 30, 72, 32).box(EARTH, 50, 14, 55, 29).box(EARTH, 51, 12, 54, 13)
l.box(STONE, 72, 30, 116, 32)
l.lobber(88, 30, -1, -64, -126, 104).archer(94, 30, -1, True).lobber(110, 30, -1, -48, -110, 150)
l.rivals = (6, 260, 700); l.kit = ["fork", "none"]
l.sol = [("bash", 2, 200, 1), ("shield", 1, 100, 1), ("halt", 3, 250, 1), ("fork", 3, 0, 0), ("bow", 5, 200, 1), ("bow", 6, 180, 1), ("shield", 4, 100, 1)]

# 31 --------------------------------------------------------------- everything at once
l = level("THE WHOLE ORCHESTRA", "ROCKS, ROPES, SHIELDS, FORKS. AND A ONE, AND A TWO.", "FIRST MAKE THE FLAG SAFE. THEN GO AND BE RUDE.",
          18, 9, 14, every=65, time=480, bow=3, fence=2, fork=2, shield=2, torch=1, ladder=1, halt=1, bg=2)
l.song = 9; l.view = (400, 110)
l.home = (64, 128, 1); l.home2 = (64, 240, 1, 3); l.post = (150, 240); l.keep = (960, 128, -1); l.sally = (960, 240, -1); l.sally2 = (900, 128, -1, 6)
l.box(STONE, 0, 16, 46, 18).box(STONE, 58, 16, 127, 18).box(EARTH, 0, 30, 127, 39).box(WOOD, 70, 5, 71, 15).box(STONE, 60, 30, 100, 32)
l.archer(94, 16).lobber(106, 16, -1, -48, -110, 170)
l.rivals = (14, 130, 160); l.kit = ["none", "shield", "fork", "none", "scout"]
l.sol = [("bow", 3, 240, 1), ("bow", 6, 220, 1), ("bow", 9, 200, 1), ("fence", 12, 270, 1), ("fence", 15, 255, 1), ("ladder", 1, 300, 1), ("shield", 2, 300, 1), ("halt", 5, 300, 1), ("torch", 1, 480, 1, 600), ("shield", 4, 300, 1), ("fork", 1, 0, 0, 1050), ("fork", 5, 0, 0), ("halt", 5, 0, 0, 1900)]

# 32 --------------------------------------------------------------- the last one
l = level("LAST ONE HOME", "OUR FLAG IS DOWNSTAIRS. THEIRS IS UP THE HILL.", "AND SOMEBODY LEFT THE KETTLE ON.",
          20, 9, 13, every=60, time=540, bow=3, fence=2, fork=3, shield=2, torch=1, ladder=2, halt=2, bash=1, bg=0)
l.song = 9; l.view = (420, 110)
l.home = (64, 152, 1); l.home2 = (64, 240, 1, 3); l.post = (170, 240); l.keep = (930, 104, -1); l.sally = (960, 240, -1); l.sally2 = (860, 104, -1, 5)
l.box(STONE, 0, 19, 44, 21).box(EARTH, 0, 30, 127, 39).box(STONE, 56, 30, 58, 39).box(STONE, 45, 30, 46, 39).box(AIR, 47, 30, 55, 39).box(MOAT, 47, 36, 55, 39).box(WOOD, 47, 30, 55, 30)
l.box(STONE, 57, 19, 82, 21).box(EARTH, 70, 10, 74, 18).box(STONE, 83, 13, 127, 15).box(STONE, 83, 13, 85, 21)
l.archer(100, 13).archer(110, 13, -1, True)
l.rivals = (16, 130, 160); l.kit = ["none", "torch", "shield", "fork"]
l.sol = [("bow", 3, 240, 1), ("bow", 6, 220, 1), ("bow", 9, 200, 1), ("fence", 12, 290, 1), ("ladder", 1, 200, 1), ("fork", 2, 0, 0), ("bash", 2, 200, 1), ("ladder", 4, 200, 1), ("shield", 5, 200, 1), ("halt", 7, 300, 1), ("fork", 7, 0, 0), ("fork", 8, 0, 0), ("halt", 7, 0, 0, 1900)]

for l in L:
    l.back = l.back or l.home[:2]; l.sally = l.sally or l.keep; l.post = l.post or l.home[:2]


def main():
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    with open(os.path.join(ROOT, "assets", "levels.csv"), "w") as f:
        for l in L:
            for row, room in zip(l.g, l.inside):
                f.write(",".join(str(k + 10 * i) for k, i in zip(row, room)) + "\n")
    out = ["-- made by tools/levels.py: do not edit", "LEVELS = {}"]
    for i, l in enumerate(L, 1):
        out.append('LEVELS[%d] = { n = %d, quota = %d, gold = %d, every = %d, time = %d, bg = %d,'
                   % (i, l.n, l.quota, l.gold, l.every, l.time, l.bg))
        out.append("  jobs = { %s }, hx = %d, hy = %d, hd = %d, kx = %d, ky = %d, kd = %d," % ((", ".join(map(str, l.jobs)),) + l.home + l.keep))
        out.append("  rn = %d, revery = %d, rfirst = %d, bx = %d, by = %d," % (l.rivals + l.back))
        out.append("  fx = %d, fy = %d, sx = %d, sy = %d, sd = %d, kit = { %s }," % (l.post + l.sally + (", ".join(str(KITS[k]) for k in l.kit),)))
        out.append("  h2x = %d, h2y = %d, h2d = %d, h2n = %d, r2x = %d, r2y = %d, r2d = %d, r2n = %d," % ((l.home2 or (0, 0, 1, 0)) + (l.sally2 or (0, 0, 1, 0))))
        moat = [(r, c) for r in range(H) for c in range(W) if l.g[r][c] == MOAT]
        mr, mc, mw = (moat[0][0] * 8, moat[0][1] * 8, max(c for r, c in moat) - moat[0][1] + 1) if moat else (0, 0, 0)
        hf, kf = [p[1] - 149 if st == "front" and p[1] > 160 else 0 for p, st in zip((l.home, l.keep), l.style)]
        v = l.view or (460, 130)
        out.append("  hf = %d, kf = %d, moat = %d, moatx = %d, moatw = %d, song = %d, px = %d, py = %d," % (hf, kf, mr, mc, mw, l.song, v[0], v[1]))
        out.append("  obj = { %s }," % ", ".join(str(v) for o in l.obj for v in o))
        s = []
        for e in l.sol:                     # job(99 = aim), raider, x, dir, tick, ymin, ymax
            if e[0] == "aim": s += [99, e[1], e[2], 0, e[3], 0, 999]
            else:
                e = list(e) + [0, 0, 999][len(e) - 4:]
                s += [JOBS.index(e[0]) + 1] + e[1:]
        out.append("  sol = { %s } }" % ", ".join(map(str, s)))
    with open(os.path.join(ROOT, "src", "level_data.lua"), "w") as f:
        f.write("\n".join(out) + "\n")
    strings.write(os.path.join(ROOT, "src", "text_data.lua"), [(l.name, l.hint1, l.hint2) for l in L])
    print("levels:", len(L))


if __name__ == "__main__":
    main()
