# SPDX-License-Identifier: MIT
"""Reimport the fit models. Optionally measure the two supplier models in local coordinates."""

import argparse
import math
import csv
import runpy
from pathlib import Path

import cadquery as cq
import ezdxf
import population

here = (Path(__file__).resolve().parents[2] / "mechanical")
geo = runpy.run_path(str(Path(__file__).with_name("ucs-fit.py")))
args = argparse.ArgumentParser()
args.add_argument("--with-vendor", action="store_true")
args.add_argument("--with-supply",action="store_true",help="Compare local RPS and fan supplier outlines with the proposed carrier")
options = args.parse_args()
vendor = options.with_vendor

models = [here / "ucs-case-study.step", here / "board-fit.step"]
if vendor:
    models.append(here / "vendor" / "board-fit.step")
for filename in models:
    is_case = filename == models[0]
    if is_case:
        expected = 8
    else:
        with (filename.parent / "tables/part-bounds.csv").open(encoding="utf8") as src:
            rows = list(csv.DictReader(src))
        expected = sum(int(r["solids"]) for r in rows)
        boards = [r for r in rows if r["group"]=="board"]
        assert len(boards)==7
        assert {r["name"] for r in boards} == set(geo["data"]["blanks"])
        for row in boards:
            keys = ("x_min","x_max","d_min","d_max","y_min","y_max")
            assert [float(row[k]) for k in keys] == geo["data"]["blanks"][row["name"]], row
        assert {"panel","board","part","lead","cover","shell","fan","bay","handle"} <= {r["group"] for r in rows}
        depth = max(float(r["d_max"]) for r in rows)
    shape = cq.importers.importStep(str(filename)).val()
    assert len(shape.Solids()) == expected, (filename, len(shape.Solids()), expected)
    assert shape.isValid(), filename
    # Probe through the letter and the three fader caps on the imported STEP.
    # The catalogue study retains both original surfaces.
    lid = next(
        s for s in shape.Solids() if s.BoundingBox().xlen > 237 and s.Center().y > 40
    )
    mark = geo["data"]["lidMark"]
    press_depth = 0 if is_case else mark["depth"]
    for u, v in [(90, 12), (31, 101), (65, 85), (99, 69), (2, 2)]:
        x = geo["W"] / 2 + (u - 90) * mark["size"] / 180
        z = -geo["D"] / 2 + (v - 90) * mark["size"] / 180
        floor = geo["H"] - (0 if u == 2 else press_depth)
        inner = floor - geo["T"]
        for y, inside in (
            (floor + 0.01, False),
            (floor - 0.01, True),
            (inner + 0.01, True),
            (inner - 0.01, False),
        ):
            assert lid.isInside((x, y, z)) == inside, (filename, x, y, z)
    if not is_case:
        # One continuous cover. No extra solids for lettering or faders.
        cover, = [r for r in rows if r["group"] == "cover"]
        assert int(cover["solids"]) == 1 and "fill" not in mark
    b = shape.BoundingBox()
    bounds = [
        round(getattr(b, n), 3)
        for n in ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax")
    ]
    goal = [0, 238, -3, 80, -140, 0] if is_case else [-20, 258, -3, 80, -depth, 35]
    assert all(abs(a-b)<.001 for a,b in zip(bounds,goal,strict=True)), (bounds,goal)
    if not is_case:
        boxes = [s.BoundingBox() for s in shape.Solids()]
        for name,limits in geo["data"]["blanks"].items():
            def match(b):
                got = [b.xmin,b.xmax,-b.zmax,-b.zmin,b.ymin,b.ymax]
                return all(abs(a-z)<.001 for a,z in zip(got,limits,strict=True))
            assert sum(map(match,boxes))==1, name
        print("Seven unique PCB solids in the assembly coordinate frame")
    print(filename.name, expected, "valid solids", bounds, flush=True)

doc = ezdxf.readfile(here / "panel-study.dxf")
assert doc.units == ezdxf.units.MM and not doc.audit().has_errors
edges = [o for o in doc.modelspace().query("LWPOLYLINE") if o.dxf.layer.startswith("PCB_")]
assert len(edges)==7
for edge in edges:
    name=edge.dxf.layer.removeprefix("PCB_")
    x,X,d,D,*_=geo["data"]["blanks"][name]
    pts=list(edge.get_points("xy"))
    assert (min(a for a,_ in pts),max(a for a,_ in pts))==(x,X)
    assert all(abs(a-z)<1e-6 for a,z in zip((min(v for _,v in pts)+165,max(v for _,v in pts)+165),(d,D)))
    assert len(pts)==(10 if name=="MAIN" else 4)
holes = [
    c
    for c in doc.modelspace().query("CIRCLE")
    if c.dxf.layer in ("BORES_REF", "FIXINGS_REF")
]
assert len(holes) == 42
for c, (x, y, d) in zip(holes, geo["panel_pattern"](), strict=True):
    assert (c.dxf.center.x, c.dxf.center.y, 2 * c.dxf.radius) == (x, y, d)
print("42 DXF reference circles match the panel schedule", flush=True)

