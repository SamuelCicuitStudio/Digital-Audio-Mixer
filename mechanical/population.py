# SPDX-License-Identifier: MIT
"""Mechanical candidates. Local coordinates use +Z out of the panel, +Y up.
All mounting shoulders are at Z=0 on the INNER face. Lengths in mm.
"""

import os
from functools import lru_cache
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
VENDOR = HERE / "vendor"
METAL, BLACK, GOLD, TEAL = "#b9c7d2", "#202933", "#d9a754", "#207565"
KICAD = {
    "WIFI": "Connector_Coaxial.3dshapes/SMA_Amphenol_132289_EdgeMount.step",
    "PC": "Connector_USB.3dshapes/USB_C_Receptacle_Amphenol_12401610E4-2A.step",
    "DC": "Connector_BarrelJack.3dshapes/BarrelJack_CUI_PJ-063AH_Horizontal.step",
    "PHONES": "Connector_Audio.3dshapes/Jack_3.5mm_CUI_SJ1-3523N_Horizontal.step",
}
# Candidate outlines on the floor plan. X from left, D from front, Y above base.
# Tuples contain X0, X1, D0, D1, Y0, Y1. Use the bounds to generate the DXF too.
BOARDS = {
    "Main": (10, 228, 40, 130, 9, 10.6),
    "Audio_upper": (7.5, 203.5, 6, 38, 42.85, 44.45),
    "Audio_lower": (7.5, 203.5, 6, 38, 35.55, 37.15),
    "Network": (85, 181, 99, 132, 25.85, 27.45),
    "Phones": (207, 229, 7.1, 29.1, 11.9, 13.5),
    "DC": (59, 79, 105, 134, 33.4, 35),
    "USB": (185, 205, 110, 134, 36.82, 38.42),
    "RF": (215, 229, 109, 133.5, 38.02, 39.62),
}
FLEX = (10, 45, 96, 121, 16, 28)
FAN_D, FAN_Y = 65, 48
FAN_X = 7
FAN_BOX = (6.1, 18.5, 45, 85, 28, 68)
# Service windows in carrier blanks avoid showing solid FR4 through the pins.
# The front audio and rear data connectors need real footprints in ECAD.
RELIEFS = {
    "Audio": [(21.2 + 28 * i - 9, 21.2 + 28 * i + 9, 9.9, 29.25) for i in range(6)]
    + [(183, 195, 7.3, 24.25)],
    "Network": [(x - 12, x + 0.1, 112, 114.5) for x in (100, 132, 166)]
    + [(x - 6.3, x - 3.8, 119.5, 123.8) for x in (100, 132, 166)]
    + [(x + 3.8, x + 6.3, 128.8, 132.2) for x in (100, 132, 166)]
    + [(x - 13, x - 6, 126.4, 132.2) for x in (100, 132)],
    "Phones": [(212, 224, 6.1, 10.2), (212, 224, 13.5, 15.6)],
    "DC": [(63, 75, 123.2, 126.5), (63, 75, 129.9, 134.5)],
    "USB": [(190, 200, 126.8, 129.5), (190, 200, 134.05, 135)],
}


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
        if name == "Main":
            # Four example M3 supports, chosen outside the card footprint.
            for x in (15, 223):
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
    for p in [data["screen"], *data["lamps"], data["monitor"], *data["rearFeatures"]]:
        face, name, x, y = p["face"], p["name"], p["x"], data["body"]["height"] - p["y"]
        spec = {
            "DISPLAY": (16, 12.5, 0.6),
            "MAIN PHONES": (6.4, 0, 0),
            "WI-FI": (6.7, 0, 0),
            "FLEX": (6.7, 0, 0),
            "USB-C": (10.2, 4.7, 1.4),
            "ETHERNET": (22.2, 0, 0),
            "LINK A": (24, 0, 0),
            "LINK B": (24, 0, 0),
            "DC IN": (10.8, 10, 0.3),
            "POWER": (6.5, 0, 0),
        }.get(name, (3.2, 0, 0))
        yield face, name, x, y - (0.5 if name == "DC IN" else 0), *spec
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


def toggle():
    # NKK MN11SS1W01, A61. Model latch hardware in a single on position.
    yield "housing", block(7.9, 13, 9.4, 0, 0, -10.3, 0.75), BLACK
    yield "cap", block(7.9, 13, 0.9, 0, 0, -0.9, 0.6), METAL
    for i, y in enumerate((0, -4.7)):
        lug = block(2, 0.5, 4.5, 0, y, -14.8)
        slot = block(1.1, 1, 2, 0, y, -14)
        yield f"lug{i}", lug.cut(slot), GOLD
    yield "bushing", post(6.35, 0, 8.9).cut(post(3.8, 6, 10)), METAL
    yield "washer", post(10, 1.5, 2).cut(post(6.5, 1, 3)), METAL
    yield "nut", nut(8, 2, 1.8), METAL
    lever = post(2.8, 0, 10.6).fuse(cq.Solid.makeSphere(1.4, (0, 0, 10.6)))
    yield "lever", rx(lever, -12.5).translate((0, 0, 7.4)), "#edf2fa"


def led(shade):
    # T-1, trimmed leads. The package shoulder is at the inside panel.
    yield (
        "lens",
        post(2.9, 0, 2.95).fuse(cq.Solid.makeSphere(1.45, (0, 0, 2.95))),
        shade,
    )
    yield "collar", post(3.2, -1, 0), shade
    for i, x in enumerate((-1.27, 1.27)):
        yield f"lead{i}", block(0.5, 0.5, 6, x, 0, -7), METAL


def display(vendor):
    # Centre the active pixels. The manufacturer STEP is centred on the glass.
    if vendor:
        model = read_step(VENDOR / "CFAL6448A-066BW_Straight_Tail.STEP")
        for i, s in enumerate(sorted(model.Solids(), key=lambda s: -s.Volume())):
            yield (
                f"layer{i}",
                s.translate((0, -1.92, -1.65)),
                ("#23495c", BLACK, "#0b1924", GOLD, BLACK, GOLD)[i],
            )
    else:
        yield "glass", block(18.46, 18.1, 1.05, 0, -1.92, -1.65), BLACK
        yield "polarizer", block(17.46, 13.26, 0.21, 0, 0, -0.6), "#0b1924"
        yield "FPC", block(10.46, 21, 0.85, 0, -21.47, -1.1), GOLD
    yield "pixels", block(13.42, 10.06, 0.05, 0, 0, -0.38), "#094457"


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


def population(name, vendor):
    if name == "POWER":
        yield from toggle()
    elif name == "DISPLAY":
        yield from display(vendor)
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
        # The library shoulder projects 1 mm past the housing. Keep 0.1 to the sheet.
        yield "SJ1_3523N", rx(library("PHONES"), -90).translate((0, -2.5, -4.6)), METAL
    elif name == "USB-C":
        yield (
            "12401610E4_2A",
            rx(library("PC"), -90).translate((0, -1.58, -5.23 + 1.65)),
            METAL,
        )
    elif name == "DC IN":
        yield "PJ_063AH", rx(library("DC"), -90).translate((0, -5, -12 + 1.65)), BLACK
    elif name in ("ETHERNET", "LINK A", "LINK B"):
        yield from network(name == "ETHERNET", vendor)
    else:
        yield from led("#21beff" if name == "SYNC" else "#39edab")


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
