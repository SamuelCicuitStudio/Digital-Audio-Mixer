# SPDX-License-Identifier: MIT
"""Mechanical candidates. Local coordinates use +Z out of the panel, +Y up.
All mounting shoulders are at Z=0 on the INNER face. Lengths in mm.
"""

import json
import os
import subprocess
from functools import lru_cache
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
VENDOR = HERE / "vendor"
METAL, BLACK, GOLD, TEAL = "#b9c7d2", "#202933", "#d9a754", "#207565"
KICAD = {
    "WIFI": "Connector_Coaxial.3dshapes/SMA_Amphenol_132289_EdgeMount.step",
    "PC": "Connector_USB.3dshapes/USB_C_Receptacle_Amphenol_12401610E4-2A.step",
}
# Candidate outlines on the floor plan. X from left, D from front, Y above base.
# Tuples contain X0, X1, D0, D1, Y0, Y1. Use the bounds to generate the DXF too.
BOARDS = {
    "Main": (86, 228, 40, 130, 9, 10.6),
    "Audio_upper": (7.5, 203.5, 6, 38, 42.85, 44.45),
    "Audio_lower": (7.5, 203.5, 6, 38, 35.55, 37.15),
    "Network": (86, 148, 99, 132, 25.85, 27.45),
    "Phones": (216.25, 217.85, 6, 32, 3.9, 20.1),
    "Control": (203.5, 231.5, 6.6, 37, 31.85, 33.45),
    "Power": (23, 81, 40, 131, 8, 9.6),
    "USB": (203.5, 217.5, 6, 30, 20.82, 22.42),
    "RF": (203.5, 217.5, 6.5, 29, 67.52, 69.12),
}
# Volume above the main PCB for PD, protected VBUS supply and USB lane switch.
USB_PD = (182, 218, 54, 80, 10.6, 22.6)
FLEX = (94, 129, 55, 80, 16, 28)
SUPPLY = (26, 78, 42, 129, 9.6, 39.1)
ENTRY = (29.75, 74.25, 99, 135.25, 42, 72)
FAN_D, FAN_Y = 65, 48
FAN_X = 7
FAN_BOX = (6.1, 18.5, 45, 85, 28, 68)
# Service windows in carrier blanks avoid showing solid FR4 through the pins.
# The front audio and rear data connectors need real footprints in ECAD.
RELIEFS = {
    "Audio": [(21.2 + 28 * i - 9, 21.2 + 28 * i + 9, 9.9, 29.25) for i in range(6)]
    + [(183, 195, 7.3, 24.25)],
    "Network": [(x - 12, x + 0.1, 112, 114.5) for x in (100, 132)]
    + [(x - 6.3, x - 3.8, 119.5, 123.8) for x in (100, 132)]
    + [(x + 3.8, x + 6.3, 128.8, 132.2) for x in (100, 132)]
    + [(x - 13, x - 6, 126.4, 132.2) for x in (100, 132)],
    "USB": [(205.5, 215.5, 5, 6.3), (205.5, 215.5, 10.5, 13.3)],
    "Control": [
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
                "import * as geo from './chassis.mjs'; console.log(JSON.stringify(geo));",
            ],
            cwd=HERE.parent / "docs" / "architecture" / "visuals",
        )
    )


def block(w, h, d, x=0, y=0, z=0, r=0):
    part = cq.Workplane("XY", origin=(x, y, z)).box(
        w, h, d, centered=(True, True, False)
    )
    return (part.edges("|Z").fillet(r) if r else part).val()


def post(diameter, z0, z1, x=0, y=0):
    return cq.Solid.makeCylinder(diameter / 2, z1 - z0, (x, y, z0))


def outline(box):
    x0, x1, d0, d1, y0, y1 = box
    return cq.Solid.makeBox(x1 - x0, y1 - y0, d1 - d0, (x0, y0, -d1))


def boards():
    for name, coords in BOARDS.items():
        board = outline(coords)
        tools = [
            outline((*bounds, 0, 80)) for bounds in RELIEFS.get(name.split("_")[0], [])
        ]
        if tools:
            board = board.cut(*tools)
        if name == "Phones":
            # Vertical carrier beside the NRJ6HF. Space for each contact and
            # locating post, with relief for the rectangular STEP pin corners.
            for y in (10.75 - 4.2, 10.75 + 7.23):
                for d, r in ((4.25, 0.8), (7.45, 1.02), (10.65, 0.8), (16.95, 0.8)):
                    drill = cq.Solid.makeCylinder(
                        r, 3, (215.75, y, -4.75 - d), (1, 0, 0)
                    )
                    board = board.cut(drill)
        if name == "Main":
            # Four example M3 supports, chosen outside the card footprint.
            for x in (91, 223):
                for d in (45, 125):
                    board = board.cut(
                        cq.Solid.makeCylinder(1.65, 4, (x, 8, -d), (0, 1, 0))
                    )
                    standoff = post(6, 0, 6.5).cut(post(3.3, -1, 8))
                    yield (
                        f"Post_{x}_{d}",
                        standoff.rotate((0, 0, 0), (1, 0, 0), -90).translate(
                            (x, 2.5, -d)
                        ),
                        GOLD,
                    )
        yield name, board, "#15645b" if name == "Main" else TEAL


# Keep the control and cap together while clearing the adjacent TRS terminals.
DIAL_ADVANCE = 0.6


def dial_carrier():
    # Edge-on board. The relief groups the clip and pin openings for review.
    return (
        block(13.5, 18, 1.6, 225.5, 15.5, -14.844)
        .cut(block(12, 14.8, 4, 225.5, 15, -16))
        .translate((0, 0, DIAL_ADVANCE))
    )


