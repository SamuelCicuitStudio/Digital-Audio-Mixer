# SPDX-License-Identifier: MIT
"""Shared case geometry, connector proxies and panel drawing for board_fit.py."""

from __future__ import annotations

from pathlib import Path

import cadquery as cq
import population as parts_lib
from population import block, post

HERE = Path(__file__).resolve().parent
VENDOR = HERE / "vendor"
data = parts_lib.chassis()
body = data["body"]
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
    m.add_text("REMOVABLE RACK DOCK   /   NOT REAR METAL", height=3, dxfattribs={"layer":"LABEL"}).set_placement((2*(W+35)+157,87))
    frame(2*(W+35)+157,38,66,39.1,"LABEL")
    for face, name, x, y, w, h, r in parts_lib.apertures(data):
        if face == "dock":
            x += 2*(W+35)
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
    # Keep coincident boards on independent DXF layers. HP is edge-on.
    for name, (x0, x1, d0, d1, *_) in data["blanks"].items():
        layer = "PCB_" + name
        doc.layers.add(layer, color=3)
        points = [(x0,d0), (x1,d0), (x1,d1)]
        if name == "MAIN":
            for left, right, d in reversed(data["rearReliefs"]):
                points.extend([(right,d1),(right,d),(left,d)])
                if left > x0:
                    points.append((left,d1))
        else:
            points.append((x0,d1))
        m.add_lwpolyline([(x, -165+d) for x,d in points], close=True, dxfattribs={"layer":layer})
        for x,d in {"MAIN":data["mainPosts"], "USB":data["usbStuds"]}.get(name, []):
            m.add_circle((x,-165+d), 1.65 if name=="MAIN" else 1.15, dxfattribs={"layer":layer})
        dx,dy = {"TOP":(3,7),"BOT":(3,14),"HP":(2,4),"USB":(1,17),
                 "NET":(1,4),"MAIN":(50,20)}[name]
        m.add_text(name, height=2.2, dxfattribs={"layer":layer}).set_placement((x0+dx,-165+d1-dy))
    x0, x1, d0, d1, *_ = data["serviceSpace"]
    frame(x0, -165 + d0, x1-x0, d1-d0, "RESERVE")
    m.add_text("Service space", height=2, dxfattribs={"layer":"LABEL"}).set_placement((x0+1, -165+d1-5))
    for x in (-10, W + 10):
        frame(x - 10, 1, 20, 78, "HANDLES", 2)
        for y in (8, 72):
            m.add_circle((x, y), 2.25, dxfattribs={"layer": "HANDLES"})
        frame(x - 10, -167, 20, 2, "HANDLES")
        frame(x - 4, -200, 8, 35, "HANDLES")
    for x0, x1, d0, d1, *_ in (parts_lib.SUPPLY, parts_lib.ENTRY, parts_lib.TRAY):
        frame(x0, d0 - 165, x1 - x0, d1 - d0, "POWER")
    for x, d in parts_lib.PSU_FEET:
        m.add_circle((x, d-165), 1.6, dxfattribs={"layer":"POWER"})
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