trial = [c for c in doc.modelspace() if c.dxf.layer == "TRIAL_CUT"]
assert len(trial) == 17
assert any(t.dxftype() == "CIRCLE" and
           math.dist((t.dxf.center.x, t.dxf.center.y, t.dxf.radius),
                     (226.5, 51, 2.6)) < 1e-6 for t in trial), "Missing STATUS opening"
assert any(
    t.dxftype() == "CIRCLE"
    and abs(t.dxf.center.x - 202) < 1e-6
    and abs(t.dxf.center.y - 13) < 1e-6
    and abs(t.dxf.radius - 5.6) < 1e-6
    for t in trial
), "Missing full-size headphone aperture"
for obj, (face, name, x, y, w, h, r) in zip(
    trial, population.apertures(geo["data"]), strict=True
):
    if face == "rear":
        x += 273
    if not h:
        assert (obj.dxf.center.x, obj.dxf.center.y, 2 * obj.dxf.radius) == (x, y, w)
    else:
        pts = list(obj.get_points())
        assert all(
            abs(a - b) < 1e-5
            for a, b in zip(
                [
                    min(u[0] for u in pts),
                    max(u[0] for u in pts),
                    min(u[1] for u in pts),
                    max(u[1] for u in pts),
                ],
                [x - w / 2, x + w / 2, y - h / 2, y + h / 2],
                strict=True,
            )
        )
assert {(round(c.dxf.center.x,3),round(c.dxf.center.y+165,3),c.dxf.radius)
        for c in doc.modelspace().query("CIRCLE") if c.dxf.layer=="POWER"} == {
        (x,d,1.6) for x,d in population.PSU_FEET}
print(f"{len(trial)} case cuts and four supply mounting centres match the schedule", flush=True)

assert (
    len([c for c in doc.modelspace().query("CIRCLE") if c.dxf.layer == "HANDLES"]) == 4
)
if vendor or options.with_supply:
    supply, _ = next(population.power_module(True))
    bracket, *fan = population.cooling(True)
    fan_body = cq.Compound.makeCompound([s for _,s,_ in fan])
    carrier = population.supply_cradle()
    assert abs(supply.intersect(carrier).Volume()) < 1e-5
    for x,d in population.PSU_FEET:
        gauge = population.supply_hole(x,d,2.9,6,5)
        assert abs(supply.intersect(gauge).Volume()) < 1e-5, (x,d)
    for name,part in (("supply",supply),("mated CN1",population.outline(population.CN1))):
        for feature,obstacle in (("fan",fan_body),("bracket",bracket[1])):
            gap=part.distance(obstacle)
            assert gap>0, (name,feature,gap)
            print(name, "to",feature,round(gap,3),"mm",flush=True)
    print("Four supply mounting axes and carrier checked with supplier models",flush=True)

entry = geo["data"]["iecEntry"]
width, height, radius = entry["opening"]
face_w, face_h = entry["flange"][:2]
coupon = population.block(face_w+10, face_h+10, entry["panel"]).cut(
    population.block(width, height, 4, z=-1, r=radius))
for name, solid, _ in population.switched_inlet():
    if name != "spring":
        assert abs(coupon.intersect(solid).Volume()) < .001, name
assert [f["name"] for f in geo["data"]["rearFeatures"]] == ["WIFI SETUP","LINK A","LINK B","IEC IN"]
print("Single switched IEC panel envelope checked. Spring retention needs physical review.")

if vendor:
    a = geo["A"]
    plate = geo["block"](48, 48, geo["P"])
    plate = plate.cut(geo["post"](a["bore"], -1, 4))
    for sign in [-1, 1]:
        v = sign * a["pitch"] / 2
        plate = plate.cut(geo["post"](a["fixing"], -1, 4, v, -v))
    for stem in ["NCJ6FA-H", "NC3MAH"]:
        s = geo["vendor_model"](stem)
        hits = plate.intersect(s)
        for hit in hits.Solids():
            b = hit.BoundingBox()
            print(
                "Review panel contact, mm (X, Y up, depth)",
                round(b.center.x, 3),
                round(b.center.y, 3),
                round(b.zmax, 4),
                flush=True,
            )
        print("Overlap volume, mm^3", round(hits.Volume(), 6), flush=True)
        delta = geo["data"]["rows"][1] - geo["data"]["rows"][0]
        lower = s.rotate((0, 0, 0), (0, 0, 1), 180).translate((0, -delta, 0))
        print("Opposing solids, mm", round(s.distance(lower), 4), flush=True)

    for stem, offset, hole, x, y in (
        ("NE8FBH-M-GB", 2.7, 22.2, 9.9, 9.9),
        ("NE8FDH-M-GB", 2.55, 24, 9.5, 12),
    ):
        s = population.read_step(here / "vendor" / (stem + ".stp")).translate(
            (0, 0, offset)
        )
        sample = population.block(40, 40, 1.5).cut(population.post(hole, -1, 2))
        for sign in (-1, 1):
            sample = sample.cut(population.post(3.2, -1, 2, x * sign, -y * sign))
        hits = sample.intersect(s)
        print(stem, "panel contact volume", round(hits.Volume(), 5), "mm3", flush=True)
        if stem == "NE8FDH-M-GB":
            assert hits.Volume() < 1e-5
