# SPDX-License-Identifier: MIT
"""Mechanical layout C1. All public coordinates are X right, D back, Y up in mm."""

import base64
import csv
import itertools
import json
import math
import runpy
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import cadquery as cq
import lid
import population as lib
from access import study
from population import block, outline, post

HERE = (Path(__file__).resolve().parents[2] / "mechanical")
u = runpy.run_path(str(Path(__file__).with_name("ucs-fit.py")))
data = u["data"]
vendor = "--vendor" in sys.argv
# Keep private supplier shapes out of the portable assembly.
folder = HERE / "vendor" if vendor else HERE
metal, ink, gold, white = "#99aaba", "#303c4c", "#df9a35", "#e3e3d4"
colors = {
    "MAIN": "#127c72",
    "CORE": "#3157a0",
    "TOP": "#188caa",
    "BOT": "#345bb5",
    "NET": "#729229",
    "USB": "#9454a8",
    "HP": "#bd5a37",
}
blanks = data["blanks"]
roles = {
    "MAIN": (
        "Carrier, analogue audio, power and links",
        "Four 23.35 mm supports lift the board to the LINK pin plane. Seat the two rear flanges before tightening the posts. Fit the three underside leads first.",
    ),
    "CORE": (
        "STM32 and FPGA controller",
        "72 × 54 mm. Two 300-contact arrays on an 8 mm stack. Remove power before unfastening four supports. Lift straight. Proposed package locations, pending fanout and supplier checks.",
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
        "Two USB-C ports",
        "Left COMPUTER for USB 3.0 audio and PD input. Right HOST for AC-powered accessories. The side bracket supports both ports. Centres are 21.5 mm apart and 46.82 mm below the top rim.",
    ),
    "HP": (
        "Headphones and level",
        "The jack and level control share one horizontal board. Align the jack ring and shaft before tightening the support behind the control.",
    ),
}
geos, records, routes, anchors = [], [], [], []
packages = {}
mounts, studs = data["mainPosts"], data["usbStuds"]


def add(board, key, shape, shade, kind="part"):
    geos.append((board, key, shape, shade, kind))


