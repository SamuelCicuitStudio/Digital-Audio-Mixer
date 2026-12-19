# SPDX-License-Identifier: MIT
"""Mechanical layout C1. All public coordinates are X right, D back, Y up in mm."""

import base64
import csv
import itertools
import json
import math
import runpy
import struct
import sys
import zlib
from pathlib import Path

import cadquery as cq
import population as lib
from population import block, outline, post

HERE = Path(__file__).resolve().parent
u = runpy.run_path(str(HERE / "ucs-fit.py"))
data = u["data"]
vendor = "--vendor" in sys.argv
# Keep private supplier shapes out of the portable assembly.
folder = HERE / "vendor" if vendor else HERE
metal, ink, gold, white = "#99aaba", "#303c4c", "#df9a35", "#e3e3d4"
colors = {
    "MAIN": "#127c72",
    "TOP": "#188caa",
    "BOT": "#345bb5",
    "NET": "#729229",
    "USB": "#9454a8",
    "HP": "#bd5a37",
}
blanks = {
    "MAIN": (86, 228, 40, 132, 25.85, 27.45),
    "TOP": (7.5, 202.5, 6, 38, 42.85, 44.45),
    "BOT": (7.5, 202.5, 6, 38, 35.55, 37.15),
    "NET": (203.5, 231.5, 6.6, 37, 31.85, 33.45),
    "USB": (203.5, 231.5, 6, 28, 22, 23.60),
    "HP": (216.25, 217.85, 6, 36, 3.9, 20.1),
}
roles = {
    "MAIN": (
        "Engine + rear links",
        "Four 23.35 mm supports lift the board to the LINK pin plane. Seat the two rear flanges before tightening the posts. Fit the three underside leads first.",
    ),
    "TOP": (
        "Upper audio row",
        "Six upright combo jacks and Main L. Panel screws carry insertion loads. Fit the upper flex with the lid off. The rear strip is 8.75 mm deep.",
    ),
    "BOT": (
        "Lower audio row",
        "Six inverted combo jacks and Main R. Pre-fit the flex from below before closing the front subassembly. Maintain the opposing pin gap.",
    ),
    "NET": (
        "Computer port",
        "A dedicated shelf at the jack feet. The front flange fixes the board. The cable lifts over the central service space. Leave the latch accessible.",
    ),
    "USB": (
        "USB + level",
        "Receptacle above, side-mount level control below. Two studs on a removable side bracket carry plug and knob loads. The opening moves up 1.18 mm.",
    ),
    "HP": (
        "Headphones",
        "A vertical strip follows the jack tails. The panel ring carries the plug load. Connect the rear-facing plug before tightening the ring. Keep the adjacent bracket clear.",
    ),
}
geos, records, routes, anchors = [], [], [], []
mounts = [(91, 45), (224.5, 52), (91, 98), (223, 125)]
studs = [(206.5, 17.5), (228.5, 26.5)]
for item in data["frontFeatures"]:
    if item["name"] == "USB-C":
        item["y"] = round(80 - (blanks["USB"][5] + 1.58), 2)


def add(board, key, shape, shade, kind="part"):
    geos.append((board, key, shape, shade, kind))


def axis(board, key, part, pt, face, retention, datum="panel axis"):
    # The mating axis is on the panel inner surface, not the part centre.
    xyz = tuple(round(k, 3) for k in pt)
    if board in blanks:
        x, d, y = xyz
        x0, _, d0, _, y0, _ = blanks[board]
        a, b, c = (
            (d - d0, y - y0, x - x0) if board == "HP" else (x - x0, d - d0, y - y0)
        )
        local = [round(n, 3) for n in (a, b, c)]
    else:
        local = ["", "", ""]
    records.append(
        {
            "board": board,
            "key": key,
            "part": part,
            "datum": datum,
            "X": xyz[0],
            "D": xyz[1],
            "Y": xyz[2],
            "u": local[0],
            "v": local[1],
            "normal": local[2],
            "faces": face,
            "retention": retention,
        }
    )


def support(owner, key, p, dia, feature):
    anchors.append([owner, key, *p, dia, feature])


