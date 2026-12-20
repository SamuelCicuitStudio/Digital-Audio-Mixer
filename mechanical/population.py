# SPDX-License-Identifier: MIT
"""Mechanical candidates. Local coordinates use +Z out of the panel, +Y up.
All mounting shoulders are at Z=0 on the INNER face. Lengths in mm.
"""

import json
import subprocess
from functools import lru_cache
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
VENDOR = HERE / "vendor"
METAL, BLACK, GOLD, TEAL = "#b9c7d2", "#202933", "#d9a754", "#207565"
# RPS-65-24 outline rotated across the bay. Keep the rear for both entries.
SUPPLY = (6, 82.2, 42, 92.8, 8.5, 32.5)
TRAY = (5, 83.2, 40, 94, 6, 7.5)
# The external dock is removable. The rear panel under its upper half is solid.
DOCK_NECK = (34.5, 53, 139.75, 180.75, 6, 38)
DOCK_SEATS = ((23,58),(73,58))
PSU_FEET = tuple((x, d) for x in (9.175, 79.025) for d in (45.175, 89.625))
# Module STEP has 1.6 mm FR4. Allow 3 mm under the board per the drawing.
PSU_TOP = SUPPLY[4] + 1.6
VH_HEIGHT = 16.5
# Connector outlines centred from the supplier 3D outline, including mated height.
CN1 = (6.45, 14.45, 70.925, 82.925, PSU_TOP, PSU_TOP + VH_HEIGHT)
CN2 = (74, 82.2, 58.775, 74.655, PSU_TOP, PSU_TOP + VH_HEIGHT)
ENTRY = (31.5, 78.5, 99, 135.25, 5, 35)
FAN_D, FAN_Y = 65, 55
FAN_X = 7
FAN_BOX = (6.1, 18.5, 45, 85, 35, 75)
VENT_Y = (35, 45, 50, 55, 60, 65, 70)
# Service windows in carrier blanks avoid showing solid FR4 through the pins.
# The front audio and rear data connectors need real footprints in ECAD.
RELIEFS = {
    "Audio": [(21.2 + 28 * i - 9, 21.2 + 28 * i + 9, 9.9, 29.25) for i in range(6)]
    + [(183, 195, 7.3, 24.25)],
    "LINK": [(x - 12, x + 0.1, 112, 114.5) for x in (100, 132)]
    + [(x - 6.3, x - 3.8, 119.5, 123.8) for x in (100, 132)]
    + [(x + 3.8, x + 6.3, 128.8, 132.2) for x in (100, 132)]
    + [(x - 13, x - 6, 126.4, 132.2) for x in (100, 132)],
    "NETWORK": [
        (217.4, 229.5, 25.5, 28),
        (211.2, 213.7, 6, 10.3),
        (221.3, 223.8, 16.2, 20.5),
    ],
}


@lru_cache(maxsize=1)
def chassis():
    """Read the same dimensions and placements used by the drawings."""
    return json.loads(
        subprocess.check_output(
            [
                "node",
                "--input-type=module",
                "-e",
                "import * as geo from './chassis.mjs'; geo.panelSchedule(); console.log(JSON.stringify(geo));",
            ],
            cwd=HERE.parent / "docs" / "architecture" / "visuals",
        )
    )


def block(w, h, d, x=0, y=0, z=0, r=0):
    if r and abs(h-2*r)<1e-6 and w>h:
        return cq.Workplane("XY", origin=(x,y,z)).slot2D(w,h).extrude(d).val()
    part = cq.Workplane("XY", origin=(x, y, z)).box(
        w, h, d, centered=(True, True, False)
    )
    return (part.edges("|Z").fillet(r) if r else part).val()


def post(diameter, z0, z1, x=0, y=0):
    return cq.Solid.makeCylinder(diameter / 2, z1 - z0, (x, y, z0))


def outline(box):
    x0, x1, d0, d1, y0, y1 = box
    return cq.Solid.makeBox(x1 - x0, y1 - y0, d1 - d0, (x0, y0, -d1))


def vent_tools():
    # Slots in the candidate covers only. No holes through the seam at Y40.
    for x in (1.25, 236.75):
        for y in VENT_Y:
            yield (
                block(36, 3, 6, 0, 0, -3, 1.49)
                .rotate((0, 0, 0), (0, 1, 0), 90)
                .translate((x, y, -FAN_D))
            )