def axis(board, key, part, pt, face, retention, datum="panel axis"):
    # The mating axis is on the panel inner surface, not the part centre.
    xyz = tuple(round(k, 3) for k in pt)
    if board in blanks:
        x, d, y = xyz
        x0, _, d0, _, y0, _ = blanks[board]
        a, b, c = x - x0, d - d0, y - y0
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
    # Both finishes and all board views use this one assembly.
    body = data["body"]
    w,h,d = (body[k] for k in ("width","height","depth"))
    for x in (16,w-16):
        for z in (-16,-d+16):
            foot = cq.Solid.makeCone(5.4, 5.1, body["foot"], (x,0,z), (0,-1,0))
            add("CASE","foot",foot,ink,"foot")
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
        s = s.cut(*vents)
        if name == "upper":
            s = lid.press(s, body, data["lidMark"])
        add(
            "CASE",
            name,
            s,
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
        add("CASE", key, s, c, "handle")
    for key, s, c in lib.cooling(False):
        add("BAY", key, s, c, "fan")
    for solid, shade in lib.power_module(vendor):
        add("BAY", "supply", solid, shade, "bay")
    add("BAY", "tray", lib.supply_cradle(), "#737f8b", "bay")
    for x,d in lib.PSU_FEET:
        support("BAY", "RPS-65", (x,d,lib.SUPPLY[4]), 3.2, "Module hole centre, carrier study")
    for name,plug in (("CN1",lib.CN1),("W09",lib.CN2)):
        add("BAY",name,outline((*plug[:4],lib.PSU_TOP+12,plug[-1])),white,"bay")
    # Leave the inlet cavity empty in the exterior view. Show just the
    # remaining service volume behind the contacts as an opaque reserve.
    x0,x1,d0,d1,y0,y1 = lib.ENTRY
    add("BAY", "entry space", outline((x0,x1,d0,d1-28.3,y0,y1)), "#835236", "reserve")
    add(
        "MAIN",
        "service space",
        outline(data["serviceSpace"]),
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
        "WIFI SETUP": ("MAIN", "EVQP7A01P"),
        "LINK A": ("MAIN", "NE8FDH-M-Gb"),
        "LINK B": ("MAIN", "NE8FDH-M-Gb"),
        "NETWORK": ("NET", "NE8FBH-M-Gb"),
        "MAIN PHONES": ("HP", "NRJ6HF"),
        "PHONES LEVEL": ("HP", "PTV09A-7020F-B103"),
        "USB-C": ("USB", "12401610E4#2A"),
        "COMPUTER": ("USB", "105450-0101"),
        "WI-FI": ("CASE", "SMA bulkhead"),
        "STATUS": ("CASE", "5 mm addressable RGB LED study"),
        "IEC IN": ("BAY", data["iecEntry"]["part"]),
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
        if key == "WIFI-SETUP":
            # Local z points outward from the rear panel inner face. The installed
            # KiCad switch is turned 180 degrees on F.Cu. Use its actual STEP.
            studio=HERE.parent/"hardware/studio"
            with (studio/"MAIN/locations.csv").open(encoding="utf8") as f:
                sw, = [r for r in csv.DictReader(f) if r["reference"]=="SW1"]
            assert sw["part"]==part and sw["face"]=="F" and float(sw["angle_deg"])==180
            x0,_,_,d1,_,y1=blanks["MAIN"]
            depth=d1-float(sw["y_mm"])-d
            assert abs(x0+float(sw["x_mm"])-x)<1e-6 and abs(y1+.65-y)<1e-6
            case=cq.importers.importStep(str(studio/"3dmodels/SW_SPST_EVQP7A.step")).val()
            case=case.rotate((0,0,0),(1,0,0),-90).translate((0,y1-y,depth))
            assert abs(case.BoundingBox().zmax+3.05)<.001
            # Insulating captive plunger study. 0.10 free travel then 0.20 switch travel.
            plunger=post(1.0,-2.95,-2.15).fuse(post(2.2,-2.15,.85),post(4,-.55,0))
            bodies=[("SW1",case,ink),("setup",plunger,white)]
            note="SW1 on MAIN. Recessed insulating plunger. Release after 5 s for hotspot or 15 s for network defaults. Check travel and ESD."
        elif key == "LEVEL":
            # Bourns PTV09A-7, sleeve type, pins down on HP.
            bodies = [
                ("body", block(10, 12, 6.8, 0, -0.5, -9.05, 0.5), ink),
                ("shaft", post(6, -2.25, 10.95), metal),
                ("sleeve", post(6.8, -2.25, 2.25), metal),
                ("cap", post(12.0, 4.5, 14).cut(post(6.25, 4, 12.5)), ink),
                ("mark", block(0.9, 2.4, 0.1, 0, 4.15, 14), white),
            ]
            note = "RV1 on HP. Sleeve through panel. Support behind the pot takes torque. Check shaft and knob fit."
        elif key in ("USB-C","COMPUTER"):
            shell = block(9.2, 3.4, 10.50, 0, 0.12, -10.62, 1.45)
            bodies = [
                ("shell", shell.cut(block(8.6, 2.8, 8, 0, 0.12, -6, 1.30)), metal),
                ("tongue", block(6, 0.7, 6.5, 0, 0.12, -6.5), ink),
            ]
            note = ("Right HOST. STM32 USB accessories and AC-budgeted charging. Verify shell anchors." if key=="USB-C" else "Left COMPUTER. USB 3.0 audio and PD input. Verify both cable orientations and plug clearance.")
        elif key == "STATUS":
            # Captive diffused lens, insulating rear retainer and sleeved flying leads.
            # This is an envelope study. No carrier PCB or production LED is implied.
            bodies = [
                ("lens", post(5, -6, 2.25), "#44e1db"),
                ("retainer", post(7, -6, 0).cut(post(5, -7, 1)), ink),
                ("sleeve", post(5.8, -12, -6), "#435261"),
            ]
            note = "STATUS. W14 to MAIN. Insulated captive 5 mm pixel, no PCB. Confirm retention, wire strain and aperture."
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
            note = "One C14 with local I/O rocker. Keep unpowered pending protection and wiring review."
            if key == "PHONES":
                note = "NRJ-NUT-MK ring. Terminals down. Shares HP with the level control."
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
        if name in ("MAIN","CORE"):
            for i,(x,d) in enumerate(data["corePosts"],1):
                tools.append(cylinder(x,d,25,38,2.7))
                support(name,"M"+str(i),(x,d,ext[4]),2.7,"M2.5 mezzanine")
                if name=="CORE":
                    add("MAIN","M"+str(i),cylinder(x,d,27.45,35.45,4.8).cut(cylinder(x,d,27,36,2.7)),gold,"mount")
                    add("CORE","M"+str(i),cylinder(x,d,37.05,38.75,4.5),metal,"mount")
        if name == "HP":
            for x in (197.8, 209.23):
                for d, r in ((9, 0.8), (12.2, 1.02), (15.4, 0.8), (21.7, 0.8)):
                    tools.append(cylinder(x,d,4,8,2*r))
            for x,d in data["hpPosts"]:
                tools.append(cylinder(x,d,4,8,2.3))
                support(name,"H1",(x,d,ext[4]),2.3,"floor support under RV1")
                add(name,"H1",cylinder(x,d,2.5,4.9,4.6).cut(cylinder(x,d,2,5,2.3)),gold,"mount")
                add(name,"H1",cylinder(x,d,6.5,8.1,4),metal,"mount")
        if name == "MAIN":
            # Local steps keep both rear locating pins on laminate and
            # clear the flange fasteners. Datums match scripts/hardware/pcb.py.
            for x0, x1, d0 in data["rearReliefs"]:
                tools.append(outline((x0 - (x0 == ext[0]), x1, d0, 135, 25, 28)))
            for j, (x, d) in enumerate(mounts, 1):
                tools.append(cylinder(x, d, 25, 29, 3.3))
                support(name, "P" + str(j), (x, d, 25.85), 3.3, "floor post")
                add(
                    name,
                    "P" + str(j),
                    cylinder(x, d, 2.5, 25.85, data["mainPostDiameter"]).cut(cylinder(x, d, 2, 26, 3.3)),
                    gold,
                    "mount",
                )
                add(
                    name, "P" + str(j), cylinder(x, d, 27.45, 29.2, 5.5), metal, "mount"
                )
        if name == "USB":
            for i, (x, d) in enumerate(studs, 1):
                tools.append(cylinder(x, d, 29, 32, 2.3))
                support(name, "S" + str(i), (x, d, 30), 2.3, "bracket stud")
                add(
                    name,
                    "S" + str(i),
                    cylinder(x, d, 30, 33.6, 2).fuse(cylinder(x, d, 31.60, 33.2, 3.6)),
                    gold,
                    "mount",
                )
            plate = outline((234.5, 235.5, 8, 29, 11, 30))
            for d in (11, 25):
                support(name, "bracket", (235.5, d, 15), 3.2, "right wall")
                plate = plate.cut(
                    cq.Solid.makeCylinder(1.6, 3, (234, 15, -d), (1, 0, 0))
                )
            # Keep both arms clear of the underside W08 tail.
            (x1, d1), (x2, d2) = studs
            for x, end, d in ((x1-2.5,216,d1),(216,234.5,17.5),(x2-2.5,234.5,d2)):
                plate = plate.fuse(outline((x, end, d - 1.8, d + 1.8, 29, 30)))
            add(name, "saddle", plate, "#ba914c", "mount")
        if tools:
            s = s.cut(*tools)
        assert s.isValid() and len(s.Solids()) == 1
        add(name, name, s, colors[name], "board")


def main_packages(studio=HERE.parent / "hardware" / "studio"):
    """Read actual KiCad coordinates on both PCBs, including the bottom side."""
    with (studio / "3dmodels/placements.csv").open(encoding="utf8") as stream:
        measured = {(r["board"],r["ref"]):r for r in csv.DictReader(stream)
                    if r["board"] in ("MAIN","CORE")}
    from core_fit import arrays
    arrays(data,add,axis,outline)
    for board in ("MAIN","CORE"):
        with (studio / board / "locations.csv").open(encoding="utf8") as stream:
            locations = {r["reference"]:r for r in csv.DictReader(stream)}
        x0,x1,d0,d1,y0,y1 = blanks[board]
        for i,(x,d) in enumerate(data["corePosts"],1):
            hole=locations["H"+str(i+(4 if board=="MAIN" else 0))]
            assert abs(x0+float(hole["x_mm"])-x)<.001 and abs(d1-float(hole["y_mm"])-d)<.001
        for i,(x,d) in enumerate(data["arrays"],1):
            j=locations[("J30" if board=="MAIN" else "J40")+str(i)]
            assert j["face"]==("F" if board=="MAIN" else "B")
            assert float(j["angle_deg"])%360==(0 if board=="MAIN" else 180)
            assert abs(x0+float(j["x_mm"])-x)<.001 and abs(d1-float(j["y_mm"])-d)<.001
        for ref,row in locations.items():
            if ref.startswith("H"):
                continue
            p = measured.pop((board,ref))
            assert all(row[k]==p[k] for k in ("part","face","x_mm","y_mm")), ref
            assert float(row["angle_deg"])==float(p["rotation_deg"]), ref
            # Fixed parts have separate mating geometry, except the service headers.
            if row["constraint"]!="study" and ref not in ("J201","J202"):
                continue
            x, d = x0+float(p["x_mm"]), d1-float(p["y_mm"])
            h = float(p["height_mm"])
            front = p["face"]=="F"
            left,right = x+float(p["left_mm"]),x+float(p["right_mm"])
            near,far = d-float(p["bottom_mm"]),d-float(p["top_mm"])
            assert x0 <= left < right <= x1 and d0 <= near < far <= d1, ref
            lo,hi = (y1,y1+h) if front else (y0-h,y0)
            shade = {"J":"#b58139","C":"#c39764","R":"#536372"}.get(ref[0],"#252f39")
            add(board,ref,outline((left,right,near,far,lo,hi)),shade,"package")
            packages[ref] = dict(board=board,proposal=row["constraint"]=="study",
                                 part=p["part"],face=p["face"],height=h,
                                 origin=[round(x,3),round(d,3),y1 if front else y0])
    assert not measured, "Refresh the STEP measurements for both PCBs"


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
        "JST S3B-PH-SM4-TB",
        (198.2, 205.8, 30.2, 35.2, 6.5, 16.4),
        "+D",
        "Shared headphone and level board. Rear entry with front ring loose.",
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
            (202, 40, 11.45),
            (199, 46, 11),
            (197, 51, 10),
            (195, 54, 10),
            (192, 58, 12),
            q,
        ],
        3.2,
        "#ce5b39",
    )
    p = connector(
        "HP",
        "W04",
        "JST B3B-ZR",
        (220, 227, 25, 29, 6.5, 12.4),
        "+Y",
        "RV1 on HP. Fit W04 before installing the USB shelf.",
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
        ["HP", "MAIN"],
        [
            p,
            (223.5, 27, 16),
            (226, 31, 16),
            (226, 36, 9),
            (230.25, 44, 6),
            (230.25, 52, 7),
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
        (199.25, 215.25, 30.5, 34.5, 44.95, 50.85),
        "+Y",
        "Lift vertically before sliding out the front assembly.",
    )
    q = connector(
        "MAIN",
        "W05",
        "JST B9B-ZR",
        (204, 220, 90, 94, 27.45, 33.35),
        "+Y",
        "Upper face. Rise over the service volume.",
    )
    route(
        "W05",
        ["NET", "MAIN"],
        [
            p,
            (207.25, 32.5, 54),
            (207.5, 35, 56),
            (208, 41, 56),
            (211, 76, 52),
            (212, 85, 49),
            (212, 91, 43),
            q,
        ],
        5,
        "#82a926",
    )
    p = connector(
        "USB",
        "W08",
        "FH41-30S-0.5SH(05)",
        (203.5, 223, 25.05, 31.05, 27.5, 30),
        "+D",
        "Underside. J2.30 to J108.1. Verify same-side contacts, bend and channel.",
    )
    q = connector(
        "MAIN",
        "W08",
        "FH41-30S-0.5SH(05)",
        (203.5, 223, 59.6, 65.6, 23.35, 25.85),
        "-D",
        "Underside. J108.1 to USB J2.30. Verify same-side contact faces.",
    )
    route(
        "W08",
        ["USB", "MAIN"],
        [p,*[(213.25,31.5+8*i/16,26.675+2.075*math.cos(math.pi*i/16)) for i in range(17)],q],
        .5,
        "#d561a5",
        16.7,
    )
    p = connector(
        "USB", "W13", "BTY-W13-20AWG",
        (223.6, 225.6, 19.6, 26.2, 31.6, 34.6), "+Y",
        "J4 captive pair. Clamp sleeved leads to bracket before bend.",
    )
    q = connector(
        "MAIN", "W13", "436500215",
        (192.7, 204.3, 68.1, 74.9, 16.1, 25.85), "-Y",
        "J113 Micro-Fit. Latch underneath before mounting MAIN.",
    )
    route("W13", ["USB", "MAIN"], [
        # Stay below NET tails. Pass outside MAIN before dropping under it.
        p, (224.6, 26, 35.25), (224.6, 29, 35.25), (229, 32, 35.25),
        (231.5, 35, 34), (231.5, 39.5, 30), (231.5, 43, 23),
        (229.5, 45, 19), (224, 45.5, 14), (219, 46.5, 10), (211, 50, 7), (200, 58, 7),
        (198.5, 68, 7), (198.5, 71.5, 11), q,
    ], 3.8, "#db6448")
    # W15 is physically separate from W13. Reserve the full mated height
    # below MAIN, including the unpopulated third housing cavity.
    p = connector(
        "USB", "W15", "BTY-W15-20AWG",
        (200.5, 202.5, 20, 26.6, 31.6, 34.6), "+Y",
        "J6 captive HOST pair. Secure at the shelf. Check bend before fitting NET.",
    )
    q = connector(
        "MAIN", "W15", "436500315",
        (171.2, 185.8, 64.6, 71.4, 8.29, 25.85), "-Y",
        "J115 proposed. 436450300 housing, contacts 1 and 2 only. Check key and latch.",
    )
    route("W15", ["USB", "MAIN"], [
        p, (201.5, 23.3, 35.5), (201.5, 27, 35.5), (200, 31, 35.5),
        (198, 34, 34.5), (195, 35.5, 31), (191, 36, 26),
        (186, 37, 21), (184, 42, 16), (182, 47, 11), (180, 53, 7.5),
        (178.5, 59, 5.7), (178.5, 64, 5.5), (178.5, 66.5, 6.2), q,
    ], 4.2, "#178779")
    q = connector(
        "MAIN",
        "W09",
        "JST B2P-VH",
        (92.5, 103.5, 69, 78, 27.45, 27.45 + lib.VH_HEIGHT),
        "+Y",
        "J109. Isolated DC only. Check harness retention and current.",
    )
    x0,x1,d0,d1,_,y = lib.CN2
    start = ((x0+x1)/2, (d0+d1)/2, y)
    axis("BAY","W09","RPS-65-24 CN2 / JST VH 4",start,"+Y",
         "VHR-4N to MAIN VHR-2N. Termination and derating review open.","exit midpoint")
    route(
        "W09",
        ["BAY", "MAIN"],
        [
            start,
            (78.1, 65, 36), (79.5, 62, 44), (84, 62, 49),
            (91, 65, 53), (96, 70, 52), (98, 73.5, 48),
            q,
        ],
        4,
        "#ba7745",
    )
    # Endpoints follow pin 1 and the actual pitch of each fixed MAIN header.
    # The boxes reserve mated height. Loop slack, insulation and clips need a sample.
    with (HERE.parent/"hardware/studio/MAIN/locations.csv").open(encoding="utf8") as f:
        fixed={r["reference"]:r for r in csv.DictReader(f)}
    def bay_lead(key,ref,pitch,contacts,size,start,part,desc,points,diameter,color):
        row=fixed[ref]
        assert row["face"]=="F" and float(row["angle_deg"])==0
        x0,_,_,d1,_,y=blanks["MAIN"]
        x=x0+float(row["x_mm"])+pitch*(contacts-1)/2
        d=d1-float(row["y_mm"])
        w,l,h=size
        end=connector("MAIN",key,row["part"],(x-w/2,x+w/2,d-l/2,d+l/2,y,y+h),
                      "+Y",ref+". "+desc)
        axis("BAY",key,part,start,"+Y",desc,"lead exit")
        route(key,["BAY","MAIN"],[start,*points,end],diameter,color)
    bay_lead("W11","J110",2.54,4,(11.8,7.5,16),(19,84,71),
             "Noctua NF-A4x10 5V PWM","Fan lead, 5 V only. Secure clear of rotor.",
             [(25,84,71),(31,76,70),(39,62,70),(50,56,70),
              (72,55,70),(84,59,70),(92,70,69),(94,81,61)],3.5,"#316788")
    add("BAY","W12",outline((83,87,50,54,36,42)),"#506e72","bay")
    bay_lead("W12","J111",2,2,(6.5,6.5,12),(85,52,42),
             "Vishay NTCLE100E3103JB0","Supply inlet probe. Insulated clip study.",
             [(85,52,54),(92,56,61),(102,64,61),(107,78,56),(107,87,49)],2,"#319784")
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
            (226.5, 13.75, 69),
            (226.5, 28, 69),
            (220, 46, 68),
            (194, 68, 60),
            (187, 86, 52),
            (187, 94, 44),
            q,
        ],
        1.8,
        "#e3aa30",
    )

    # Unassigned header envelope. Keep away from the RF pigtail and W05.
    status = next(r for r in records if r["key"] == "STATUS")
    x, d, y = status["X"], status["D"] + 12, status["Y"]
    lamp = connector("MAIN", "W14", "JST B3B-ZR",
                     (219.5, 226.5, 70, 74, 27.45, 34.45), "+Y",
                     "J114. Pin 1 5 V, pin 2 pixel data, pin 3 GND. Secure tail.")
    route("W14", ["CASE", "MAIN"],
          [(x, d, y), (x, 32, y), (225, 47, 52), (223, 65, 49),
           (223, 72, 44), lamp], 3, "#279d95")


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
                owner == o and (o == "CASE" or (o == "BAY" and
                    not {name,m}.intersection({"supply","tray","CN1","W09","entry space"})))
            ):
                continue
            if {k, g} == {"panel", "part"} or {k, g} == {"panel", "bay"}:
                continue  # Record panel seating separately.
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
            1 if r["key"] in ("W10", "W14") else 2
        )
    return {"pairs": n, "solid_checks": tests, "clashes": len(hits)}