def cylinder(x, d, y0, y1, diam):
    return cq.Solid.makeCylinder(diam / 2, y1 - y0, (x, y0, -d), (0, 1, 0))


def xyz(p):
    x, d, y = p
    return cq.Vector(x, y, -d)


def make_case():
    # Both panels and all connector locations use the same face transforms as S020.
    for name, s in u["covers"]():
        if name == "lower":
            s = s.cut(
                *[
                    cq.Solid.makeCylinder(1.6, 4, (235, 15, -d), (1, 0, 0))
                    for d in (11, 25)
                ]
            )
        vents = [
            a for a in lib.vent_tools() if (a.Center().y > 40) == (name == "upper")
        ]
        add(
            "CASE",
            name,
            s.cut(*vents),
            "#58687a",
            "cover" if name == "upper" else "shell",
        )
    face = u["panel"](-4.75).cut(
        *[post(r, -6, 0, x, y) for x, y, r in u["panel_pattern"]()]
    )
    front, rear = lib.cut_panels(data, face, u["panel"](-136.75), -4.75, -136.75)
    add("CASE", "front", front, ink, "panel")
    add("CASE", "rear", rear, ink, "panel")
    for key, s, c in lib.handrails(238, 80, data["grips"]):
        add("CASE", key, s, c, "shell")
    for key, s, c in lib.cooling(False):
        add("BAY", key, s, c, "bay")
    add("BAY", "supply", lib.power_module(), "#c8783b", "bay")
    add("BAY", "tray", outline((23, 81, 40, 131, 8, 9.6)), "#965827", "bay")
    add("BAY", "entry space", outline(lib.ENTRY), "#835236", "reserve")
    add(
        "MAIN",
        "service space",
        outline((182, 218, 54, 80, 27.45, 39.45)),
        "#768696",
        "reserve",
    )


def panels():
    shapes = {}
    for a in data["analog"]:
        name = a["name"]
        male = name.startswith("MAIN")
        if male not in shapes:
            shapes[male] = (
                [("body", u["vendor_model"]("NC3MAH" if male else "NCJ6FA-H"), ink)]
                if vendor
                else list(u["proxy"](male))
            )
        b = "TOP" if a["rotation"] == 0 else "BOT"
        key = name.replace("I/O ", "F").replace(" ", "-")
        x, y = a["x"], 80 - a["y"]
        axis(
            b,
            key,
            "NC3MAH" if male else "NCJ6FA-H",
            (x, 4.75, y),
            "-D",
            f"{a['rotation']} deg. Two diagonal panel screws. Tails toward the other row.",
        )
        offset = data["analogFit"]["pitch"] / 2
        for i in (-1, 1):
            support(
                b,
                key,
                (x + i * offset, 4.75, y - i * offset),
                data["analogFit"]["fixing"],
                "panel",
            )
        for _, s, c in shapes[male]:
            add(
                b, key, s.moved(cq.Location((x, y, -4.75), (0, 0, 1), a["rotation"])), c
            )
    mapping = {
        "LINK A": ("MAIN", "NE8FDH-M-Gb"),
        "LINK B": ("MAIN", "NE8FDH-M-Gb"),
        "NETWORK": ("NET", "NE8FBH-M-Gb"),
        "MAIN PHONES": ("HP", "NRJ6HF"),
        "PHONES LEVEL": ("USB", "PTV09A-7020F-B103"),
        "USB-C": ("USB", "12401610E4#2A"),
        "WI-FI": ("CASE", "SMA bulkhead"),
        "AC IN": ("BAY", "KEB2 4302.2002 envelope"),
    }
    for a in data["frontFeatures"] + data["rearFeatures"]:
        n = a["name"]
        b, part = mapping[n]
        back = a["face"] == "rear"
        x, y, d = (
            (238 - a["x"] if back else a["x"]),
            80 - a["y"],
            (135.25 if back else 4.75),
        )
        loc = cq.Location((x, y, -d), (0, 1, 0), 180 if back else 0)
        key = {"MAIN PHONES": "PHONES", "PHONES LEVEL": "LEVEL", "WI-FI": "RF"}.get(
            n, n.replace(" ", "-")
        )
        if key == "LEVEL":
            # Bourns PTV09A-7, sleeve type, inverted. The bracket retains the board.
            bodies = [
                ("body", block(10, 12, 6.8, 0, 0.5, -9.05, 0.5), ink),
                ("shaft", post(6, -2.25, 10.95), metal),
                ("sleeve", post(6.8, -2.25, 2.25), metal),
                ("cap", post(11.5, 4.5, 14).cut(post(6.25, 4, 12.5)), ink),
                ("mark", block(1, 3, 0.1, 0, 3.4, 14), white),
            ]
            note = "Sleeve through panel. Clips to underside. Stud bracket carries torque. Confirm shaft and order code."
        elif key == "USB-C":
            shell = block(9.2, 3.4, 10.50, 0, 0.12, -8.85, 1.45)
            bodies = [
                ("shell", shell.cut(block(8.6, 2.8, 8, 0, 0.12, -6, 1.30)), metal),
                ("tongue", block(6, 0.7, 6.5, 0, 0.12, -6.5), ink),
            ]
            note = "Upper face. Shell anchors and two-stud bracket. Check plug collar at the raised opening."
        elif key == "RF":
            bodies = [
                ("bulkhead", post(6.3, -9, 10).cut(post(4.5, 5, 11)), gold),
                ("nut", lib.nut(8, 1.5, 2.2, 6.45), gold),
                ("stop", post(8.5, -2, 0), gold),
            ]
            note = (
                "Panel nut and anti-rotation feature to confirm. Direct coax. No board."
            )
        else:
            bodies = lib.population(n, vendor)
            note = "Trial snap-in envelope. Keep the entire rear service volume free."
            if key == "PHONES":
                note = "NRJ-NUT-MK ring. Rotate 90 deg so the pins point right."
            elif b in ("NET", "MAIN"):
                dx, dy = (9.9, 9.9) if b == "NET" else (9.5, 12)
                for sign in (-1, 1):
                    support(
                        b,
                        key,
                        (x + (-1 if back else 1) * sign * dx, d, y - sign * dy),
                        3.2,
                        "panel",
                    )
                note = "Two diagonal flange screws. Latch up. Confirm panel seating."
        axis(b, key, part, (x, d, y), "+D" if back else "-D", note)
        for _, s, c in bodies:
            add(b, key, s.moved(loc), c, "bay" if b == "BAY" else "part")


