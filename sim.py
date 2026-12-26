"""The game's jump, movement and collision rules, replayed to find the right move for an obstacle."""
import math
from functools import lru_cache

TREX_X, GROUND_Y, BIN = 50, 93, 4          # canvas pixels; BIN = jump-distance resolution
RUNNING = [(22, 0, 17, 16), (1, 18, 30, 9), (10, 35, 14, 8), (1, 24, 29, 5), (5, 30, 21, 4), (9, 34, 15, 4)]
DUCKING = [(1, 18, 55, 25)]
KINDS = {  # type: width, height, collision boxes
    "CACTUS_SMALL": (17, 35, [(0, 7, 5, 27), (4, 0, 6, 34), (10, 4, 7, 14)]),
    "CACTUS_LARGE": (25, 50, [(0, 12, 7, 38), (8, 0, 7, 49), (13, 10, 10, 38)]),
    "PTERODACTYL": (46, 40, [(15, 15, 16, 5), (18, 21, 24, 6), (2, 14, 4, 3), (6, 10, 4, 7), (10, 8, 6, 9)]),
}

def hit(a, b):
    return a[0] < b[0] + b[2] and a[0] + a[2] > b[0] and a[1] < b[1] + b[3] and a[1] + a[3] > b[1]

def boxes_for(kind, size):
    w, h, boxes = KINDS[kind]
    boxes = [list(b) for b in boxes]
    if size > 1:  # same adjustment the game makes for grouped cacti
        boxes[1][2] = w * size - boxes[0][2] - boxes[2][2]
        boxes[2][0] = w * size - boxes[2][2]
    return w * size, h, boxes

def collides(ox, oy, width, height, boxes, ty, ducking):
    outer_t = (TREX_X + 1, ty + 1, 42, 45)
    outer_o = (ox + 1, oy + 1, width - 2, height - 2)
    if not hit(outer_t, outer_o):
        return False
    return any(hit((tx + outer_t[0], tyy + outer_t[1], tw, th), (bx + outer_o[0], by + outer_o[1], bw, bh))
               for tx, tyy, tw, th in (DUCKING if ducking else RUNNING) for bx, by, bw, bh in boxes)

def survives(kind, size, y, speed, mode, start):
    """mode: 'run', 'duck' or 'jump'; start = obstacle's distance ahead of the dino when the move begins."""
    width, height, boxes = boxes_for(kind, size)
    ox, ty, v, jumping = TREX_X + start, GROUND_Y, -10 - speed / 10, mode == "jump"
    while ox + width > 0:
        if jumping:
            ty += math.floor(v + 0.5)
            v += 0.6
            if ty < 30 and ty < 63 and v < -5:
                v = -5
            if ty > GROUND_Y:
                ty, jumping = GROUND_Y, False
        ox -= math.floor(speed)
        if collides(ox, y, width, height, boxes, ty, mode == "duck"):
            return False
    return True

@lru_cache(maxsize=None)
def best_move(kind, size, y, speed):
    """Returns ('run', 0), ('duck', 0) or ('jump', distance)."""
    far = 420
    for mode in ("run", "duck"):
        if survives(kind, size, y, speed, mode, far):
            return mode, 0
    safe = [d for d in range(0, 361) if survives(kind, size, y, speed, "jump", d)]
    if not safe:
        return "jump", int(speed * 12)
    runs, cur = [], [safe[0]]
    for d in safe[1:]:
        if d == cur[-1] + 1:
            cur.append(d)
        else:
            runs.append(cur); cur = [d]
    runs.append(cur)
    widest = max(runs, key=len)
    # The bot presses on the first frame at or inside the distance, so aim half a frame early.
    return "jump", min(316, int(widest[len(widest) // 2] + speed / 2))

def to_class(move):
    mode, d = move
    return 0 if mode == "run" else 1 if mode == "duck" else 2 + d // BIN

def from_class(c):
    return ("run", 0) if c == 0 else ("duck", 0) if c == 1 else ("jump", (c - 2) * BIN + BIN // 2)

NUM_CLASSES = 2 + 320 // BIN