def table(name, header, rows):
    (folder / "tables").mkdir(exist_ok=True)
    with (folder / "tables" / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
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
        ("TOP/F01","TOP/F02"),
        ("TOP/MAIN-L","NET/NETWORK"),
        ("TOP/TOP","NET/NET"),
        ("HP/LEVEL","HP/PHONES"),
        ("HP/LEVEL","USB/USB-C"),
        ("CASE/RF","NET/NETWORK"),
        ("USB/USB-C", "NET/NETWORK"),
        ("USB/COMPUTER","USB/USB-C"),
        ("USB/COMPUTER","NET/NETWORK"),
        ("CORE/CORE","MAIN/MAIN"),
        ("CORE/CORE","MAIN/LINK-A"),
        ("CORE/CORE","LOOM/W01"),
        ("CORE/CORE","MAIN/W12"),
        ("CORE/CORE","MAIN/W10"),
        ("USB/W08", "NET/NETWORK"),
        ("LOOM/W08", "MAIN/W13"),
        ("USB/saddle", "HP/PHONES"),
        ("USB/saddle", "HP/HP"),
        ("HP/W04", "USB/saddle"),
        ("HP/W03", "USB/saddle"),
        ("USB/W13", "USB/S2"),
        ("USB/W13", "USB/W08"),
        ("LOOM/W13", "USB/USB"),
        ("LOOM/W13", "USB/S2"),
        ("LOOM/W13", "NET/NETWORK"),
        ("LOOM/W13", "MAIN/MAIN"),
        ("LOOM/W13", "MAIN/P2"),
        ("LOOM/W13", "LOOM/W08"),
        ("USB/W15", "USB/S1"),
        ("MAIN/W15", "MAIN/W03"),
        ("MAIN/W15", "MAIN/W13"),
        ("LOOM/W15", "USB/USB"),
        ("LOOM/W15", "MAIN/MAIN"),
        ("LOOM/W15", "BOT/MAIN-R"),
        ("LOOM/W15", "BOT/BOT"),
        ("LOOM/W15", "LOOM/W03"),
        ("LOOM/W15", "LOOM/W08"),
        ("LOOM/W15", "LOOM/W13"),
        ("LOOM/W08", "MAIN/MAIN"),
        ("LOOM/W08", "MAIN/P2"),
        ("LOOM/W08", "HP/HP"),
        ("LOOM/W04", "MAIN/P2"),
        ("LOOM/W04","LOOM/W13"),
        ("LOOM/W04","CASE/lower"),
        ("LOOM/W05", "MAIN/service space"),
        ("LOOM/W10", "NET/NETWORK"),
        ("CASE/STATUS", "CASE/RF"),
        ("CASE/STATUS", "NET/NETWORK"),
        ("LOOM/W14", "NET/NETWORK"),
        ("LOOM/W14", "LOOM/W10"),
        ("LOOM/W14", "LOOM/W05"),
        ("MAIN/W14", "MAIN/service space"),
        ("MAIN/LINK-A", "MAIN/LINK-B"),
        ("MAIN/W08", "MAIN/P2"),
        ("MAIN/MAIN", "BAY/tray"),
        ("BAY/supply", "BAY/entry space"),
        ("BAY/supply", "BAY/IEC-IN"),
        ("BAY/supply", "BAY/Fan_support"),
        ("BAY/CN1", "BAY/Fan_support"),
        ("BAY/W09", "BAY/IEC-IN"),
        ("LOOM/W09", "BAY/IEC-IN"),
        ("LOOM/W11", "BAY/IEC-IN"),
        ("LOOM/W11", "BAY/supply"),
        ("LOOM/W11", "BAY/Fan_support"),
        ("LOOM/W12", "LOOM/W09"),
        ("LOOM/W12", "LOOM/W11"),
        ("BAY/W12", "BAY/supply"),
        ("BAY/entry space", "BAY/IEC-IN"),
        ("BAY/tray", "BAY/entry space"),
        ("MAIN/LINK-B", "BAY/IEC-IN"),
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
        "USB-C", "COMPUTER",
        "LEVEL",
        "LINK-A",
        "WIFI-SETUP",
        "IEC-IN",
        "RF", "STATUS",
    ):
        r = next(a for a in records if a["key"] == key)
        back = r["faces"] == "+D"
        d = r["D"]
        face = "rear" if back else "front"
        plate = next(s for b, k, s, c, t in geos if k == face and t == "panel")
        hits = []
        for b, k, s, c, t in geos:
            if k == key and t in ("part","bay"):
                hits.extend(plate.intersect(s).Solids())
        total = sum(x.Volume() for x in hits)
        if key in ("IEC-IN","WIFI-SETUP","STATUS"):
            assert total < 1e-5, f"{key} interferes with panel cutout by {total:.7f} mm3"
        depth = max(
            [0] + [(bounds(x)[3] - d if back else d - bounds(x)[2]) for x in hits]
        )
        rows.append([key, face, round(total, 5), round(depth, 3)])
    table("board-seats", ["example", "face", "intersection_mm3", "depth_mm"], rows)
    print("Panel contacts", [r for r in rows if r[2] > 0], flush=True)