def boards():
    for name, ext in blanks.items():
        s = outline(ext)
        # Grouped terminal reliefs only. Do not export as manufacturing drill data.
        tools = []
        if name in ("TOP", "BOT", "NET", "MAIN"):
            window = {"MAIN": "LINK", "NET": "NETWORK"}.get(name, "Audio")
            tools.extend(outline((*r, 0, 80)) for r in lib.RELIEFS[window])
        if name == "HP":
            for y in (6.55, 17.98):
                for d, r in ((9, 0.8), (12.2, 1.02), (15.4, 0.8), (21.7, 0.8)):
                    tools.append(cq.Solid.makeCylinder(r, 4, (215, y, -d), (1, 0, 0)))
        if name == "MAIN":
            # Keep the lower flange screws out of board material. The rear
            # windows already include these two 7 x 5.6 mm edge rebates.
            for x in (90.5, 122.5):
                assert (x - 3.5, x + 3.5, 126.4, 132.2) in lib.RELIEFS["LINK"]
            for j, (x, d) in enumerate(mounts, 1):
                tools.append(cylinder(x, d, 25, 29, 3.3))
                support(name, "P" + str(j), (x, d, 25.85), 3.3, "floor post")
                add(
                    name,
                    "P" + str(j),
                    cylinder(x, d, 2.5, 25.85, 6).cut(cylinder(x, d, 2, 26, 3.3)),
                    gold,
                    "mount",
                )
                add(
                    name, "P" + str(j), cylinder(x, d, 27.45, 29.2, 5.5), metal, "mount"
                )
        if name == "USB":
            for i, (x, d) in enumerate(studs, 1):
                tools.append(cylinder(x, d, 21, 24, 2.3))
                support(name, "S" + str(i), (x, d, 22), 2.3, "bracket stud")
                add(
                    name,
                    "S" + str(i),
                    cylinder(x, d, 22, 25.6, 2).fuse(cylinder(x, d, 23.60, 25.2, 4.6)),
                    gold,
                    "mount",
                )
            plate = outline((234.5, 235.5, 8, 29, 11, 22))
            for d in (11, 25):
                support(name, "bracket", (235.5, d, 15), 3.2, "right wall")
                plate = plate.cut(
                    cq.Solid.makeCylinder(1.6, 3, (234, 15, -d), (1, 0, 0))
                )
            for x, d in studs:
                plate = plate.fuse(outline((x - 2.5, 234.5, d - 2, d + 2, 21, 22)))
            add(name, "saddle", plate, "#ba914c", "mount")
        if tools:
            s = s.cut(*tools)
        assert s.isValid() and len(s.Solids()) == 1
        add(name, name, s, colors[name], "board")


