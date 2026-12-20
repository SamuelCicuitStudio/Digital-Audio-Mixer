# SPDX-License-Identifier: MIT
"""Screen C1's existing seat envelopes for the two through-hole THN modules.

This is a floorplan test. Neither a candidate nor an empty search qualifies
actual component fit, cooling, copper on either face, creepage or routing.
"""
import csv
from decimal import Decimal as D
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def table(name):
    with (ROOT/"mechanical"/name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def seats(face):
    main, = (b for b in table("board-sizes.csv") if b["id"]=="MAIN")
    x0,d1,lo,hi = (D(main[k]) for k in ("X0","D1","Y0","Y1"))
    assert D(main["X1"])-x0 == 142 and d1-D(main["D0"]) == 92
    # Two rectangular recesses from the MAIN outline, local top-left datum.
    yield D(0), D("8.5"), D(0), D("5.6")
    yield D(33), D("40.5"), D(0), D("5.6")
    for item in table("part-bounds.csv"):
        if not item["name"].startswith("MAIN_"):
            continue
        if item["group"] not in ("part","mount","reserve","package"):
            continue
        if face=="F" and D(item["y_max"])<=hi:
            continue
        if face=="B" and D(item["y_min"])>=lo:
            continue
        yield (D(item["x_min"])-x0,D(item["x_max"])-x0,
               d1-D(item["d_max"]),d1-D(item["d_min"]))


def first_site(rects, side):
    """Continuous axis-aligned search. Edge contacts count as possible sites.

    Inflate each obstacle by the square size in the negative X and Y
    directions. A free top-left corner can always slide to a left boundary
    and then a top boundary. Test those events instead of rounding to a grid.
    """
    rects = [(x0-side,x1,y0-side,y1) for x0,x1,y0,y1 in rects]
    for x in sorted({D(0)} | {r[1] for r in rects if 0<=r[1]<=142-side}):
        covered = sorted((a,b) for left,right,a,b in rects if left<x<right)
        y = D(0)
        for a,b in covered:
            if a>=y:
                break
            y = max(y,b)
        if y <= 92-side:
            return x+side/2,y+side/2
    return None


if __name__ == "__main__":
    pattern = (ROOT/"hardware/source/BETTY.pretty/THN15WI.kicad_mod").read_text(encoding="utf8")
    for size in (D("25.4"),D("26.9")):
        half = size/2
        assert f"(start -{half} -{half}) (end {half} {half})" in pattern
        for face in ("F","B","both"):
            site = first_site(seats(face),size)
            status = "no site" if site is None else "candidate only at " + ", ".join(map(str,site))
            print(f"{face:4} {size} mm / {status}")
    print("Review all rear candidates against opposite pads, solder tails, leads and keepouts.")