def apertures(data):
    # (face, feature, x from outside left, y UP, width, height, corner radius).
    # A zero height denotes a circular hole with diameter w.
    for p in data["frontFeatures"] + data["rearFeatures"]:
        face, name, x, y = p["face"], p["name"], p["x"], data["body"]["height"] - p["y"]
        spec = {
            "PHONES LEVEL": (7.2, 0, 0),
            "MAIN PHONES": (11.2, 0, 0),
            "WI-FI": (6.7, 0, 0),
            "USB-C": (10.2, 4.7, 1.4),
            "NETWORK": (22.2, 0, 0),
            "WIFI SETUP": (3, 0, 0),
            "LINK A": (24, 0, 0),
            "LINK B": (24, 0, 0),
            "IEC IN": data["iecEntry"]["opening"],
            "AC IO": data["acEntry"]["opening"],
        }[name]
        if name == "AC IO":
            face = "dock"
        yield face, name, x, y, *spec
        if name == "AC IO":
            sx, sy, hole = data["acEntry"]["fixings"]
            for a in (-1, 1):
                for b in (-1, 1):
                    yield face, "AC IO fixing", x+a*sx/2, y+b*sy/2, hole, 0, 0
        if name in ("NETWORK", "LINK A", "LINK B"):
            dx, dy = (9.9, 9.9) if name == "NETWORK" else (9.5, 12)
            for sign in (-1, 1):
                yield face, name + " fixing", x + sign * dx, y - sign * dy, 3.2, 0, 0


def cut_panels(data, front, rear, z_front, z_rear):
    cutters = {"front": [], "rear": []}
    for face, _, x, y, w, h, r in apertures(data):
        if face == "dock":
            continue
        if face == "rear":
            x = data["body"]["width"] - x
        z = (z_front if face == "front" else z_rear) - 1
        cutters[face].append(
            block(w, h, 4, x, y, z, r) if h else post(w, z, z + 4, x, y)
        )
    return front.cut(*cutters["front"]), rear.cut(*cutters["rear"])


def rx(shape, a):
    return shape.rotate((0, 0, 0), (1, 0, 0), a)


def ry(shape, a):
    return shape.rotate((0, 0, 0), (0, 1, 0), a)


def rz(shape, a):
    return shape.rotate((0, 0, 0), (0, 0, 1), a)


def nut(across, z, length, hole=6.4):
    blank = (
        cq.Workplane("XY", origin=(0, 0, z))
        .polygon(6, across, circumscribed=True)
        .extrude(length)
        .val()
    )
    return blank.cut(post(hole, z - 1, z + length + 1))


@lru_cache(None)
def read_step(filename):
    file = Path(filename)
    if not file.is_file():
        raise FileNotFoundError(
            f"{file} is required. See mechanical/README.md for sources."
        )
    print("Reading", file.name, flush=True)
    solids = cq.importers.importStep(str(file)).solids().vals()
    assert solids and all(s.isValid() for s in solids), file
    return cq.Compound.makeCompound(solids)


def rack_dock(data):
    """Unpowered packaging only. One rigid C13 interface, no flying mains lead."""
    ac=data["acEntry"]
    plane=135.25+ac["dockOffset"]
    front=plane+ac["panel"]
    # Closed removable pod. The TRUE1 cut and fasteners belong only to its face.
    body=outline((15,81,137.75,front,38,77.1))
    cavity=outline((16.5,79.5,139.25,plane,39.5,75.6))
    tools=[]
    for face,_,x,y,w,h,r in apertures(data):
        if face=="dock":
            tools.append(block(w,h,4,238-x,y,-front-1,r) if h else
                         post(w,-front-1,-front+3,238-x,y))
    # Keep the rear mounting pads outside the enclosure. No through holes.
    pads=[post(6,-137.75,-136.75,x,y) for x,y in DOCK_SEATS]
    shell=body.cut(cavity,*tools).fuse(*pads)
    return shell.fuse(outline(DOCK_NECK))


