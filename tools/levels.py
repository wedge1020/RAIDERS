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
JOBS = ["climb", "rappel", "shield", "ladder", "bash", "auger", "torch", "fork"]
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
        s.obj, s.sol = [], []
        s.song = 1                     # 1 march, 2 sneak, 3 castle, 4 battle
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
    def archer(s, c, r, d=-1):           s.obj.append((2, c * 8 + 4, r * 8, d, 0, 0, 0)); return s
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
          12, 8, 10, torch=2, ladder=1, shield=2, bg=1)
l.song = 2
l.box(EARTH, 0, 30, 59, 39).box(EARTH, 74, 30, 127, 39).box(MOAT, 60, 36, 73, 39)
l.box(WOOD, 36, 20, 37, 29).box(WOOD, 60, 30, 73, 30).box(WOOD, 74, 19, 75, 29)
l.box(STONE, 57, 31, 59, 39).box(STONE, 74, 30, 76, 39)
l.sol = [("torch", 1, 120, 1), ("torch", 2, 400, 1), ("shield", 3, 440, 1), ("shield", 4, 380, 1), ("ladder", 3, 0, 0, 1450), ("shield", 4, 0, 0, 1520)]

# 4 ---------------------------------------------------------------- dig
l = level("THE LONG WAY DOWN", "THEIR KEEP IS DOWNSTAIRS. NOBODY BUILT STAIRS.", "A SHORT DROP IS FINE. A LONG ONE IS A LESSON.",
          12, 8, 11, auger=2, shield=1, bash=1)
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
l = level("POINTY END FIRST", "ONE ARCHER. MANY BOTTOMS.", "A SHIELD STOPS ARROWS. IT ALSO STOPS RAIDERS.",
          12, 8, 11, shield=1, auger=1, bg=1)
l.song = 2
l.home = (64, 144, 1); l.keep = (960, 224, -1)
l.back = (64, 224)
l.box(STONE, 0, 18, 100, 20).box(EARTH, 0, 18, 58, 20).box(EARTH, 71, 18, 84, 20)
l.box(STONE, 99, 4, 101, 20)
l.box(EARTH, 0, 28, 127, 39)
l.archer(95, 18)
l.sol = [("shield", 1, 616, 1), ("auger", 2, 586, 1)]

# 7 ---------------------------------------------------------------- rivals
l = level("UNINVITED GUESTS", "THEY HAVE A LEVEL TO WIN TOO. YOURS.", "A PITCHFORK WINS THREE ARGUMENTS, THEN IT BENDS.",
          14, 7, 9, every=60, auger=1, ladder=1, fork=1, shield=1)
l.song = 4
l.box(EARTH, 0, 30, 127, 39).box(AIR, 40, 30, 84, 39).box(MOAT, 40, 37, 84, 39).box(EARTH, 40, 30, 84, 31)
l.box(STONE, 37, 30, 39, 39).box(STONE, 85, 30, 87, 39)
l.rivals = (14, 110, 60)
l.sol = [("auger", 1, 400, 1), ("shield", 2, 320, 1), ("ladder", 2, 0, 0, 2520), ("fork", 3, 0, 0, 1700)]

# 8 ---------------------------------------------------------------- climb, rappel, keg
l = level("OVER THE TOP", "THE KEG IS ON THEIR SIDE. THE FIRE IS ON YOURS.", "ANYBODY CAN CLIMB UP. BRING A ROPE FOR DOWN.",
          12, 8, 11, climb=1, rappel=1, torch=1, shield=1)
l.song = 2
l.box(EARTH, 0, 30, 127, 39).box(STONE, 56, 30, 76, 32)
l.box(EARTH, 62, 15, 65, 29).keg(67, 30)
l.sol = [("climb", 1, 100, 1), ("rappel", 1, 130, 1), ("torch", 1, 160, 1), ("shield", 2, 400, 1), ("shield", 2, 0, 0, 1450)]

# ------------------------------------------------------------------ a tower, from the top
l = level("DOWN THE TOWER", "FOUR FLOORS, NO STAIRS, ONE CRANKY ARCHER.", "TWO HANDS: ONE TORCH, OR ONE PITCHFORK.",
          14, 7, 9, every=60, torch=1, fork=1, shield=1, bg=1)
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
          14, 10, 12, every=60, shield=1, fork=2, bg=2)
l.box(EARTH, 0, 30, 127, 39).box(STONE, 52, 30, 74, 32)
l.box(EARTH, 61, 14, 63, 29).box(EARTH, 60, 12, 64, 14)
l.lobber(104, 30, -1, -64, -126, 130)
l.sol = [("fork", 1, 200, 1), ("fork", 2, 200, 1), ("shield", 3, 400, 1), ("shield", 3, 0, 0, 1500)]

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
          16, 8, 11, every=60, time=420, torch=1, ladder=1, bash=1, fork=2, shield=2, bg=2)
l.song = 4
l.box(EARTH, 0, 30, 45, 39).box(MOAT, 46, 36, 57, 39).box(EARTH, 58, 30, 127, 39)
l.box(WOOD, 32, 19, 33, 29).box(STONE, 43, 30, 45, 39).box(STONE, 58, 30, 60, 39)
l.box(EARTH, 68, 17, 80, 29).box(EARTH, 71, 15, 78, 16)
l.archer(87, 30)
l.rivals = (4, 300, 900)
l.sol = [("torch", 1, 100, 1), ("shield", 3, 330, 1), ("shield", 4, 290, 1), ("fork", 1, 0, 0, 700), ("ladder", 3, 0, 0, 800), ("shield", 4, 0, 0, 860), ("bash", 0, 480, 1), ("fork", 0, 500, 1, 1000)]

# ------------------------------------------------------------------ both castles, cut open
l = level("TWO HOUSES", "THEIR GATE IS SHUT. SO ARE THEY, BEHIND IT.", "THE LEVER IS ON THEIR ROOF. SO IS THE BAD IDEA.",
          16, 8, 11, every=60, time=420, fork=2, shield=1, bg=2)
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
          18, 8, 10, every=60, time=420, torch=2, fork=2, auger=1, shield=1, rappel=1, bg=0)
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

for l in L: l.back = l.back or l.home[:2]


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
        moat = [(r, c) for r in range(H) for c in range(W) if l.g[r][c] == MOAT]
        mr, mc, mw = (moat[0][0] * 8, moat[0][1] * 8, max(c for r, c in moat) - moat[0][1] + 1) if moat else (0, 0, 0)
        hf, kf = [p[1] - 149 if st == "front" and p[1] > 160 else 0 for p, st in zip((l.home, l.keep), l.style)]
        v = l.view or (460, 130)
        out.append("  hf = %d, kf = %d, moat = %d, moatx = %d, moatw = %d, song = %d, px = %d, py = %d," % (hf, kf, mr, mc, mw, l.song, v[0], v[1]))
        out.append("  obj = { %s }," % ", ".join(str(v) for o in l.obj for v in o))
        s = []
        for e in l.sol:                     # job(9 = aim), raider, x, dir, tick, ymin, ymax
            if e[0] == "aim": s += [9, e[1], e[2], 0, e[3], 0, 999]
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