def connector(b, key, part, box, side, desc):
    x0, x1, d0, d1, y0, y1 = box
    x, d, y = (x0 + x1) / 2, (d0 + d1) / 2, (y0 + y1) / 2
    if side.endswith("D"):
        d = d1 if side == "+D" else d0
        lip = (x0 + 0.4, x1 - 0.4, d - 0.25, d + 0.25, y0 + 0.35, y1 - 0.35)
    else:
        y = y1 if side == "+Y" else y0
        lip = (x0 + 0.4, x1 - 0.4, d0 + 0.35, d1 - 0.35, y - 0.25, y + 0.25)
    add(b, key, outline(box), white)
    add(b, key, outline(lip), ink)
    axis(b, key, part, (x, d, y), side, desc, "exit midpoint")
    return (x, d, y)


def route(key, ends, points, diam, shade, width=None):
    # Sampled guide paths show occupied space. Lengths exclude insertions and service slack.
    if width:
        x = points[0][0]
        assert all(p[0] == x for p in points)
        row = [(p[1], p[2] - diam / 2) for p in points] + [
            (p[1], p[2] + diam / 2) for p in points[::-1]
        ]
        wire = cq.Wire.makePolygon([(x - width / 2, y, -d) for d, y in row], close=True)
        solid = cq.Solid.extrudeLinear(wire, [], (width, 0, 0))
    else:
        bits = []
        for p, q in itertools.pairwise(points):
            v = xyz(q) - xyz(p)
            bits.append(
                cq.Solid.makeCylinder(diam / 2, v.Length, xyz(p), v.normalized())
            )
        bits.extend(
            cq.Solid.makeSphere(diam / 2, xyz(p), angleDegrees1=-90)
            for p in points[1:-1]
        )
        solid = cq.Compound.makeCompound(bits)
    assert solid.isValid(), key
    add("LOOM", key, solid, shade, "lead")
    routes.append(
        {
            "key": key,
            "ends": ends,
            "color": shade,
            "section": f"{width} x {diam}" if width else f"dia {diam}",
            "length": round(
                sum(math.dist(p, q) for p, q in itertools.pairwise(points)), 1
            ),
            "points": [[round(v, 3) for v in p] for p in points],
        }
    )