def switched_inlet():
    """KEB2 switched inlet envelope. Switch and inlet rotate together."""
    ac = chassis()["iecEntry"]
    w,h,t,r = ac["flange"]
    bw,bh,depth,br = ac["housing"]
    z = ac["panel"]
    dark = "#0e131b"
    bezel = block(w,h,t,0,0,z,r)
    housing = block(bw,bh,depth,0,0,z-depth,br)
    socket = (cq.Workplane("XY",origin=(0,0,-14))
              .polyline([tuple(p) for p in ac["socket"]]).close().extrude(20).val())
    switch = block(20.4,24.2,8,-8.75,0,-2,1.0)
    yield "KEB2", bezel.fuse(housing).cut(socket,switch), BLACK
    # A dark recess, keyed on the right. The earth blade is closer to the mouth.
    floor = (cq.Workplane("XY",origin=(0,0,-14))
             .polyline([tuple(p) for p in ac["socket"]]).close().extrude(0.2).val())
    yield "cavity", floor, dark
    for i,(x,y) in enumerate(ac["blades"]):
        blade = block(4,2,15.6 if i==2 else 13.6,x,y,-13.8,.3)
        yield f"blade{i}", blade, METAL
    # Generic spring profiles and contact extents. These represent occupied
    # space only. They deliberately carry no internal circuit detail.
    for side in (-1,1):
        tab = (cq.Workplane("XZ").polyline([(20.85,-10),(22.5,0),
               (20.85,0)]).close().extrude(6,both=True).val())
        yield "spring", tab if side>0 else tab.mirror("YZ"), BLACK
    for i,(x,y) in enumerate([(-11,5),(-11,-5),(8.8,7),(8.8,-7),(12.8,0)]):
        reach = 25.5 if i<2 else 27.7
        yield "tail", block(.8,4.8,reach-depth,x,y,z-reach), METAL
    # Local switch on the left. Both legends turn with the module.
    cx,cy,rw,rh = ac["rocker"]
    yield "well", block(20.35,24.15,.5,-8.75,0,-2,.9), dark
    def on_switch(s):
        return ry(s,8).translate((cx,cy,2.3))
    yield "rocker", on_switch(block(rw,rh,4.6,0,0,-2.3,1.4)), "#39414e"
    yield "I", on_switch(block(3.5,.65,.1,-4.4,0,2.3)), "#f4f5fc"
    yield "O", on_switch(post(3.6,2.3,2.4,4.2,0).cut(post(2.5,2,2.5,4.2,0))), "#f4f5fc"


def ac_coupler(vendor):
    """NAC3PX-TOP, shared front flange. Detailed supplier solid for --vendor."""
    ac = chassis()["acEntry"]
    z = ac["panel"]
    if vendor:
        solid = read_step(VENDOR / "NAC3PX-TOP.stp")
        yield "NAC3PX-TOP", rx(solid,90).translate((-15.2,0,z)), BLACK
        return
    w,h,t,r = ac["flange"]
    sx,sy,d = ac["fixings"]
    holes = [post(d,z-1,z+t+1,i*sx/2,j*sy/2) for i in (-1,1) for j in (-1,1)]
    flange = block(w,h,t,0,0,z,r).cut(*holes)
    # Lightweight face for the public assembly. Keys, contact details and
    # sealed bridge are indicative. Envelope and fasteners use the drawing.
    for i,(x,diam,reach) in enumerate(ac["sockets"]):
        end = z+t+reach
        bore = 14 if not i else 19.5
        shoulder = 16 if not i else 13
        flange = flange.fuse(post(diam,z-shoulder,end,x)).cut(
            post(bore,z-8,end+1,x),block(5,4,12,x,bore/2,end-11))
        yield "insert", post(bore-4,z-8,end-1,x).cut(post(bore-8,z-7,end,x)), "#333942"
        yield "centre", post(3.2,z-7,end-3,x), METAL if not i else BLACK
        yield "ring", post(diam-1,end,end+.01,x).cut(post(diam-2,end-1,end+1,x)), "#555b65"
    yield "TRUE1", flange, BLACK
    yield "bridge",block(33,15,4,3,0,z-20,2),BLACK
    for x,y in [(-20,-3),(-11,-3),(-15.2,4)]:
        yield "terminal",block(.8,6.3,13.8,x,y,z-29.8),METAL


