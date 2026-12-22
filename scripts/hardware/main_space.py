# SPDX-License-Identifier: MIT
"""Screen C1's existing seat envelopes for THN modules and a larger dual-rail option.

This is a floorplan test. Neither a candidate nor an empty search qualifies
actual component fit, cooling, copper on either face, creepage or routing.
"""
import argparse
import csv
import xml.etree.ElementTree as ET
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def table(name):
    with (ROOT/"mechanical"/name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def seats(face):
    main, = (b for b in table("tables/board-sizes.csv") if b["id"]=="MAIN")
    x0,d1,lo,hi = (D(main[k]) for k in ("X0","D1","Y0","Y1"))
    assert D(main["X1"])-x0 == 142 and d1-D(main["D0"]) == 92
    # Two rectangular recesses from the MAIN outline, local top-left datum.
    yield D(0), D("8.5"), D(0), D("5.6")
    yield D(33), D("40.5"), D(0), D("5.6")
    for item in table("tables/part-bounds.csv"):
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


def first_site(rects, width, height):
    """Continuous axis-aligned search. Edge contacts count as possible sites.

    Inflate each obstacle by the candidate dimensions in the negative X and Y
    directions. A free top-left corner can always slide to a left boundary
    and then a top boundary. Test those events instead of rounding to a grid.
    """
    rects = [(x0-width,x1,y0-height,y1) for x0,x1,y0,y1 in rects]
    for x in sorted({D(0)} | {r[1] for r in rects if 0<=r[1]<=142-width}):
        covered = sorted((a,b) for left,right,a,b in rects if left<x<right)
        y = D(0)
        for a,b in covered:
            if a>=y:
                break
            y = max(y,b)
        if y <= 92-height:
            return x+width/2,y+height/2
    return None


def courtyard_review(libraries, destination):
    """Compare actual PCB courtyards and unplaced schematic demand by sheet.

    Run under KiCad 10 Python. Only placed geometry is clipped to Edge.Cuts.
    Keep DNP sites in the space budget. Missing geometry gets no area credit.
    """
    import pcbnew as k

    def area(shape):
        return shape.Area() / k.FromMM(1)**2

    def courtyard(fp):
        fp.BuildCourtyardCaches()
        return [fp.GetCourtyard(layer) for layer in (k.F_CrtYd, k.B_CrtYd)]

    results = []
    for board in ("MAIN", "USB", "TOP", "BOT", "HP", "NET"):
        folder = ROOT / "hardware/studio" / board
        native = k.LoadBoard(str(folder / f"BETTY-{board}.kicad_pcb"))
        outline = k.SHAPE_POLY_SET()
        if not native.GetBoardPolygonOutlines(outline, False) or area(outline) <= 0:
            raise ValueError(f"{board} board outline")
        xml = ET.parse(folder / "netlist.xml")
        pages = {s.get("name"):int(s.get("number")) for s in xml.findall("./design/sheet")}
        parts = {c.get("ref"):c for c in xml.findall("./components/comp")}
        occupied = [k.SHAPE_POLY_SET(), k.SHAPE_POLY_SET()]
        placed, cache = {}, {}
        missing = []
        for fp in native.GetFootprints():
            ref = fp.GetReference()
            if ref in placed:
                raise ValueError(f"{board} duplicate {ref}")
            sides = courtyard(fp)
            if not any(s.OutlineCount() for s in sides):
                missing.append(ref)
            for union, side in zip(occupied, sides):
                if side.OutlineCount():
                    union.BooleanAdd(side)
            placed[ref] = fp
        for shape in occupied:
            shape.BooleanIntersection(outline)
        groups = defaultdict(list)
        for ref, comp in parts.items():
            sheet = comp.find("sheetpath").get("names")
            groups[pages[sheet], sheet].append(ref)
        total = 0
        for (page, sheet), refs in sorted(groups.items()):
            pending = [r for r in refs if r not in placed]
            dnp = [r for r in refs if parts[r].find("./property[@name='dnp']") is not None]
            demand = through = 0
            unknown = []
            for ref in pending:
                name = parts[ref].findtext("footprint")
                if not name:
                    unknown.append(ref)
                    continue
                if name not in cache:
                    lib, key = name.split(":", 1)
                    path = (folder if lib == "BETTY" else libraries) / (lib + ".pretty")
                    fp = k.FootprintLoad(str(path), key)
                    if not fp:
                        raise ValueError(f"Missing footprint {name}")
                    cache[name] = (sum(area(s) for s in courtyard(fp)),
                                   any(p.GetDrillSize().x for p in fp.Pads()))
                size, holes = cache[name]
                if size <= 0:
                    unknown.append(ref)
                demand += size
                through += int(holes)
            total += demand
            missing.extend(unknown)
            results.append((board, page, sheet, len(refs), len(refs)-len(pending),
                            len(pending), through, f"{demand:.2f}", " ".join(dnp),
                            " ".join(unknown), " ".join(pending)))
        front, back = map(area, occupied)
        print(f"{board} per face {area(outline):.2f}, placed F {front:.2f}, B {back:.2f}, "
              f"unplaced {total:.2f} mm2, no courtyard {missing}")
        if set(missing) != ({"U1"} if board == "USB" else set()):
            raise ValueError(f"Review {board} courtyard coverage")
    with destination.open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("board", "page", "sheet", "parts", "placed", "pending",
                         "pending_drilled", "pending_courtyard_mm2", "dnp",
                         "pending_unknown", "pending_references"))
        writer.writerows(results)


def converter_sites():
    pattern = (ROOT/"hardware/source/BETTY.pretty/THN15WI.kicad_mod").read_text(encoding="utf8")
    for size in (D("25.4"),D("26.9")):
        half = size/2
        assert f"(start -{half} -{half}) (end {half} {half})" in pattern
    # Compare the 2 x 1 inch option in both orientations, without assuming
    # the THN courtyard, pinout or heatsink requirements apply to it.
    for width,height in [(D(x),D(y)) for x,y in (("25.4","25.4"),("26.9","26.9"),
                                               ("50.8","25.4"),("25.4","50.8"))]:
        for face in ("F","B","both"):
            site = first_site(seats(face),width,height)
            status = "no site" if site is None else "candidate only at " + ", ".join(map(str,site))
            print(f"{face:4} {width} x {height} mm / {status}")
    print("Review all rear candidates against opposite pads, solder tails, leads and keepouts.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--courtyards", type=Path, metavar="CSV", help="Write the six-board placement inventory")
    parser.add_argument("--footprints", type=Path, help="KiCad 10 footprint library directory")
    args = parser.parse_args()
    if args.courtyards:
        if not args.footprints:
            parser.error("--courtyards requires --footprints")
        courtyard_review(args.footprints, args.courtyards)
    else:
        converter_sites()