def wiring():
    for key, b, x, y, z, tint in (
        ("W01", "TOP", 119, 44.45, 46.45, "#eaa033"),
        ("W02", "BOT", 157, 33.55, 35.55, "#d66426"),
    ):
        flex = "FH12-40S-0.5SH(55)"
        note = "Flip lock. Pre-fit the row end. Check actuator travel and tail side."
        p = connector(
            b, key, flex, (x - 12.05, x + 12.05, 31.25, 37.75, y, z), "+D", note
        )
        q = connector(
            "MAIN",
            key,
            flex,
            (x - 12.05, x + 12.05, 66, 72.50, 27.45, 29.45),
            "-D",
            note,
        )
        steps = [
            (
                x,
                40 + 23 * i / 16,
                p[2] + (q[2] - p[2]) * (1 - math.cos(math.pi * i / 16)) / 2,
            )
            for i in range(17)
        ]
        route(key, [b, "MAIN"], [p, *steps, q], 0.3, tint, 20.5)
    p = connector(
        "HP",
        "W03",
        "JST S3B-PH-K-S",
        (217.85, 222.85, 28, 36, 7.5, 16.5),
        "+D",
        "Right face. Rear entry with front ring loose.",
    )
    q = connector(
        "MAIN",
        "W03",
        "JST B3B-PH-K-S",
        (187.5, 196.5, 59, 64, 17.85, 25.85),
        "-Y",
        "Pre-mate underneath before lowering MAIN.",
    )
    route(
        "W03",
        ["HP", "MAIN"],
        [
            p,
            (220.35, 40, 12),
            (217, 45, 11),
            (202, 51, 10),
            (195, 54, 10),
            (192, 58, 12),
            q,
        ],
        3.2,
        "#ce5b39",
    )
    p = connector(
        "USB",
        "W04",
        "JST B3B-ZR",
        (223, 230, 20, 24, 16.1, 22),
        "-Y",
        "Underside. Dress against the right wall.",
    )
    q = connector(
        "MAIN",
        "W04",
        "JST B3B-ZR",
        (214, 221, 75, 79, 19.95, 25.85),
        "-Y",
        "Bottom entry. Pre-mate before MAIN install.",
    )
    route(
        "W04",
        ["USB", "MAIN"],
        [
            p,
            (226.5, 22, 13),
            (228, 24, 10),
            (230, 29, 9),
            (230, 58, 9),
            (220, 70, 10),
            (217.5, 74, 13),
            q,
        ],
        2.4,
        "#a569bf",
    )
    p = connector(
        "NET",
        "W05",
        "JST B9B-ZR",
        (209.5, 225.5, 30.5, 34.5, 33.45, 39.35),
        "+Y",
        "Lift vertically before sliding out the front assembly.",
    )
    q = connector(
        "MAIN",
        "W05",
        "JST B9B-ZR",
        (202, 218, 90, 94, 27.45, 33.35),
        "+Y",
        "Upper face. Rise over the service volume.",
    )
    route(
        "W05",
        ["NET", "MAIN"],
        [
            p,
            (217.5, 32.5, 44),
            (217, 35, 49),
            (216, 41, 52),
            (211, 76, 52),
            (210, 85, 49),
            (210, 91, 43),
            q,
        ],
        5,
        "#82a926",
    )
    p = connector(
        "USB",
        "W08",
        "JST S10B-ZR-SM4A-TF",
        (203.75, 223.25, 20.5, 28, 23.6, 28.6),
        "+D",
        "Side entry. Guide the tail below MAIN.",
    )
    q = connector(
        "MAIN",
        "W08",
        "JST B10B-ZR",
        (204.75, 222.25, 56, 60, 19.95, 25.85),
        "-Y",
        "Bottom entry with floor access before mounting.",
    )
    route(
        "W08",
        ["USB", "MAIN"],
        [
            p,
            (213.5, 30, 26.1),
            (213.5, 34, 24.6),
            (213.5, 39, 22.8),
            (213.5, 45, 19),
            (213.5, 50, 15),
            (213.5, 54, 14),
            (213.5, 57, 16),
            q,
        ],
        2.6,
        "#d561a5",
        14.5,
    )
    q = connector(
        "MAIN",
        "W09",
        "JST B2P-VH",
        (92.5, 103.5, 69, 78, 27.45, 41),
        "+Y",
        "Reserved plug space only. Supply end undefined.",
    )
    axis(
        "BAY",
        "W09",
        "DC cable boundary",
        (81, 73.5, 32),
        "+X",
        "Space claim only. No supply board or terminal defined.",
        "bay boundary",
    )
    route(
        "W09",
        ["BAY", "MAIN"],
        [
            (81, 73.5, 32),
            (85, 73.5, 40),
            (89, 73.5, 46),
            (95, 73.5, 47),
            (98, 73.5, 45),
            q,
        ],
        4,
        "#ba7745",
    )
    q = connector(
        "MAIN",
        "W10",
        "Module coax seat",
        (185, 189, 93, 97, 27.45, 32),
        "+Y",
        "Top access for coax. Anchor the lead away from the socket.",
    )
    route(
        "W10",
        ["CASE", "MAIN"],
        [
            (210.5, 13.75, 69.5),
            (210.5, 24, 69.5),
            (205, 39, 67),
            (189, 68, 60),
            (187, 86, 52),
            (187, 94, 44),
            q,
        ],
        1.8,
        "#e3aa30",
    )