def handrails(width, height, grips):
    """Separate folded side plates with straight GN 425 style round bars."""
    y0 = (height - grips["pitch"]) / 2
    y1 = height - y0
    bend = 10
    z = grips["reach"] - grips["diameter"] / 2
    d = bend / 2**0.5
    for side, x, edge in (
        ("Left", -grips["offset"], -1),
        ("Right", width + grips["offset"], width + 1),
    ):
        # Plate outside the body. Only the lower return attaches to the base.
        plate = block(grips["extension"], 78, 2, x, height / 2, -2, 2)
        lip = block(2, 34, 30, edge, 22, -32)
        for y in (14, 30):
            lip = lip.cut(ry(post(3.5, -2, 2), 90).translate((edge, y, -23)))
        for i, y in enumerate((y0, y1)):
            plate = plate.cut(post(4.5, -3, 1, x, y))
            yield (
                f"{side}_disc_{i}",
                post(12, 0, 1, x, y).cut(post(4.5, -1, 2, x, y)),
                METAL,
            )
        yield f"{side}_bracket", plate.fuse(lip), "#313b46"
        path = (
            cq.Workplane("YZ", origin=(x, 0, 0))
            .moveTo(y0, 1)
            .lineTo(y0, z - bend)
            .threePointArc((y0 + bend - d, z - bend + d), (y0 + bend, z))
            .lineTo(y1 - bend, z)
            .threePointArc((y1 - bend + d, z - bend + d), (y1, z - bend))
            .lineTo(y1, 1)
        )
        rail = (
            cq.Workplane("XY", origin=(x, y0, 1))
            .circle(grips["diameter"] / 2)
            .sweep(path)
            .val()
        )
        for y in (y0, y1):
            rail = rail.cut(post(4, 0, 9, x, y))
        yield f"{side}_GN425", rail, "#d4dbe0"


def supply_hole(x, d, dia, y, height):
    return cq.Solid.makeCylinder(dia / 2, height, (x, y, -d), (0, 1, 0))


def supply_cradle():
    # Open below the solder side. Four local seats are intentional contacts.
    x0, x1, d0, d1, lo, hi = TRAY
    frame = outline(TRAY).cut(outline((5.9,82.3,41.9,92.9,lo-1,hi+1)))
    for x,d in PSU_FEET:
        frame = frame.fuse(supply_hole(x,d,7.2,lo,SUPPLY[4]-lo))
        frame = frame.cut(supply_hole(x,d,3.2,lo-1,5))
    assert frame.isValid() and len(frame.Solids()) == 1
    return frame.clean()


def power_module(vendor):
    """Unpowered packaging reference. Local supplier file or simplified public volumes."""
    x0,x1,d0,d1,y0,_ = SUPPLY
    if vendor:
        module = read_step(VENDOR / "RPS-65.stp")
        b = module.BoundingBox()
        assert abs(b.xlen-76.2)<.01 and abs(b.ylen-50.8)<.01
        yield rx(module,-90).translate((x0-b.xmin,PSU_TOP,b.ymin-d0)), "#b97c45"
        return
    pcb = outline((x0,x1,d0,d1,y0,PSU_TOP))
    for x,d in PSU_FEET:
        pcb = pcb.cut(supply_hole(x,d,3.2,y0-1,4))
    yield pcb, "#286449"
    # Component groups only. No proprietary component models or primary layout.
    for a,b,c,d,h,color in (
        (16,43,59,76.5,18.25,"#b88c51"),
        (47,67,48.18,75.68,22,"#d2a951"),
        (16,64,76.55,92.55,21,"#939ea5"),
        (16,47,42.15,43.15,21.5,"#98a3ae"),
        (36.46,46.62,43.15,48.18,19.5,"#596374"),
        (65,74,75.75,92.15,12.1,"#394654"),
    ):
        yield outline((a,b,c,d,PSU_TOP,PSU_TOP+h)),color
    for plug in (CN1,CN2):
        yield outline((*plug[:4],PSU_TOP,PSU_TOP+12)), "#ebe2cd"



def network(control, vendor):
    part = "NE8FBH-M-GB" if control else "NE8FDH-M-GB"
    if vendor:
        model = read_step(VENDOR / (part + ".stp"))
        yield part, model.translate((0, 0, 2.7 if control else 2.55)), METAL
    else:
        r = 21.9 if control else 23.7
        # Keep the connector hollow back to the contact field.
        flange = block(25 if control else 26, 25 if control else 31, 2, 0, 0, -2, 3)
        dx, dy = (9.9, 9.9) if control else (9.5, 12)
        for sign in (-1, 1):
            flange = flange.cut(post(3.2, -3, 1, sign * dx, -sign * dy))
        shape = flange.fuse(
            post(r, 0, 2.7 if control else 2.55), block(23, 24, 17, 0, 0, -19, 2)
        )
        socket = shape.cut(block(12.1, 8, 18, 0, 1, -14), block(6, 3, 18, 0, -4.5, -14))
        yield part, socket, METAL
        yield "rear_pcb", block(25, 25, 2.4, 0, 0.24, -21.4, 1), TEAL
        yield (
            "magnetics",
            block(18, 18, 2.2, 0, 1, -23.6 if control else -23.75, 1),
            BLACK,
        )
        yield "catch", block(10, 4, 1, 0, 14.6, 5.5 if control else 6, 0.6), METAL
        yield "spring", block(6, 1, 4.3, 0, 10.3, 2.7), METAL
        for i in range(8):
            yield f"contact{i}", block(0.45, 1, 9, (i - 3.5) * 1.02, 4.5, -11), GOLD
        for i in range(9):
            yield (
                f"pin{i}",
                block(0.5, 5.07, 0.7, 0.95 + i * 1.27, -13.535, -22.5),
                METAL,
            )
    # Thin contrasting marking printed around the mouths.
    color = "#3ad697" if control else "#37b9f9"
    yield "band", post(21.6, 2.71, 2.79).cut(post(19.9, 2.6, 3)), color


