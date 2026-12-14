# SPDX-License-Identifier: MIT
"""Build the UCS fit study. Geometry is in mm. See README.md for scope and sources."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import cadquery as cq
import lid
import population as parts_lib
from population import block, post

HERE = Path(__file__).resolve().parent
VENDOR = HERE / "vendor"
data = parts_lib.chassis()
body = data["body"]
antenna_axes = {p["name"]: p for p in data["frontFeatures"]}
assert antenna_axes["FLEX"]["y"] == antenna_axes["WI-FI"]["y"]
TX_OFFSET = antenna_axes["FLEX"]["x"] - antenna_axes["WI-FI"]["x"]
W, H, D = (body[k] for k in ("width", "height", "depth"))
T, R, P = body["wall"], data["outerRadius"], body["panel"]
I = data["panelInset"]
A = data["analogFit"]
MOUNT = -I - P
# X right, Y up, Z toward observer. The outside front rim is at Z=0.
BLACK, EDGE, FACE = "#232b35", "#374550", "#1d252d"
METAL, GOLD, CYAN, TEAL = "#acbac6", "#fbc46c", "#33c5ee", "#367e84"


def panel_pattern():
    """Rear-mount openings seen from outside. Reference sizes, no tolerances."""
    for p in data["analog"]:
        x, y, offset = p["x"], H - p["y"], A["pitch"] / 2
        yield x, y, A["bore"]
        yield x - offset, y + offset, A["fixing"]
        yield x + offset, y - offset, A["fixing"]


def covers():
    def profile(inset, z, length):
        return block(W - 2 * inset, H - 2 * inset, length, W / 2, H / 2, z, R - inset)

    shell = profile(0, -D, D).cut(profile(T, -D - 1, D + 2))
    # Catalogue section A, D140. Model the grooves continuously through the bends.
    gw = body["grooveWidth"]
    for pos in (
        body["grooveOffset"],
        body["grooveOffset"] + gw + 1.7,
        body["grooveOffset"] + 2 * gw + 1.7 + 10,
    ):
        for z in (-pos - gw, -D + pos):
            shell = shell.cut(profile(T - body["grooveDepth"], z, gw))
    for name, y in (("lower", H / 4), ("upper", H * 3 / 4)):
        half = shell.intersect(block(W + 4, H / 2, D + 4, W / 2, y, -D - 2))
        assert len(half.Solids()) == 1 and half.isValid()
        yield name, half.Solids()[0]


def panel(z):
    # Allow 0.20 per edge inside the groove root pending a supplier panel drawing.
    inset = T - body["grooveDepth"] + 0.2
    return block(W - 2 * inset, H - 2 * inset, P, W / 2, H / 2, z, R - inset)


def proxy(main):
    """Simplified fit geometry. Plastic body and contact fields are sizing envelopes."""
    depth, width, top = (19, 25.6, 12.8) if main else (24.5, 25, 12.5)
    yield (
        "body",
        block(width, top + 12.5, depth, 0, (top - 12.5) / 2, -depth, 3),
        "#06090c",
    )
    yield "tails", block(10 if main else 14, 3.6, depth - 6, 0, -14.3, -depth), METAL
    reach = 2.7 if main else 5.7
    ring = post(21.8, 0, reach).cut(post(17 if main else 15, -1, reach + 1))
    yield "ring", ring, METAL if main else EDGE
    if main:
        for i, (x, y) in enumerate(((-4, 0), (4, 0), (0, -4))):
            yield f"pin{i}", post(2.2, 0, 2.6, x, y), GOLD
    else:
        ins = post(14.9, 0, 5.5).cut(post(6.35, -1, 6))
        for x, y in ((-5, 0), (5, 0), (0, -5)):
            ins = ins.cut(post(2.8, -1, 6, x, y))
        yield "insulator", ins, "#505e69"
        yield "latch", block(10, 5.4, 0.65, 0, 16.413 - 2.7, 7.713 - 0.65, 1.6), METAL
        yield "tab", block(3, 2.6, 1.363, 0, 10.7, 5.7), METAL


def vendor_model(stem):
    source = VENDOR / (stem + ".stp")
    imported = cq.importers.importStep(str(source)).val()
    # The NC3MAH STEP also has loose drafting entities. Measure the solid only.
    assert len(imported.Solids()) == 1
    s = imported.Solids()[0]
    assert s.isValid()
    b = s.BoundingBox()
    bounds = [
        round(getattr(b, k), 4)
        for k in ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax")
    ]
    print(stem, bounds, flush=True)
    assert b.ymin >= -A["terminal"] - 0.001 and b.zmin >= -24.501
    assert max(abs(b.xmin), abs(b.xmax)) <= A["halfWidth"] + 0.001
    return s


def add_components(add, vendor):
    for p in data["frontFeatures"] + data["rearFeatures"]:
        back = p["face"] == "rear"
        x = W - p["x"] if back else p["x"]
        z = -D - MOUNT if back else MOUNT
        name = p["name"].replace(" ", "_").replace("-", "_")
        loc = cq.Location((x, H - p["y"], z), (0, 1, 0), 180 if back else 0)
        for key, part, shade in parts_lib.population(p["name"], vendor):
            add(
                f"{name}_{key}",
                part,
                shade,
                "back_parts" if back else "controls",
                location=loc,
            )
    for name, part, shade in parts_lib.handrails(W, H, data["grips"]):
        add(name, part, shade, "handles")
    add("IRM45_envelope", parts_lib.power_module(), "#a55932", "power")
    add("Volume_carrier", parts_lib.dial_carrier(), parts_lib.TEAL, "boards")
    for name, part, shade in parts_lib.boards():
        add(name, part, shade, "boards")
    add("USB_PD_reserve", parts_lib.outline(parts_lib.USB_PD), "#8164b5", "boards")
    for name, part, shade in parts_lib.cooling(vendor):
        add(name, part, shade, "fan")


def audit(groups, vendor):
    """Check board, fan and optional card intersections in world coordinates."""
    import csv

    # Protect against tessellation-dependent bounding box expansion.
    records = []
    boxes = []
    for group, name, s, shade in groups:
        assert s.Solids() and (
            group in ("sockets", "back_parts", "fan") or s.isValid()
        ), name
        b = s.BoundingBox()
        coords = [
            round(v, 4) for v in (b.xmin, b.xmax, -b.zmax, -b.zmin, b.ymin, b.ymax)
        ]
        records.append([group, name, *coords, len(s.Solids())])
        boxes.append((group, name, s, coords))
    folder = VENDOR if vendor else HERE
    with (folder / "part-bounds.csv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(
            [
                "group",
                "name",
                "x_min",
                "x_max",
                "d_min",
                "d_max",
                "y_min",
                "y_max",
                "solids",
            ]
        )
        writer.writerows(records)
    flex = parts_lib.FLEX
    boxes.append(("reserve", "FLEX_reserve", parts_lib.outline(flex), flex))

    entry = parts_lib.ENTRY
    boxes.append(("reserve", "Inlet_service_volume", parts_lib.outline(entry), entry))

    # Also check the optional TX connector against the other parts. The cap
    # and socket are mutually exclusive. The same SMA is a fit surrogate.
    for group, name, shape, coords in boxes[:]:
        if name.startswith("WI_FI_"):
            bounds = coords.copy()
            bounds[:2] = [x + TX_OFFSET for x in bounds[:2]]
            boxes.append(
                (group, "FLEX_TX_" + name, shape.translate((TX_OFFSET, 0, 0)), bounds)
            )

    def overlaps(a, b):
        return all(
            min(a[i + 1], b[i + 1]) - max(a[i], b[i]) > 0.0001 for i in [0, 2, 4]
        )

    hits = []
    for i, (g, n, s, a) in enumerate(boxes):
        for h, m, t, b in boxes[i + 1 :]:
            if m == "Inlet_service_volume" and n.startswith("AC_IN_"):
                continue
            if (
                not (g == h == "controls" and n.split("_")[0] != m.split("_")[0])
                and not {g, h}.intersection(
                    ("boards", "fan", "reserve", "handles", "power")
                )
                or (g == h == "fan" and "Fan_support" not in (n, m))
            ):
                continue
            if overlaps(a, b):
                # Repeated instances of an identical connector have identical
                # local clearances, except near the board edges. Check all of them.
                vol = s.intersect(t).Volume()
                if vol > 1e-5:
                    hits.append((n, m, round(vol, 5)))
    print("Board, FLEX, fan, handle and power conflicts (mm^3)", hits, flush=True)
    assert not hits, hits
    # Check the actual accessory footprints at their own inner-face datums.
    for face, label, _, _, w, h, r in parts_lib.apertures(data):
        if label.startswith(("LINK", "ETHERNET")):
            continue  # Manufacturer seating tests live in check-fit.py.
        cut = block(w, h, 4, 0, 0, -1, r) if h else post(w, -1, 3)
        sample = block(40, 70, P).cut(cut)
        for key, item, _ in parts_lib.population(label, vendor):
            assert item.intersect(sample).Volume() < 1e-5, (label, key, "panel contact")
    print("Accessory and control seating checked", flush=True)


def build(vendor=False):
    base = cq.Assembly(name="UCS_project_study")
    model = cq.Assembly(name="Mixer_fit")
    groups = []

    def add(name, s, shade, group, shared=False, location=None):
        color = cq.Color(*[int(shade[i : i + 2], 16) / 255 for i in (1, 3, 5)], 1, True)
        model.add(s, name=name, color=color, loc=location or cq.Location())
        groups.append((group, name, s.moved(location) if location else s, shade))
        if shared:
            base.add(s, name=name, color=color)

    for key, part in covers():
        base.add(part, name=key, color=cq.Color(0.12, 0.15, 0.18))
        slots = [
            t for t in parts_lib.vent_tools() if (t.Center().y > 40) == (key == "upper")
        ]
        part = part.cut(*slots)
        if key == "upper":
            part, colors = lid.press(part, body, data["lidMark"])
            for i, (film, shade) in enumerate(colors):
                add(f"Betty_fill_{i}", film, shade, key)
        add(key, part, EDGE, key)
    front = panel(MOUNT)
    base.add(front, name="blank_front", color=cq.Color(0.12, 0.15, 0.18))
    rear = panel(-D + I)
    base.add(rear, name="blank_rear", color=cq.Color(0.12, 0.15, 0.18))
    # Feet are adhesive. Their positions here are examples.
    for i, x in enumerate((16, W - 16)):
        for j, z in enumerate((-16, -D + 16)):
            foot = cq.Solid.makeCone(5.4, 5.1, body["foot"], (x, 0, z), (0, -1, 0))
            add(f"foot_{i}_{j}", foot, BLACK, "feet", True)
    tools = [post(d, MOUNT - 1, 1, x, y) for x, y, d in panel_pattern()]
    assert len(tools) == 42
    plate, rear = parts_lib.cut_panels(data, front.cut(*tools), rear, MOUNT, -D + I)
    add("rear_openings_reference", rear, FACE, "rear")
    assert plate.isValid() and len(plate.Solids()) == 1
    add("front_openings_reference", plate, FACE, "front")
    add_components(add, vendor)
    for main, stem in ((False, "NCJ6FA-H"), (True, "NC3MAH")):
        parts = [("solid", vendor_model(stem), BLACK)] if vendor else list(proxy(main))
        for p in data["analog"]:
            if main != p["name"].startswith("MAIN"):
                continue
            ident = p["name"].replace("I/O ", "IO").replace(" ", "_")
            for key, s, shade in parts:
                loc = cq.Location((p["x"], H - p["y"], MOUNT), (0, 0, 1), p["rotation"])
                add(f"{ident}_{key}", s, shade, "sockets", location=loc)
    audit(groups, vendor)
    print("Writing assembly", flush=True)
    if vendor:
        model.export(str(VENDOR / "mixer-with-neutrik.step"))
        preview(groups, VENDOR / "mixer-detailed.html", True)
    else:
        base.export(str(HERE / "ucs-case-study.step"))
        model.export(str(HERE / "mixer-fit.step"))
        write_dxf()
        from board_plan import draw

        draw()
        preview(groups, HERE / "mixer-3d.html")
    print("Parts by group", dict(Counter(entry[0] for entry in groups)), flush=True)


def write_dxf():
    import ezdxf

    doc = ezdxf.new("R2013", units=ezdxf.units.MM)
    m = doc.modelspace()
    for layer, color in (
        ("BODY", 7),
        ("OPENING", 4),
        ("BORES_REF", 3),
        ("FIXINGS_REF", 2),
        ("RESERVE", 8),
        ("LABEL", 6),
        ("TRIAL_CUT", 1),
        ("BOARD_LIMIT", 3),
        ("FAN", 5),
        ("HANDLES", 4),
        ("POWER", 6),
    ):
        doc.layers.add(layer, color=color)

    def frame(x, y, w, h, layer, r=0):
        if r:
            q = 2**0.5 - 1
            pts = [
                (x + r, y, 0),
                (x + w - r, y, q),
                (x + w, y + r, 0),
                (x + w, y + h - r, q),
                (x + w - r, y + h, 0),
                (x + r, y + h, q),
                (x, y + h - r, 0),
                (x, y + r, q),
            ]
            m.add_lwpolyline(pts, format="xyb", close=True, dxfattribs={"layer": layer})
        else:
            m.add_lwpolyline(
                [(x, y), (x + w, y), (x + w, y + h), (x, y + h)],
                close=True,
                dxfattribs={"layer": layer},
            )

    for offset, title in [(0, "FRONT"), (W + 35, "REAR")]:
        frame(offset, 0, W, H, "BODY", R)
        frame(offset + T, T, W - 2 * T, H - 2 * T, "OPENING", body["innerRadius"])
        m.add_text(
            title + "  /  238 x 80 mm  /  EXTERIOR VIEW  /  FIT STUDY ONLY",
            height=3,
            dxfattribs={"layer": "LABEL"},
        ).set_placement((offset, H + 5))
    for x, y, d in panel_pattern():
        m.add_circle(
            (x, y),
            d / 2,
            dxfattribs={"layer": "BORES_REF" if d == A["bore"] else "FIXINGS_REF"},
        )
    for p in data["analog"] + [
        *data["frontFeatures"],
        *data["rearFeatures"],
    ]:
        offset = W + 35 if p["face"] == "rear" else 0
        frame(
            offset + p["left"],
            H - p["bottom"],
            p["right"] - p["left"],
            p["bottom"] - p["top"],
            "RESERVE",
        )
    for face, name, x, y, w, h, r in parts_lib.apertures(data):
        x += W + 35 if face == "rear" else 0
        if h:
            frame(x - w / 2, y - h / 2, w, h, "TRIAL_CUT", r)
        else:
            m.add_circle((x, y), w / 2, dxfattribs={"layer": "TRIAL_CUT"})
    # Plan below front, side elevation below rear. D increases upward in plan.
    for offset, title in [
        (0, "TOP   /   PCB LIMITS   /   FRONT BELOW"),
        (W + 35, "LEFT WALL   /   FAN AXIS   /   FRONT AT RIGHT"),
    ]:
        m.add_text(title, height=3, dxfattribs={"layer": "LABEL"}).set_placement(
            (offset, -12)
        )
    frame(0, -165, W, D, "BODY")
    for name, (x0, x1, d0, d1, *_) in parts_lib.BOARDS.items():
        if name == "Audio_lower":
            continue
        frame(x0, -165 + d0, x1 - x0, d1 - d0, "BOARD_LIMIT")
        m.add_text(name, height=2.3, dxfattribs={"layer": "LABEL"}).set_placement(
            (x0 + 1, -165 + d1 - 5)
        )
    x0, x1, d0, d1, *_ = parts_lib.USB_PD
    frame(x0, -165 + d0, x1 - x0, d1 - d0, "BOARD_LIMIT")
    m.add_text(
        "USB PD reserve", height=2.3, dxfattribs={"layer": "LABEL"}
    ).set_placement((x0 + 1, -165 + d1 - 5))
    for x in (-10, W + 10):
        frame(x - 10, 1, 20, 78, "HANDLES", 2)
        for y in (8, 72):
            m.add_circle((x, y), 2.25, dxfattribs={"layer": "HANDLES"})
        frame(x - 10, -167, 20, 2, "HANDLES")
        frame(x - 4, -200, 8, 35, "HANDLES")
    for x0, x1, d0, d1, *_ in (parts_lib.SUPPLY, parts_lib.ENTRY):
        frame(x0, d0 - 165, x1 - x0, d1 - d0, "POWER")
    frame(6.1, -120, 12.4, 40, "FAN")
    xx = W + 35 + D - parts_lib.FAN_D
    yy = -105 + parts_lib.FAN_Y
    frame(W + 35, -105, D, H, "BODY")
    frame(xx - 20, yy - 20, 40, 40, "FAN")
    for x in (-16, 16):
        for y in (-16, 16):
            m.add_point((xx + x, yy + y), dxfattribs={"layer": "FAN"})
    for slot in parts_lib.vent_tools():
        if slot.Center().x < 10:
            frame(xx - 18, slot.Center().y - 106.5, 36, 3, "FAN", 1.49)
    doc.set_modelspace_vport(height=355, center=(W + 17.5, -55))
    doc.saveas(HERE / "panel-study.dxf")


def preview(groups, target, detailed=False):
    # Store triangle positions at 0.01 mm resolution. The STEP retains exact curves.
    import base64
    import struct
    import zlib

    binary = bytearray()
    table = []
    for group, name, shape, shade in groups:
        vertices, triangles = shape.tessellate(0.1, 0.32)
        table.append([group, shade, len(vertices), len(triangles), name])
        for point in vertices:
            binary.extend(
                struct.pack("<3h", *(round(v * 100) for v in point.toTuple()))
            )
        for tri in triangles:
            binary.extend(struct.pack("<3I", *tri))
    packed = base64.b64encode(zlib.compress(binary, 9)).decode("ascii")
    template = (HERE / "viewer-template.html").read_text(encoding="utf8")
    values = {
        "@GROUPS@": json.dumps(table, separators=(",", ":")),
        "@MESH@": packed,
        "@SCOPE@": (
            "Supplier STEP geometry for audio, PHONES, Ethernet, LINK, volume control and fan. Two KiCad connector models. Drawing-based handles, knob cap and AC entry. Internal supply envelope only."
            if detailed
            else "Two KiCad connector models and simplified project geometry. Internal supply envelope only."
        ),
        "@DETAIL@": "Supplier assembly" if detailed else "Public study",
        "@CASE@": json.dumps(body),
        "@DEPTH@": str(data["lidMark"]["depth"]),
        "@TX_OFFSET@": str(TX_OFFSET),
        "@INSET@": str(data["panelInset"]),
        "@ART@": json.dumps(
            [
                (HERE / "labels" / (face + ".svg"))
                .read_text(encoding="utf8")
                .split('<g data-layer="cuts"', 1)[0]
                .replace('width="232mm" height="74mm"', 'width="3712" height="1184"')
                + "</svg>"
                for face in ("front", "rear")
            ]
        ),
        "@ICON@": base64.b64encode((HERE / "labels" / "Betty.svg").read_bytes()).decode(
            "ascii"
        ),
        "@PRINT@": base64.b64encode(
            (HERE / "labels" / "Betty-labels-A4.pdf").read_bytes()
        ).decode("ascii"),
    }
    for key, val in values.items():
        template = template.replace(key, val)
    target.write_text(template, encoding="utf8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--with-vendor",
        action="store_true",
        help="Build local assembly with Neutrik, Alps Alpine and Noctua solids",
    )
    build(parser.parse_args().with_vendor)