def bounds(s):
    b = s.BoundingBox()
    return [b.xmin, b.xmax, -b.zmax, -b.zmin, b.ymin, b.ymax]


def audit():
    boxes = [bounds(z[2]) for z in geos]
    hits = []
    n = tests = 0
    for i, (owner, name, s, c, k) in enumerate(geos):
        a = boxes[i]
        for j in range(i):
            o, m, t, _, g = geos[j]
            # Compound details of one part, inherited enclosure joints and
            # endpoint plug insertion are intentional contacts.
            if (name == m and (o == owner or "LOOM" in (o, owner))) or (
                owner == o and o in ("CASE", "BAY")
            ):
                continue
            if {k, g} == {"panel", "part"} or {k, g} == {"panel", "bay"}:
                continue  # Record panel seating separately. S020 analog contacts persist.
            n += 1
            b = boxes[j]
            if any(min(a[r + 1], b[r + 1]) - max(a[r], b[r]) < 1e-5 for r in (0, 2, 4)):
                continue
            if "shell" in (g, k) or "cover" in (g, k):
                other = b if k in ("shell", "cover") else a
                # Empty core through the full depth, including corner radii.
                shell_name = name if k in ("shell", "cover") else m
                if (
                    shell_name in ("upper", "lower")
                    and other[0] >= 7
                    and other[1] <= 231
                    and other[4] >= 7
                    and other[5] <= 73
                ):
                    continue
            tests += 1
            overlap = s.intersect(t).Volume()
            if overlap > 0.00001:
                hits.append((owner, name, o, m, round(overlap, 5)))
    print(n, "pairs", tests, "solid checks", hits, flush=True)
    assert not hits
    for b in blanks:
        assert any(r["board"] == b for r in records)
    for r in routes:
        assert len([a for a in records if a["key"] == r["key"]]) == (
            1 if r["key"] == "W10" else 2
        )
    return {"pairs": n, "solid_checks": tests, "clashes": len(hits)}