def headphones(vendor):
    # 1/4-inch stereo TRS. Rotate the terminals toward the right side wall.
    if vendor:
        yield "NRJ6HF", rz(read_step(VENDOR / "NRJ6HF.stp"), 90), BLACK
    else:
        housing = block(12.7, 15.75, 21.36, 0.15, 1.445, -21.36, 0.7)
        barrel = post(10.95, -24.3, 8.9).fuse(housing).cut(post(6.35, -23, 10))
        yield "NRJ6HF", barrel, BLACK
        for row, y in enumerate((-4.2, 7.23)):
            for i, d in enumerate((4.25, 10.65, 16.95)):
                pin = block(3.25, 0.46, 1.35, 8.125, y, -d - 0.675)
                yield f"pin_{row}_{i}", pin, METAL
    # NRJ-NUT-MK outside the 1.5 mm panel. Threads omitted.
    import math

    points = [
        (r * math.cos(i * math.pi / 44), r * math.sin(i * math.pi / 44))
        for i in range(88)
        for r in [7.275 if i % 2 else 6.9]
    ]
    ring = (
        cq.Workplane("XY", origin=(0, 0, 1.5)).polyline(points).close().extrude(4).val()
    )
    ring = ring.cut(post(11, 1, 6), block(16, 1.8, 2, 0, 0, 4.4))
    yield "NRJ_NUT_MK", ring, METAL


def population(name, vendor):
    if name == "AC IO":
        yield from ac_coupler(vendor)
    elif name=="IEC IN":
        yield from switched_inlet()
    elif name == "MAIN PHONES":
        yield from headphones(vendor)
    elif name in ("NETWORK", "LINK A", "LINK B"):
        yield from network(name == "NETWORK", vendor)
    else:
        raise KeyError(name)


def fan_bracket():
    """Upper bracket next to the lid. Allow for a detachable fan lead."""
    face = block(40, 42.5, 1, 0, 1.25, 5.5).cut(post(37, 5, 7))
    for u in (-16, 16):
        for v in (-16, 16):
            face = face.cut(post(4.3, 5, 7, u, v))
    foot = block(40, 1, 7, 0, 22, 6.5)
    return ry(face.fuse(foot), 90).translate((0, FAN_Y, -FAN_D))


def cooling(vendor):
    yield "Fan_support", fan_bracket(), METAL
    # Fan axis along X. The public simplification includes pad and boss bounds.
    if vendor:
        fan = read_step(VENDOR / "NF-A4x10_public-CAD.stp")
        for i, s in enumerate(sorted(fan.Solids(), key=lambda s: -s.Volume())):
            yield (
                f"NF_A4x10_{i}",
                rz(s, -90).translate((FAN_X, FAN_Y, -FAN_D)),
                ["#ded1b3", "#815944", BLACK][min(i, 2)],
            )
        return
    frame = block(40, 40, 10, 0, 0, 0, 3).cut(post(37, -1, 11))
    for u in (-16, 16):
        for v in (-16, 16):
            frame = frame.fuse(post(6.9, -0.5, 11.5, u, v)).cut(post(4.3, -1, 12, u, v))

    def orient(s):
        return ry(s, 90).translate((FAN_X, FAN_Y, -FAN_D))

    yield "frame", orient(frame), "#d4c6a5"
    yield "hub", orient(post(16, -0.88, 9.8)), BLACK
    for i in range(7):
        blade = (
            cq.Workplane("XY", origin=(0, 0, 3))
            .polyline([(8, 0), (14, -3), (17, -3), (17, 2), (13, 5), (7, 4)])
            .close()
            .extrude(4)
            .val()
        )
        yield f"blade{i}", orient(rz(blade, 360 * i / 7)), "#996853"