def vent_tools():
    # Slots in the candidate covers only. No holes through the seam at Y40.
    for x in (1.25, 236.75):
        for y in (30, 35, 45, 50, 55, 60, 65):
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
            "FLEX": (6.7, 0, 0),
            "USB-C": (10.2, 4.7, 1.4),
            "ETHERNET": (22.2, 0, 0),
            "LINK A": (24, 0, 0),
            "LINK B": (24, 0, 0),
            "AC IN": (42, 27.5, 3),
        }[name]
        yield face, name, x, y, *spec
        if name in ("ETHERNET", "LINK A", "LINK B"):
            dx, dy = (9.9, 9.9) if name == "ETHERNET" else (9.5, 12)
            for sign in (-1, 1):
                yield face, name + " fixing", x + sign * dx, y - sign * dy, 3.2, 0, 0


def cut_panels(data, front, rear, z_front, z_rear):
    cutters = {"front": [], "rear": []}
    for face, _, x, y, w, h, r in apertures(data):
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


def library(key):
    home = os.environ.get(
        "KICAD10_3DMODEL_DIR", r"C:\Program Files\KiCad\10.0\share\kicad\3dmodels"
    )
    return read_step(Path(home) / KICAD[key])


def switched_inlet():
    """KEB2 4302.2002. Exterior panel at +1.5. Allow space for terminations."""
    dark = "#11171d"
    # Nominal housing only. The rear reservation includes termination space.
    bezel = block(44.5, 30, 2.2, 0, 0, 1.5, 4)
    housing = block(41.7, 27.2, 24, 0, 0, -22.5, 3)
    cavity = (
        cq.Workplane("XY", origin=(0, 0, -14))
        .polyline(
            [(-3.9, -8.6), (18.7, -8.6), (18.7, 4), (14.3, 8.6), (0.5, 8.6), (-3.9, 4)]
        )
        .close()
        .extrude(20)
        .val()
    )
    yield (
        "KEB2",
        bezel.fuse(housing).cut(cavity, block(12.4, 21, 6, -12.55, 0, -0.7, 1)),
        BLACK,
    )
    yield "socket", block(19, 13, 0.2, 7.4, -0.8, -14), dark
    for i, (x, y) in enumerate(((0.5, -3.6), (14.3, -3.6), (7.4, 3.5))):
        yield f"blade{i}", block(2, 4, 14, x, y, -13.8, 0.3), METAL

    # Black plastic rocker, I and O legends. One representative position.
    def on_switch(s):
        return rx(s, -9).translate((-12.55, 0, 3.3))

    yield "rocker", on_switch(block(11.6, 19.6, 4.4, 0, 0, -2.2, 1.4)), "#3b434c"
    yield "I", on_switch(block(0.65, 4, 0.08, 0, 5, 2.2)), "#f4f5fc"
    yield (
        "O",
        on_switch(post(4.4, 2.2, 2.28, 0, -5).cut(post(3.2, 2, 3, 0, -5))),
        "#f4f5fc",
    )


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


def power_module():
    # Space claim only. No conductor, insulator or insulation distance is inferred.
    x0, x1, d0, d1, y0, y1 = SUPPLY
    return block(x1 - x0, y1 - y0, d1 - d0, (x0 + x1) / 2, (y0 + y1) / 2, -d1, 1.8)


def phones_level(vendor):
    # Control request only. Leave room behind the printed panel for the collar.
    if vendor:
        part = read_step(VENDOR / "RK09K1130-20.STEP")
        yield "RK09K1130A5R", part.translate((0, 0, -2)), BLACK
    else:
        yield "housing", block(9, 11.8, 5, 0, -0.4, -6.6, 0.5), BLACK
        yield "shaft", post(6, -1.6, 11.5064), METAL
        yield "pins", block(6, 0.5, 5.6, 0, -6, -12.2), GOLD
        for x in (-4.8, 4.8):
            yield f"clip_{x}", block(0.6, 7.6, 8, x, 0, -10), METAL
    # Optional slip-on cap, with a short pointer. Fit and retention to test.
    cap = post(11.5, 4.5, 14).cut(post(6.25, 4, 12.5))
    for i in range(24):
        cap = cap.cut(rz(post(0.8, 4, 15, 5.9, 0), i * 15))
    yield "cap", cap, "#687d8c"
    yield "pointer", block(0.85, 3, 0.12, 0, 3.4, 14, 0.3), "#f6feff"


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
    if name == "AC IN":
        yield from switched_inlet()
    elif name == "PHONES LEVEL":
        for key, shape, color in phones_level(vendor):
            yield key, shape.translate((0, 0, DIAL_ADVANCE)), color
    elif name == "WI-FI":
        yield (
            "132289",
            ry(rx(library("WIFI"), -90), -90).translate((0, -0.38, -4.19)),
            GOLD,
        )
        yield "nut", nut(8, 1.5, 2.2, 6.45), GOLD
    elif name == "FLEX":
        yield "blank", post(10, 1.5, 2.7).fuse(post(6.4, -2.5, 1.5)), BLACK
    elif name == "MAIN PHONES":
        yield from headphones(vendor)
    elif name == "USB-C":
        yield (
            "12401610E4_2A",
            rx(library("PC"), -90).translate((0, -1.58, -5.23 + 1.65)),
            METAL,
        )
    elif name in ("ETHERNET", "LINK A", "LINK B"):
        yield from network(name == "ETHERNET", vendor)
    else:
        raise KeyError(name)


def fan_bracket():
    """Proposed removable L bracket on the floor. Keep the upper cover free."""
    face = block(40, 65.5, 1, 0, -12.75, 5.5).cut(post(37, 5, 7))
    for u in (-16, 16):
        for v in (-16, 16):
            face = face.cut(post(4.3, 5, 7, u, v))
    foot = block(40, 1, 3, 0, -45, 6.5)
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