def table(name, header, rows):
    with (folder / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def distances():
    def item(label):
        group, key = label.split("/")
        shapes = [s for b, k, s, c, kind in geos if b == group and k == key]
        assert shapes, label
        return cq.Compound.makeCompound(shapes)

    # True 3D gaps in this revision. Distinguish cable passages from panel fits.
    rows = []
    for a, b in [
        ("TOP/MAIN-L", "BOT/MAIN-R"),
        ("TOP/F01", "BOT/F07"),
        ("TOP/W01", "TOP/F04"),
        ("BOT/W02", "BOT/F12"),
        ("TOP/TOP", "BOT/BOT"),
        ("MAIN/MAIN", "BOT/BOT"),
        ("USB/USB-C", "NET/NETWORK"),
        ("USB/W08", "NET/NETWORK"),
        ("USB/saddle", "HP/PHONES"),
        ("USB/saddle", "HP/HP"),
        ("USB/W04", "USB/saddle"),
        ("HP/W03", "USB/saddle"),
        ("LOOM/W08", "MAIN/MAIN"),
        ("LOOM/W08", "MAIN/P2"),
        ("LOOM/W08", "HP/HP"),
        ("LOOM/W04", "MAIN/P2"),
        ("LOOM/W05", "MAIN/service space"),
        ("LOOM/W10", "NET/NETWORK"),
        ("MAIN/LINK-A", "MAIN/LINK-B"),
        ("MAIN/W08", "MAIN/P2"),
        ("MAIN/MAIN", "BAY/tray"),
        ("BAY/supply", "BAY/entry space"),
    ]:
        gap = round(item(a).distance(item(b)), 3)
        rows.append([a, b, gap])
        if gap <= 0:
            print("Check contact", a, b, flush=True)
    table("board-gaps", ["object_a", "object_b", "nominal_mm"], rows)
    print("Tightest gaps", sorted(rows, key=lambda r: r[-1])[:6], flush=True)
    assert min(r[-1] for r in rows) > 0


def seating():
    # Panel contact is separate from interior collision tests. Sample each
    # repeated position once in its own orientation with the corresponding cuts.
    rows = []
    for key in (
        "F01",
        "MAIN-L",
        "F07",
        "MAIN-R",
        "NETWORK",
        "PHONES",
        "USB-C",
        "LEVEL",
        "LINK-A",
        "RF",
    ):
        r = next(a for a in records if a["key"] == key)
        back = r["faces"] == "+D"
        d = r["D"]
        face = "rear" if back else "front"
        plate = next(s for b, k, s, c, t in geos if k == face and t == "panel")
        hits = []
        for b, k, s, c, t in geos:
            if k == key and t == "part":
                hits.extend(plate.intersect(s).Solids())
        total = sum(x.Volume() for x in hits)
        depth = max(
            [0] + [(bounds(x)[3] - d if back else d - bounds(x)[2]) for x in hits]
        )
        rows.append([key, face, round(total, 5), round(depth, 3)])
    table("board-seats", ["example", "face", "intersection_mm3", "depth_mm"], rows)
    print("Panel contacts", [r for r in rows if r[2] > 0], flush=True)


def export(check):
    model = cq.Assembly(name="BETTY_C1")
    binary = bytearray()
    meshes = []
    for i, (b, key, s, c, kind) in enumerate(geos):
        model.add(s, name=f"{b}_{key.replace(' ', '_')}_{i}", color=cq.Color(c))
        if vendor:
            continue
        vertices, triangles = s.tessellate(0.08, 0.32)
        meshes.append([b, key, c, kind, len(vertices), len(triangles)])
        for p in vertices:
            binary.extend(struct.pack("<3h", *(round(v * 100) for v in p.toTuple())))
        for tri in triangles:
            binary.extend(struct.pack("<3H", *tri))
    model.export(str(folder / "board-fit.step"))
    if vendor:
        return
    table("board-connectors", list(records[0]), [r.values() for r in records])
    table(
        "board-mounts",
        ["owner", "key", "X", "D", "Y", "diameter_mm", "feature"],
        anchors,
    )
    table(
        "board-cables",
        ["id", "from", "to", "section_mm", "sampled_mm", "X_D_Y_mm"],
        [
            [
                r["key"],
                *r["ends"],
                r["section"],
                r["length"],
                " | ".join(" ".join(map(str, p)) for p in r["points"]),
            ]
            for r in routes
        ],
    )
    meta = {}
    for b, (x, X, d, D, y, Y) in blanks.items():
        dims = [round(X - x, 3), round(D - d, 3), round(Y - y, 3)]
        if b == "HP":
            dims = dims[1:] + dims[:1]
        meta[b] = {
            "bounds": blanks[b],
            "size": dims,
            "color": colors[b],
            "title": roles[b][0],
            "note": roles[b][1],
            "axes": "D Y X" if b == "HP" else "X D Y",
        }
    table(
        "board-sizes",
        [
            "id",
            "u_v_normal",
            "u_mm",
            "v_mm",
            "thickness_mm",
            "X0",
            "X1",
            "D0",
            "D1",
            "Y0",
            "Y1",
            "blank_mm2",
        ],
        [
            [b, v["axes"], *v["size"], *blanks[b], round(math.prod(v["size"][:2]), 2)]
            for b, v in meta.items()
        ],
    )
    payload = {
        "boards": meta,
        "ports": records,
        "mounts": anchors,
        "cables": routes,
        "checks": check,
        "meshes": meshes,
    }
    out = (HERE / "board-view.in").read_text(encoding="utf8")
    out = out.replace("@DATA@", json.dumps(payload, separators=(",", ":"))).replace(
        "@MESH@", base64.b64encode(zlib.compress(binary, 9)).decode()
    )
    (folder / "board-fit.html").write_text(out, encoding="utf8")
    print(
        len(geos),
        "objects",
        len(records),
        "datums",
        len(anchors),
        "mounts",
        len(out),
        "viewer bytes",
    )


if __name__ == "__main__":
    make_case()
    panels()
    boards()
    wiring()
    checks = audit()
    seating()
    distances()
    if "--check" not in sys.argv:
        export(checks)