def panel_assets():
    """Synchronize the drawing, print artwork and public case reference."""
    from board_plan import draw
    from labels import build
    views = HERE.parent / "docs/architecture/visuals"
    subprocess.run(["node","--input-type=module","-e",
                    "import {panelSchedule} from './chassis.mjs'; import {writeFileSync} from 'node:fs'; "
                    "writeFileSync('panel-centres.csv',panelSchedule());"],cwd=views,check=True)
    u["write_dxf"]()
    draw()
    build.main()
    subprocess.run(["node","build.mjs"],cwd=views,check=True)
    base = cq.Assembly(name="BETTY_case_blank")
    for name, solid in u["covers"]():
        base.add(solid, name=name)
    for name, z in [("front",u["MOUNT"]), ("rear",-u["D"]+u["I"])]:
        base.add(u["panel"](z),name=name)
    for i,(_,_,solid,_,kind) in enumerate(geos):
        if kind == "foot":
            base.add(solid,name=f"foot_{i}")
    base.export(str(HERE / "ucs-case-study.step"))


def export(check):
    model = cq.Assembly(name="BETTY_C1")
    # Capture exact CAD bounding boxes before tessellation adds mesh tolerances.
    table("part-bounds", ["group","name","x_min","x_max","d_min","d_max","y_min","y_max","solids"],
          [[kind, key if kind=="board" else f"{owner}_{key}_{i}",
            *(round(x,4) for x in bounds(s)),len(s.Solids())]
           for i,(owner,key,s,_,kind) in enumerate(geos)])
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

        meta[b] = {
            "bounds": blanks[b],
            "size": dims,
            "color": colors[b],
            "title": roles[b][0],
            "note": roles[b][1],
            "axes": "X D Y",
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
    access = study(records)
    assert access["pair"]>=3 and access["grip"]>=2 and access["minimum"]>=1
    payload = {
        "access": access,
        "body": data["body"],
        "inset": data["panelInset"],
        "lid": data["lidMark"],
        "iecEntry": data["iecEntry"],
        "boards": meta,
        "packages": packages,
        "ports": records,
        "mounts": anchors,
        "cables": routes,
        "checks": check,
        "usbReserveGap": round(-next(p["bottom"] for p in data["frontFeatures"] if p["name"]=="NETWORK")
                                + next(p["top"] for p in data["frontFeatures"] if p["name"]=="USB-C"),2),
        "meshes": meshes,
    }
    out = Path(__file__).with_name("board-view.in").read_text(encoding="utf8")
    out = out.replace("@DATA@", json.dumps(payload, separators=(",", ":"))).replace(
        "@MESH@", base64.b64encode(zlib.compress(binary, 9)).decode()
    )
    assets = HERE / "labels"
    art = [(assets / (face+".svg")).read_text(encoding="utf8").split('<g data-layer="cuts"',1)[0]
           .replace('width="232mm" height="74mm"', 'width="3712" height="1184"') + "</svg>"
           for face in ("front","rear")]
    out = out.replace("@ART@",json.dumps(art)).replace("@PRINT@",
        base64.b64encode((assets / "Betty-labels-A4.pdf").read_bytes()).decode("ascii"))
    (folder / "board-fit.html").write_text(out, encoding="utf8",newline="\n")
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
    main_packages()
    checks = audit()
    seating()
    distances()
    if "--check" not in sys.argv:
        if not vendor:
            panel_assets()
        export(checks)
