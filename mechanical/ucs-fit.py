# SPDX-License-Identifier: MIT
"""Build the UCS fit study. Geometry is in mm. See README.md for scope and sources."""

from __future__ import annotations

import argparse
import json
import subprocess
from collections import Counter
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
VIEWS = HERE.parent / "docs" / "architecture" / "visuals"
VENDOR = HERE / "vendor"
# Load the same dimensions and placements used by the drawings.
data = json.loads(
    subprocess.check_output(
        [
            "node",
            "--input-type=module",
            "-e",
            "import * as geo from './chassis.mjs'; console.log(JSON.stringify(geo));",
        ],
        cwd=VIEWS,
    )
)
body = data["body"]
W, H, D = (body[k] for k in ("width", "height", "depth"))
T, R, P = body["wall"], data["outerRadius"], body["panel"]
I = data["panelInset"]
A = data["analogFit"]
MOUNT = -I - P
# X right, Y up, Z toward observer. The outside front rim is at Z=0.
BLACK, EDGE, FACE = "#232b35", "#374550", "#1d252d"
METAL, GOLD, CYAN, TEAL = "#acbac6", "#fbc46c", "#33c5ee", "#367e84"


def block(w, h, d, x=0, y=0, z=0, r=0):
    part = cq.Workplane("XY", origin=(x, y, z)).box(
        w, h, d, centered=(True, True, False)
    )
    if r:
        part = part.edges("|Z").fillet(r)
    return part.val()


def post(diameter, z0, z1, x=0, y=0):
    return cq.Solid.makeCylinder(diameter / 2, z1 - z0, (x, y, z0))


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
    yield "tails", block(14, 3.6, depth - 6, 0, -14.3, -depth), METAL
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


def add_references(add):
    # No exact mounting openings are implied for the rear or status strip.
    for i, p in enumerate(data["rearFeatures"]):
        x, y = W - p["x"], H - p["y"]
        w, h = p["right"] - p["left"], p["bottom"] - p["top"]
        color = {"antenna": "#a482dd", "link": CYAN, "jack": "#48c894"}.get(
            p["shape"], METAL
        )
        # Thin location pads on the rear face. Actual connector depths are unknown.
        add(
            f"rear_pad_{i + 1}",
            block(w, h, 0.25, x, y, -D + I - 0.25, 1),
            color,
            "rear",
        )
    p = data["screen"]
    add(
        "display_pad",
        block(
            p["right"] - p["left"],
            p["bottom"] - p["top"],
            0.3,
            p["x"],
            H - p["y"],
            -I,
            1,
        ),
        TEAL,
        "front",
    )
    for p in data["lamps"] + [data["monitor"]]:
        add(
            p["name"].replace(" ", "_"),
            post(p["right"] - p["left"], -I, -I + 0.3, p["x"], H - p["y"]),
            CYAN if p in data["lamps"] else METAL,
            "front",
        )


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
        add(key, part, EDGE, key, True)
    front = panel(MOUNT)
    base.add(front, name="blank_front", color=cq.Color(0.12, 0.15, 0.18))
    add("blank_rear", panel(-D + I), FACE, "rear", True)
    # Feet are adhesive. Their positions here are examples.
    for i, x in enumerate((16, W - 16)):
        for j, z in enumerate((-16, -D + 16)):
            foot = cq.Solid.makeCone(5.4, 5.1, body["foot"], (x, 0, z), (0, -1, 0))
            add(f"foot_{i}_{j}", foot, BLACK, "feet", True)
    tools = [post(d, MOUNT - 1, 1, x, y) for x, y, d in panel_pattern()]
    assert len(tools) == 42
    plate = front.cut(*tools)
    assert plate.isValid() and len(plate.Solids()) == 1
    add("front_openings_reference", plate, FACE, "front")
    add_references(add)
    for main, stem in ((False, "NCJ6FA-H"), (True, "NC3MAH")):
        parts = [("solid", vendor_model(stem), BLACK)] if vendor else list(proxy(main))
        for p in data["analog"]:
            if main != p["name"].startswith("MAIN"):
                continue
            ident = p["name"].replace("I/O ", "IO").replace(" ", "_")
            for key, s, shade in parts:
                loc = cq.Location((p["x"], H - p["y"], MOUNT), (0, 0, 1), p["rotation"])
                add(f"{ident}_{key}", s, shade, "sockets", location=loc)
    if vendor:
        model.export(str(VENDOR / "mixer-with-neutrik.step"))
    else:
        base.export(str(HERE / "ucs-case-study.step"))
        model.export(str(HERE / "mixer-fit.step"))
        write_dxf()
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
        data["screen"],
        *data["lamps"],
        data["monitor"],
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
    doc.set_modelspace_vport(height=190, center=(W + 17.5, H / 2))
    doc.saveas(HERE / "panel-study.dxf")


def preview(groups, target):
    # Store triangle positions at 0.01 mm resolution. The STEP retains exact curves.
    import base64
    import struct
    import zlib

    binary = bytearray()
    table = []
    for group, name, shape, shade in groups:
        vertices, triangles = shape.tessellate(0.08, 0.18)
        table.append([group, shade, len(vertices), len(triangles)])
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
        "@CASE@": json.dumps(body),
        "@REAR@": json.dumps(data["rearFeatures"]),
        "@SOCKETS@": json.dumps(data["analog"]),
    }
    for key, val in values.items():
        template = template.replace(key, val)
    target.write_text(template, encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--with-vendor",
        action="store_true",
        help="Build local assembly with downloaded Neutrik solids",
    )
    build(parser.parse_args().with_vendor)
