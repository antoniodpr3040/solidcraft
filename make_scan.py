"""A synthetic scan of a small bracket, written as an ASCII PLY (public-safe demo data).

The part floats 12…20 mm above the XY plane, as a part on a fixture would be scanned: its top face
is at z = 20 with 0.08 mm of noise, its side walls go down to z = 12. The outline has a chamfered
corner and a 12 mm hole. The outline's corners are sampled exactly (no noise), so the demo can
hover them by their coordinates.
"""

import math
import random
import sys

random.seed(14352)

TOP, BOTTOM = 20.0, 12.0
# Outline, counter-clockwise, mm: a 60 x 40 plate with a 10 mm chamfer at the top right.
OUTLINE = [(0, 0), (60, 0), (60, 30), (50, 40), (0, 40)]
HOLE = (40.0, 18.0, 6.0)  # centre x, y, radius
NOISE = 0.08


def inside(x, y):
    if not (0 <= x <= 60 and 0 <= y <= 40):
        return False
    if x + y > 90:  # the chamfer
        return False
    return math.hypot(x - HOLE[0], y - HOLE[1]) >= HOLE[2]


def jitter(v):
    return v + random.gauss(0, NOISE)


def main(out):
    pts = []
    # Top face.
    step = 0.6
    y = 0.0
    while y <= 40:
        x = 0.0
        while x <= 60:
            if inside(x, y):
                pts.append((jitter(x), jitter(y), jitter(TOP)))
            x += step
        y += step
    # Outer walls.
    for (x0, y0), (x1, y1) in zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1]):
        n = int(math.hypot(x1 - x0, y1 - y0) / step)
        for i in range(n):
            t = i / n
            for k in range(int((TOP - BOTTOM) / step) + 1):
                pts.append((jitter(x0 + (x1 - x0) * t), jitter(y0 + (y1 - y0) * t), jitter(BOTTOM + k * step)))
    # Hole wall.
    n = int(2 * math.pi * HOLE[2] / step)
    for i in range(n):
        a = 2 * math.pi * i / n
        for k in range(int((TOP - BOTTOM) / step) + 1):
            pts.append((jitter(HOLE[0] + HOLE[2] * math.cos(a)), jitter(HOLE[1] + HOLE[2] * math.sin(a)), jitter(BOTTOM + k * step)))
    # The outline's corners on the top face, exact.
    for x, y in OUTLINE:
        pts.append((float(x), float(y), TOP))
    with open(out, "w", newline="\n") as f:
        f.write("ply\nformat ascii 1.0\ncomment synthetic scan of a bracket, SolidCraft #14352 demo\n")
        f.write(f"element vertex {len(pts)}\nproperty float x\nproperty float y\nproperty float z\nend_header\n")
        for p in pts:
            f.write("%.4f %.4f %.4f\n" % p)
    print(f"{out}: {len(pts)} points")


if __name__ == "__main__":
    main(sys.argv[1])
